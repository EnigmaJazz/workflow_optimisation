#!/usr/bin/env python3
"""agy `PreToolUse` hook for the Tier 3 (Antigravity) planning worker (Q186, D42).

Installed as the named hook `tier3-readonly` in ~/.gemini/config/hooks.json (matcher `*`). agy writes one
JSON object to stdin; this script writes one JSON decision to stdout.

Scope: a call whose cwd or workspace path lies in the reserved namespace
~/ai-workspace/worktrees/<repo>/tier3-<name> is governed here; every other workspace gets `{}` (no decision),
so owner-driven Tier 1 sessions keep their normal prompts. Inside the namespace the call is allowed only if it
matches the rules below and the cwd equals the worktree in the slot ~/.local/state/orca/tier3-worker.json.
Everything else is denied, never `ask`, because a cached grant such as `command(orca)` would bypass `ask`.

Implement mode (Q188): a slot with `tier3Mode: "implement"` and a `tier3-impl-*` worktree adds writes inside the
worktree, `read_file`, the pinned test wrapper and a lock-free `git status`. Its reasons start with `tier3-impl:`.
A slot without `tier3Mode`, or with `"draft"`, keeps the rules above, and draft mode refuses a `tier3-impl-*` or
`tier3-advice-*` worktree.
Advise mode (Q189): a slot with `tier3Mode: "advise"` and a `tier3-advice-*` worktree follows the draft rules, with
the write target and the worker_done --report-path both the exact advice file ~/orca/advice/<repo>/<cid>.md, plus
`read_file`. `invoke_subagent` takes only `tier3_explorer`, as in draft mode (owner 26/12/26).
A slot `model`, if present, must be in the mode allowlist (required for advise).
"""
import json
import os
import re
import stat
import sys
import time

MODE = "file"  # "body": the draft travels in the worker_done body and every write tool is denied
# Live agy 1.5.24 (S8): Model is inherit|flash_lite|flash|pro, so Hydrogen is chosen by the agent file, not here.
EXPLORER = "tier3_explorer"
EXPLORER_MODELS = (None, "inherit")
# tool -> its path field. write_file/Path is the live name; the others are kept from the agy hook docs.
WRITE_TOOLS = {"write_file": "Path", "write_to_file": "TargetFile", "replace_file_content": "TargetFile",
               "multi_replace_file_content": "TargetFile"}
LOG_NAME, LOG_CAP = "tier3-hook.log", 1024 * 1024
# Per tool: the one required path field, then the other keys it may carry. Any other key is denied.
# These names are assumed from the agy hook docs and are not verified against a live agy (S8).
READ_ARGS = {
    "view_file": ("AbsolutePath", {"StartLine", "EndLine"}),
    "list_dir": ("DirectoryPath", set()),
    "grep_search": ("SearchPath", {"Query", "CaseInsensitive", "MatchPerLine", "Includes", "IsRegex"}),
    "find_by_name": ("SearchDirectory", {"Pattern", "Extensions", "Type", "MaxDepth", "Excludes", "FullPath"}),
}
WRITE_KEYS = {"Path", "Content", "TargetFile", "CodeContent", "Overwrite", "EmptyFile", "TargetContent", "ReplacementContent",
              "ReplacementChunks", "StartLine", "EndLine", "AllowMultiple", "Instruction", "Description", "toolSummary"}
EXPLORER_KEYS = {"TypeName", "Model", "Prompt", "Task", "Description", "toolSummary"}
CWD_KEYS = ("Cwd", "cwd", "WorkingDirectory", "workdir")
BG_KEYS = ("Background", "IsBackground", "RunInBackground")
COMMAND_KEYS = {"CommandLine", "WaitMsBeforeAsync", "NotificationTimeoutSeconds", "toolSummary", *CWD_KEYS, *BG_KEYS}
ADVICE_PREFIX = "tier3-advice-"
# Per-mode model allowlists, first = default. scripts/dispatch-worker.sh keeps the same table (a test checks they agree).
MODEL_ALLOW = {"draft": ("gemini-pro-orchestrator-neon", "claude-sonnet-5-5-high"),
               "advise": ("claude-opus-5-5-high", "gemini-pro-orchestrator-neon", "gemini-pro-orchestrator",
                          "gemini-4-carbon-high", "gemini-4-neon-high"),
               "implement": ("gemini-pro-orchestrator-neon",)}
ADVISE_READ_ARGS = dict(READ_ARGS, read_file=("Path", {"StartLine", "EndLine", "ByteOffset"}))
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\Z")
HANDLE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]*\Z")
DISPATCH_RE = re.compile(r"^ctx_[A-Za-z0-9]+\Z")
N_RE = re.compile(r"^[1-9][0-9]{0,2}\Z")
# Q188 implement mode. Edit-tool keys are assumed until the U4 live probe confirms them; unknown keys deny.
IMPL_PREFIX = "tier3-impl-"
TRACKER_WRAPPER = ("/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/"
                   "scripts/tier3-run-tests.sh")
SUITE_RE = re.compile(r"^py(:[A-Za-z_][A-Za-z0-9_.]*)?\Z")
# Implement mode: no git form may write a git directory (Codex U2 r1 B1). status needs --no-optional-locks; diff also
# needs diff.autoRefreshIndex=false (typed as one single-quoted token); ls-files is denied. A split-index worktree,
# where every index read touches sharedindex.*, is refused at dispatch.
STATUS_IMPL = ["git", "--no-optional-locks", "--no-pager", "status", "--short"]
DIFF_IMPL = ["git", "--no-optional-locks", "--no-pager", "-c", "diff.autoRefreshIndex=false", "diff", "--no-ext-diff",
             "--no-textconv"]
IMPL_GIT_DENIED = (["status", "--short"], ["ls-files"], ["diff", "--no-ext-diff", "--no-textconv"])
IMPL_READ_ARGS = dict(READ_ARGS, read_file=("Path", {"StartLine", "EndLine", "ByteOffset"}))
IMPL_WRITE_TOOLS = {"write_file": "Path", "edit_file": None, "write_to_file": "TargetFile",
                    "replace_file_content": "TargetFile", "multi_replace_file_content": "TargetFile"}
PATH_KEYS = {"Path", "TargetFile", "AbsolutePath", "FilePath"}
IMPL_EDIT_KEYS = (WRITE_KEYS - PATH_KEYS) | {"Edits", "Target", "Replacement"}
IMPL_MAX_DEPTH = 4
PROTECTED = {".git", ".codegraph", ".gemini", ".agent", ".agents", ".claude", ".codex", ".opencode", ".vscode",
             ".envrc"}
PLAIN = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_./:@%+,-")


class Deny(Exception):
    pass


def tokenize(line):
    """Split one simple command into argv. Plain tokens and whole-token single-quoted values only."""
    if not isinstance(line, str) or not line.strip():
        raise Deny("empty command")
    if any(ord(c) < 32 or ord(c) == 127 for c in line):
        raise Deny("control character in command")
    out, i, n = [], 0, len(line)
    while i < n:
        c = line[i]
        if c == " ":
            i += 1
        elif c == "'":
            j = line.find("'", i + 1)
            if j < 0:
                raise Deny("unterminated quote")
            if j + 1 < n and line[j + 1] != " ":
                raise Deny("quoted value must be a whole token")
            out.append(line[i + 1:j])
            i = j + 1
        else:
            j = i
            while j < n and line[j] != " ":
                if line[j] not in PLAIN:
                    raise Deny("shell syntax or expansion is not allowed")
                j += 1
            out.append(line[i:j])
            i = j
    return out


def inside(path, root):
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


class Scope:
    def __init__(self, home, slot):
        self.home, self.slot = home, slot
        self.wt = slot["worktree"]
        self.bound = slot["dispatchId"] is not None
        self.sub = "advice" if slot.get("tier3Mode") == "advise" else "plan-drafts"
        self.advise = self.sub == "advice"
        self.draft = os.path.join(home, "orca", self.sub, slot["repo"], slot["changeId"] + ".md")

    def resolve(self, p):
        if not isinstance(p, str) or not p or "\0" in p:
            raise Deny("bad path")
        full = p if os.path.isabs(p) else os.path.join(self.wt, p)
        real = os.path.realpath(full)
        if not inside(real, self.wt):
            raise Deny("path is outside the registered worktree")
        return real

    def regular(self, p):
        real = self.resolve(p)
        if not os.path.isfile(real):
            raise Deny("not a regular file in the worktree")


def load_slot(home):
    path = os.path.join(home, ".local", "state", "orca", "tier3-worker.json")
    try:
        with open(path, encoding="utf-8") as f:
            slot = json.load(f)
    except (OSError, ValueError):
        raise Deny("Tier 3 slot is missing or unreadable")
    ok = isinstance(slot, dict)
    if ok:
        wt, disp = slot.get("worktree"), slot.get("dispatchId")
        ok = ("dispatchId" in slot and isinstance(wt, str) and os.path.isabs(wt) and os.path.realpath(wt) == wt
              and isinstance(slot.get("runId"), str) and slot["runId"]
              and (disp is None or (isinstance(disp, str) and DISPATCH_RE.match(disp)))
              and isinstance(slot.get("repo"), str) and ID_RE.match(slot["repo"])
              and isinstance(slot.get("changeId"), str) and ID_RE.match(slot["changeId"]))
    if not ok:
        raise Deny("Tier 3 slot is malformed")
    return slot


def _lexical(home, path):
    root = os.path.join(home, "ai-workspace", "worktrees")
    full = os.path.normpath(path) if os.path.isabs(path) else ""
    if not inside(full, root) or full == root:
        return False
    parts = os.path.relpath(full, root).split(os.sep)
    return len(parts) >= 2 and parts[1].startswith("tier3-")


def reserved(home, path):
    """True when `path` is in ~/ai-workspace/worktrees/<repo>/tier3-<name>[/...], by its text or by its real path.
    The text alone establishes scope, so a link that leads out of the namespace is denied later, not ignored."""
    raw = os.path.expanduser("~")
    if _lexical(home, path) or _lexical(raw, path):
        return True
    try:  # an unresolvable path (for example a NUL byte) is not evidence of scope: outside the namespace gives `{}`
        return _lexical(home, os.path.realpath(path))
    except (ValueError, OSError):
        return False


def only_keys(args, allowed):
    extra = sorted(set(args) - set(allowed))
    if extra:
        raise Deny("unknown argument key: %s" % extra[0])


def check_command(sc, args, mode, impl=False):
    only_keys(args, COMMAND_KEYS)
    for k in CWD_KEYS:
        if args.get(k) not in (None, "") and os.path.realpath(str(args[k])) != sc.wt:
            raise Deny("working-directory override is not the registered worktree")
    if any(args.get(k) for k in BG_KEYS):
        raise Deny("background execution is not allowed")
    for k in ("WaitMsBeforeAsync", "NotificationTimeoutSeconds"):
        v = args.get(k)
        if k in args and (isinstance(v, bool) or not isinstance(v, int) or v < 0):
            raise Deny("%s is not a non-negative integer" % k)
    if "toolSummary" in args and not isinstance(args["toolSummary"], str):
        raise Deny("toolSummary is not a string")
    t = tokenize(args.get("CommandLine"))
    head, rest = t[0], t[1:]
    if t == ["pwd"] or t == ["date", "-u"]:
        return
    if impl and (t in (STATUS_IMPL, DIFF_IMPL) or (t[0] == TRACKER_WRAPPER and n_suite(t))):
        return
    if head == "ls" and rest[:1] == ["-la"]:
        rest = rest[1:]
    elif head != "ls":
        rest = None
    if head == "ls" and rest is not None:
        if len(rest) > 1 or (rest and rest[0].startswith("-")):
            raise Deny("ls takes at most one path and no other flag")
        if rest:
            sc.resolve(rest[0])
        return
    n = len(t)
    if head == "cat" and n == 3 and t[1] == "--":
        return sc.regular(t[2])
    if head in ("head", "tail") and n == 5 and t[1] == "-n" and N_RE.match(t[2]) and int(t[2]) <= 500 \
            and t[3] == "--":
        return sc.regular(t[4])
    if head == "grep" and n == 5 and t[1:3] == ["-nF", "--"] and t[3]:
        return sc.regular(t[4])
    if head == "rg" and n == 6 and t[1:4] == ["--no-config", "-nF", "--"] and t[4]:
        return sc.regular(t[5])
    if head == "git" and t[1:2] == ["--no-pager"]:
        g = t[2:]
        if impl and g in IMPL_GIT_DENIED:
            raise Deny("implement mode allows only git forms that cannot write the git directory")
        if g in (["status", "--short"], ["rev-parse", "HEAD"], ["ls-files"],
                 ["diff", "--no-ext-diff", "--no-textconv"],
                 ["show", "--no-ext-diff", "--no-textconv", "HEAD"]):
            return
        if len(g) == 4 and g[0] == "log" and g[1] == "-n" and N_RE.match(g[2]) and int(g[2]) <= 500 \
                and g[3] == "--oneline":
            return
    if t[:2] == ["orca", "orchestration"]:
        return check_orca(sc, t[2:], mode)
    raise Deny("command is not on the Tier 3 allow list")


def n_suite(t):
    return len(t) == 2 and SUITE_RE.match(t[1]) is not None


def check_orca(sc, a, mode):
    if not sc.bound:
        raise Deny("Orca mail is blocked until the dispatch id is bound")
    if a[:1] == ["ask"]:
        if len(a) == 5 and a[1] == "--from" and HANDLE_RE.match(a[2]) and a[3] == "--question" and a[4]:
            return
        raise Deny("ask form is not allowed")
    if a[:1] == ["send"]:
        keys = ["--from", "--type", "--subject", "--body", "--task-id", "--dispatch-id", "--outcome"]
        extra = a[15:]
        if len(a) in (15, 17) and a[1:15:2] == keys:
            v = dict(zip(keys, a[2:15:2]))
            ok = (HANDLE_RE.match(v["--from"]) and v["--type"] == "worker_done" and ID_RE.match(v["--task-id"])
                  and v["--dispatch-id"] == sc.slot["dispatchId"] and v["--outcome"] in ("succeeded", "failed"))
            if ok and not extra:
                return
            if ok and mode == "file" and extra == ["--report-path", sc.draft]:
                return
        raise Deny("worker_done form is not allowed")
    raise Deny("Orca verb is not allowed")


def check_write(sc, name, args, mode):
    if mode != "file":
        raise Deny("body-only mode: write tools are denied")
    only_keys(args, WRITE_KEYS)
    key = WRITE_TOOLS[name]
    if args.get(key) != sc.draft:
        raise Deny("%s is not the registered draft path" % key)
    base = os.path.join(os.path.realpath(sc.home), "orca", sc.sub)
    d = os.path.dirname(sc.draft)
    if os.path.realpath(d) != os.path.join(base, sc.slot["repo"]) or os.path.islink(d) \
            or not os.path.isdir(d) or os.path.islink(base):
        raise Deny("draft directory is missing, not real or not the registered one")
    target = sc.draft
    if os.path.lexists(target) and (os.path.islink(target) or not os.path.isfile(target)
                                    or os.lstat(target).st_nlink > 1):
        raise Deny("draft target is a symlink, a multiply linked file or not a regular file")


def impl_target(sc, p):
    """A write target inside the worktree: no `..`, no protected or linked component, an existing final file is
    regular and singly linked. Every component is checked, so a new file under a linked directory is denied."""
    if not isinstance(p, str) or not p or "\0" in p:
        raise Deny("bad path")
    full = p if os.path.isabs(p) else os.path.join(sc.wt, p)
    if ".." in full.split(os.sep):
        raise Deny("path has a '..' component")
    full = os.path.normpath(full)
    if full == sc.wt or not inside(full, sc.wt):
        raise Deny("path is outside the registered worktree")
    parts = os.path.relpath(full, sc.wt).split(os.sep)
    cur = sc.wt
    for i, part in enumerate(parts):
        if part in PROTECTED:
            raise Deny("path component %s is protected" % part)
        cur = os.path.join(cur, part)
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(st.st_mode):
            raise Deny("path component is a symlink")
        if i < len(parts) - 1 and not stat.S_ISDIR(st.st_mode):
            raise Deny("path component is not a directory")
        if i == len(parts) - 1 and (not stat.S_ISREG(st.st_mode) or st.st_nlink > 1):
            raise Deny("target is not a regular, singly linked file")
    if not inside(os.path.realpath(full), sc.wt):
        raise Deny("path is outside the registered worktree")


def check_impl_write(sc, name, args):
    targets = []

    def walk(obj, depth):
        if depth > IMPL_MAX_DEPTH:
            raise Deny("edit arguments are nested too deep")
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in PATH_KEYS:
                    targets.append(v)
                elif k in IMPL_EDIT_KEYS:
                    walk(v, depth + 1)
                else:
                    raise Deny("unknown argument key: %s" % k)
        elif isinstance(obj, list):
            for v in obj:
                walk(v, depth + 1)

    walk(args, 0)
    key = IMPL_WRITE_TOOLS[name]
    if (key is not None and key not in args) or not targets:
        raise Deny("%s needs %s" % (name, key or "a path"))
    if key is not None and set(args) & PATH_KEYS != {key}:
        raise Deny("%s names its target %s only" % (name, key))
    for p in targets:
        impl_target(sc, p)


def check_impl_tool(sc, name, args):
    if name == "run_command":
        return check_command(sc, args, "impl", impl=True)
    if name in IMPL_READ_ARGS:
        path_key, others = IMPL_READ_ARGS[name]
        only_keys(args, {path_key} | others)
        if path_key not in args:
            raise Deny("%s needs %s" % (name, path_key))
        sc.resolve(args[path_key])
        return
    if name in IMPL_WRITE_TOOLS:
        return check_impl_write(sc, name, args)
    if name == "exit_plan_mode":
        return
    raise Deny("tool %r is not allowed for the Tier 3 implementer" % name)


def check_tool(sc, name, args, mode):
    if name == "run_command":
        return check_command(sc, args, mode)
    reads = ADVISE_READ_ARGS if sc.advise else READ_ARGS
    if name in reads:
        path_key, others = reads[name]
        only_keys(args, {path_key} | others)
        if path_key not in args:
            raise Deny("%s needs %s" % (name, path_key))
        sc.resolve(args[path_key])
        return
    if name in WRITE_TOOLS:
        return check_write(sc, name, args, mode)
    if name == "invoke_subagent":
        only_keys(args, EXPLORER_KEYS)
        if args.get("TypeName") != EXPLORER or args.get("Model") not in EXPLORER_MODELS:
            raise Deny("only tier3_explorer with Model inherit (or omitted) may be invoked")
        return
    if name == "exit_plan_mode":
        return
    raise Deny("tool %r is not allowed for Tier 3" % name)


def _decide(payload, home=None, mode=None):
    home = os.path.realpath(home or os.path.expanduser("~"))
    mode = mode or MODE
    if not isinstance(payload, dict):
        return {}
    tag = "tier3-readonly"
    try:
        # Scope first, from whatever well-formed candidates there are: outside the namespace the answer is `{}`
        # whatever else is malformed.
        cwd, paths = payload.get("cwd"), payload.get("workspacePaths")
        cands = [c for c in [cwd] + (paths if isinstance(paths, list) else [paths]) if isinstance(c, str) and c]
        if not any(reserved(home, c) for c in cands):
            return {}
        if cwd is not None and not isinstance(cwd, str):
            raise Deny("cwd is not a string")
        if paths is not None and not (isinstance(paths, list) and all(isinstance(p, str) for p in paths)):
            raise Deny("workspacePaths is not a list of strings")
        paths = paths or []
        slot = load_slot(home)
        tier3_mode = slot.get("tier3Mode", "draft")
        if tier3_mode not in MODEL_ALLOW:
            raise Deny("Tier 3 slot is malformed")
        model = slot.get("model")
        if ("model" in slot or tier3_mode == "advise") and model not in MODEL_ALLOW[tier3_mode]:
            raise Deny("slot model is missing or not allowed for %s mode" % tier3_mode)
        wt_name = os.path.basename(slot["worktree"])
        is_impl_wt = wt_name.startswith(IMPL_PREFIX)
        if tier3_mode == "draft" and (is_impl_wt or wt_name.startswith(ADVICE_PREFIX)):
            raise Deny("draft mode refuses a %s* or %s* worktree" % (IMPL_PREFIX, ADVICE_PREFIX))
        if tier3_mode == "advise" and not wt_name.startswith(ADVICE_PREFIX):
            raise Deny("advise mode needs a %s* worktree" % ADVICE_PREFIX)
        if tier3_mode == "implement":
            tag = "tier3-impl"
            if not is_impl_wt:
                raise Deny("implement mode needs a %s* worktree" % IMPL_PREFIX)
        sc = Scope(home, slot)
        if not cwd or os.path.realpath(cwd) != sc.wt:
            raise Deny("cwd is missing or is not the registered worktree")
        for p in paths:
            if reserved(home, p) and os.path.realpath(p) != sc.wt:
                raise Deny("workspace path is not the registered worktree")
        call = payload.get("toolCall")
        if not isinstance(call, dict) or not isinstance(call.get("name"), str):
            raise Deny("tool call is missing")
        args = call.get("args")
        if args is None:
            args = {}
        if not isinstance(args, dict):
            raise Deny("tool arguments are not an object")
        if tag == "tier3-impl":
            check_impl_tool(sc, call["name"], args)
        else:
            check_tool(sc, call["name"], args, mode)
    except Deny as e:
        return {"decision": "deny", "reason": "%s: %s" % (tag, e)}
    except Exception as e:  # fail closed inside the reserved namespace
        return {"decision": "deny", "reason": "%s: internal error (%s)" % (tag, type(e).__name__)}
    return {"decision": "allow", "reason": "%s: allowed" % tag}


def log_call(home, payload, decision):
    """One JSON line per call: time, tool, sorted arg keys, cwd, decision, reason. Never arg values. Best effort."""
    try:
        call = payload.get("toolCall") if isinstance(payload, dict) else None
        call = call if isinstance(call, dict) else {}
        args = call.get("args")
        cwd = payload.get("cwd") if isinstance(payload, dict) else None
        row = {"time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "tool": call.get("name"),
               "argKeys": sorted(str(k) for k in args) if isinstance(args, dict) else None,
               "cwd": cwd if isinstance(cwd, str) else None, "decision": decision.get("decision", "none"),
               "reason": decision.get("reason")}
        state = os.path.join(home, ".local", "state", "orca")
        path = os.path.join(state, LOG_NAME)
        # Never follow a link: check every directory below home before mkdir, then the result and the log files.
        cur = home
        for part in (".local", "state", "orca"):
            cur = os.path.join(cur, part)
            if os.path.islink(cur):
                return
        os.makedirs(state, exist_ok=True)
        if os.path.realpath(state) != state or os.path.islink(path) or os.path.islink(path + ".1"):
            return
        try:
            if os.lstat(path).st_size > LOG_CAP:
                os.replace(path, path + ".1")
        except OSError:
            pass
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except Exception:
        pass


def decide(payload, home=None, mode=None):
    out = _decide(payload, home, mode)
    log_call(os.path.realpath(home or os.path.expanduser("~")), payload, out)
    return out


def main():
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        payload = None
    json.dump(decide(payload), sys.stdout)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
