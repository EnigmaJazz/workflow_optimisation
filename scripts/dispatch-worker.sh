#!/usr/bin/env bash
# Start an Orca supervised worker after making sure its checkout has a CodeGraph index.
# Usage: dispatch-worker.sh <worktree-dir> <orca orchestration worker-start args...>
# The worktree selector is passed as path:<dir>; do not repeat --worktree in the args.
# For `--agent codex` with an inline --spec, roles/codex-commands.md (the command policy) is
# prepended to the spec so Codex plans around its approval list.
# OpenCode 2 dispatches are retained for reuse; every other settled worker is released with
# scripts/release-settled-workers.py (see roles/README.md "Session lifecycle").
# `--agent antigravity` is the Tier 3 planning worker (Q186, D42): a fresh, local, Run-bound launch in a
# reserved ~/ai-workspace/worktrees/<repo>/tier3-<name> checkout, with a Tier 3-only `--change-id <id>`
# (and optional `--base-commit <sha>`) that is not forwarded to Orca. roles/tier-3.md is prepended to the
# spec, the model is Orca's antigravity default (--model is refused), one machine-local slot (~/.local/state/orca/tier3-worker.json) is reserved
# before worker-start, and the installed `tier3-readonly` hook is checked before and after the launch.
set -eu
dir=${1:?usage: dispatch-worker.sh <worktree-dir> <worker-start args...>}
shift
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
"$here/codegraph-ensure.sh" "$dir" >/dev/null

# Record profile and terminal metadata while preserving the worker-start argument vector.
agent=""
terminal=""
run=""
is_codex=0
change_id_flag=0
prev=""
for a in "$@"; do
  [ "$prev" = "--agent" ] && { agent=$a; [ "$a" = "codex" ] && is_codex=1; }
  [ "$prev" = "--terminal" ] && terminal=$a
  [ "$prev" = "--run" ] && run=$a
  [ "$a" = "--change-id" ] && [ "$prev" != "--spec" ] && change_id_flag=1
  prev=$a
done
if [ "$agent" != "antigravity" ] && [ "$change_id_flag" = 1 ]; then
  echo "dispatch-worker: --change-id is only for --agent antigravity" >&2
  exit 2
fi

# Tier 3 helper (Python): validates the launch, reserves the slot, and later binds or drops it.
read -r -d '' TIER3_PY <<'PY' || true
import importlib.util, json, os, re, subprocess, sys
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\Z")  # \Z, not $: a final newline is not part of an id
MODEL = "gemini-pro-orchestrator-neon"
TRACKER_HOOK = ("/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/"
                "scripts/antigravity-tier3-hook.py")
HOME = os.path.expanduser("~")
here = sys.argv[2]
spec = importlib.util.spec_from_file_location("rsw", os.path.join(here, "release-settled-workers.py"))
rsw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rsw)

def refuse(msg, code=10):
    print("dispatch-worker: tier3: " + msg, file=sys.stderr)
    raise SystemExit(code)

def hooks_ok():
    """The named tier3-readonly entry is enabled, matches every tool, and runs exactly the stable tracker hook."""
    # WORKFLOW_TIER3_HOOK is a test-only override; production leaves it unset.
    want = "/usr/bin/python3 " + (os.environ.get("WORKFLOW_TIER3_HOOK") or TRACKER_HOOK)
    try:
        with open(os.path.join(HOME, ".gemini", "config", "hooks.json"), encoding="utf-8") as f:
            entry = json.load(f)["tier3-readonly"]
        if entry.get("enabled", True) is False:
            return False
        for group in entry["PreToolUse"]:
            for h in group["hooks"]:
                if (group.get("matcher") in ("*", "") and h.get("type", "command") == "command"
                        and h.get("command") == want and os.path.isfile(want.split(" ", 1)[1])
                        and isinstance(h.get("timeout"), int) and h["timeout"] > 0):
                    return True
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return False

def git(d, *a):
    """Stdout of a git command, or None when it fails."""
    p = subprocess.run(["git", "-C", d, *a], capture_output=True, text=True)
    return p.stdout.strip("\n") if p.returncode == 0 else None

def prepare(d, outfile, argv):
    keep, brief, cid, base, model, seen = [], None, None, None, False, set()
    i = 0
    while i < len(argv):
        a = argv[i]
        if "dangerously-skip-permissions" in a: refuse("--dangerously-skip-permissions is not allowed")
        if a == "--terminal": refuse("Tier 3 launches a fresh session; --terminal is not allowed")
        takes = a in ("--change-id", "--base-commit", "--spec", "--spec-file", "--model", "--run", "--environment",
                      "--agent", "--task-title")
        if not takes: refuse("unsupported argument " + a)
        if a in seen or (a in ("--spec", "--spec-file") and seen & {"--spec", "--spec-file"}):
            refuse("repeated argument " + a)
        seen.add(a)
        if i + 1 >= len(argv):
            refuse(a + " needs a value")
        v = argv[i + 1] if takes else None
        if a == "--change-id": cid = v
        elif a == "--base-commit": base = v
        elif a in ("--spec", "--spec-file"):
            if brief is not None: refuse("give exactly one brief (--spec or --spec-file)")
            if a == "--spec-file":
                try: v = open(v, encoding="utf-8").read()
                except OSError: refuse("cannot read --spec-file")
            brief = v
            keep.append("--spec"); keep.append(None)
        else:
            if a == "--model":  # Orca cannot build an antigravity launch with --model; its default supplies MODEL
                refuse("do not pass --model: Orca launches antigravity with its default model " + MODEL)
            if a == "--environment" and v != "local": refuse("--environment must be local")
            if a == "--agent" and v != "antigravity": refuse("--agent must be antigravity")
            keep.append(a)
            keep.append(v)
        i += 2
    run = argv[argv.index("--run") + 1] if "--run" in argv else ""
    if not (run and ID.match(run)): refuse("--run is required and must be an Orca run id")
    if "--environment" not in argv: refuse("--environment local is required")
    if not (cid and ID.match(cid)): refuse("--change-id must match [A-Za-z0-9][A-Za-z0-9._-]*")
    if not (brief and brief.strip()): refuse("a nonempty brief is required")
    home = os.path.realpath(HOME)
    parts = os.path.relpath(d, os.path.join(home, "ai-workspace", "worktrees")).split(os.sep) if d.startswith(home + os.sep) else []
    if (not os.path.isabs(d) or os.path.realpath(d) != d or len(parts) != 2 or not ID.match(parts[0])
            or not re.match(r"^tier3-[A-Za-z0-9._-]+\Z", parts[1]) or parts[0] == ".."):
        refuse("checkout must be the canonical ~/ai-workspace/worktrees/<repo>/tier3-<name>")
    repo = parts[0]
    if os.path.realpath(git(d, "rev-parse", "--show-toplevel") or "/nonexistent") != d: refuse("checkout is not a git root")
    if not (base and re.match(r"^[0-9a-f]{40}\Z", base)): refuse("--base-commit <full sha> is required")
    if git(d, "rev-parse", "HEAD") != base: refuse("checkout is not at the agreed base commit")
    status = git(d, "status", "--porcelain", "--untracked-files=all")
    if status is None: refuse("git status failed in the checkout")
    dirty = [l for l in status.splitlines() if l[3:] != ".codegraph" and not l[3:].startswith(".codegraph/")]
    if dirty: refuse("worktree is not clean: " + dirty[0])
    if not hooks_ok():
        refuse("tier3-readonly hook entry is missing or invalid in ~/.gemini/config/hooks.json "
               "(Orca may have rewritten hooks.json); refusing to start")
    if not rsw.reserve({"worktree": d, "runId": run, "dispatchId": None, "repo": repo, "changeId": cid}):
        refuse("a Tier 3 slot already exists; settle and release that worker first", 11)
    role = open(os.path.join(here, "..", "roles", "tier-3.md"), encoding="utf-8").read()
    draft = os.path.join(home, "orca", "plan-drafts", repo, cid + ".md")
    text = "%s\n## Dispatch\nRepository: %s\nChange ID: %s\nDraft path: %s\n\n## Task\n%s" % (role, repo, cid, draft, brief)
    keep[keep.index(None)] = text
    with open(outfile, "wb") as f:
        f.write(b"\0".join(x.encode() for x in keep) + b"\0")

cmd = sys.argv[1]
if cmd == "prepare":
    prepare(sys.argv[3], sys.argv[4], sys.argv[5:])
elif cmd == "bind":    # dir run dispatch
    sys.exit(0 if rsw.update_slot(sys.argv[3], sys.argv[4], None, sys.argv[5]) else 1)
elif cmd == "receipt":  # out: print the id at result.dispatchId or result.dispatch.dispatchId, nowhere else
    try: data = json.loads(sys.argv[3])
    except ValueError: data = None
    res = data.get("result") if isinstance(data, dict) and data.get("ok") is True and not data.get("error") else None
    res = res if isinstance(res, dict) else {}
    disp = res.get("dispatch") if isinstance(res.get("dispatch"), dict) else {}
    ids = {x for x in (res.get("dispatchId"), disp.get("dispatchId")) if x is not None}
    if len(ids) == 1:
        (did,) = ids
        if isinstance(did, str) and re.match(r"^ctx_[A-Za-z0-9]+\Z", did):
            print(did)
            sys.exit(0)
    sys.exit(1)
elif cmd == "hooks":
    sys.exit(0 if hooks_ok() else 1)
elif cmd == "model":    # dir: the agy process in the checkout must run exactly MODEL (Orca's default supplies it)
    import time
    # WORKFLOW_TIER3_PROC and WORKFLOW_TIER3_MODEL_WAIT are test-only overrides; production leaves them unset.
    proc = os.environ.get("WORKFLOW_TIER3_PROC") or "/proc"
    deadline = time.time() + float(os.environ.get("WORKFLOW_TIER3_MODEL_WAIT") or 30)
    d = sys.argv[3]
    while True:
        found = []
        for pid in os.listdir(proc):
            if not pid.isdigit():
                continue
            try:
                argv = open(os.path.join(proc, pid, "cmdline"), "rb").read().split(b"\0")
                cwd = os.path.realpath(os.readlink(os.path.join(proc, pid, "cwd")))
            except OSError:
                continue
            argv = [a.decode("utf-8", "replace") for a in argv if a]
            if argv and os.path.basename(argv[0]) == "agy" and cwd == d:
                vals = [argv[i + 1] if a == "--model" and i + 1 < len(argv) else a[8:]
                        for i, a in enumerate(argv) if a == "--model" or a.startswith("--model=")]
                found.append(vals)
        if found:
            sys.exit(0 if all(v == [MODEL] for v in found) else 1)
        if time.time() >= deadline:
            sys.exit(1)
        time.sleep(1)
PY

tier3_kept() {
  echo "dispatch-worker: tier3: start failed or its outcome is uncertain; the slot is kept. Reconcile with Orca worker-list, then remove the slot only with Orca evidence." >&2
}

# Preserve the Codex policy as an inline prefix on its --spec argument.
args=()
if [ "$agent" = "antigravity" ]; then
  argfile=$(mktemp)
  trap 'rm -f "$argfile"' EXIT
  python3 -c "$TIER3_PY" prepare "$here" "$dir" "$argfile" "$@" || exit $?
  mapfile -d '' -t args < "$argfile"
elif [ "$is_codex" = 1 ]; then
  policy=$(cat "$here/../roles/codex-commands.md")
  prev=""
  for a in "$@"; do
    if [ "$prev" = "--spec" ]; then
      a="$policy"$'\n\n'"## Task"$'\n'"$a"
    fi
    args+=("$a")
    prev=$a
  done
else
  args=("$@")
fi

# Capture a worker-start failure without allowing set -e to replace its status.
if out=$(orca orchestration worker-start --worktree "path:$dir" "${args[@]}" --json); then
  :
else
  status=$?
  # Orca documents failed starts that leave a live terminal, so a Tier 3 slot is never cleared here.
  [ "$agent" = "antigravity" ] && tier3_kept
  exit "$status"
fi
# Validate receipts uniformly and return a dispatch id, with distinct errors for each rejection.
if id=$(printf '%s' "$out" | python3 -c '
import json, sys
raw = sys.stdin.read()
def reject(code, reason):
    print("dispatch-worker: " + reason, file=sys.stderr)
    raise SystemExit(code)
if not raw.strip():
    reject(2, "empty dispatch receipt")
try:
    receipt = json.loads(raw)
except (TypeError, ValueError):
    reject(3, "unparseable dispatch receipt")

def walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)

nodes = list(walk(receipt))
for node in nodes:
    status = node.get("status")
    if (node.get("success") is False or node.get("ok") is False
            or (isinstance(status, str) and status.lower() in {"error", "failed", "failure"})
            or bool(node.get("error"))):
        reject(4, "error receipt reported as successful")
dispatch_id = next((node.get("dispatchId") for node in nodes
                    if isinstance(node.get("dispatchId"), str)
                    and node["dispatchId"].startswith("ctx_")), None)
if dispatch_id is None:
    reject(5, "receipt has no valid dispatch id")
print(dispatch_id)
'); then
  :
else
  status=$?
  # A malformed or error receipt cannot prove that no worker started, so a Tier 3 slot is kept.
  [ "$agent" = "antigravity" ] && tier3_kept
  exit "$status"
fi

# Tier 3: take the id from its exact receipt path, bind the slot, then check the guard survived Orca's launch.
if [ "$agent" = "antigravity" ]; then
  id=$(python3 -c "$TIER3_PY" receipt "$here" "$out") || {
    printf 'dispatch-worker: tier3: the receipt has no ok result.dispatchId with a valid id; slot kept pending\n' >&2
    exit 8
  }
  python3 -c "$TIER3_PY" bind "$here" "$dir" "$run" "$id" || {
    printf 'dispatch-worker: tier3: slot for dispatch %s could not be bound; reconcile it with Orca evidence\n' "$id" >&2
    exit 7
  }
  if ! python3 -c "$TIER3_PY" hooks "$here"; then
    printf 'dispatch-worker: tier3: UNGUARDED dispatch %s: tier3-readonly is gone from hooks.json after launch. Stop this exact worker and do not accept its draft; the slot is kept.\n' "$id" >&2
    exit 6
  fi
  if ! python3 -c "$TIER3_PY" model "$here" "$dir"; then
    orca orchestration worker-stop --dispatch "$id" --json >/dev/null 2>&1 || true
    printf 'dispatch-worker: tier3: dispatch %s does not run agy with --model %s in the checkout; stop requested, do not accept its draft; the slot is kept.\n' "$id" gemini-pro-orchestrator-neon >&2
    exit 9
  fi
fi

# Return the validated worker-start receipt (Tier 3: only after validation, binding and the hook recheck).
printf '%s\n' "$out"

retain_dispatch() {
  if ! orca orchestration worker-retain --dispatch "$id" --json >/dev/null; then
    printf 'dispatch-worker: warning: retention failed for dispatch %s\n' "$id" >&2
  fi
}

# Resolve reused terminal profiles from Orca rather than trusting the caller's agent claim.
if [ -n "$terminal" ]; then
  if terminal_list=$(orca terminal list --json); then
    profile=$(printf '%s' "$terminal_list" | python3 -c '
import json, sys
try:
    data = json.load(sys.stdin)
except (TypeError, ValueError):
    raise SystemExit(0)
if not isinstance(data, dict) or data.get("ok") is not True or "error" in data or "errors" in data:
    raise SystemExit(0)
result = data.get("result")
terminals = result.get("terminals") if isinstance(result, dict) else None
if not isinstance(terminals, list):
    raise SystemExit(0)
handle = sys.argv[1]
rows = [entry for entry in terminals if isinstance(entry, dict) and entry.get("handle") == handle]
if len(rows) != 1:
    raise SystemExit(0)
identity = rows[0].get("agentIdentity")
if isinstance(identity, str) and identity and identity == "opencode2":
    print(identity)
' "$terminal")
  else
    profile=""
  fi
else
  profile=$agent
fi

# Retain fresh OpenCode 2 dispatches directly; reused terminals require ownership proof.
owned=0
if [ "$profile" = "opencode2" ] && [ -z "$terminal" ]; then
  retain_dispatch
elif [ "$profile" = "opencode2" ] && [ -n "$terminal" ]; then
  if worker_list=$(orca orchestration worker-list --json); then
    if printf '%s' "$worker_list" | python3 -c '
import json, sys
try:
    data = json.load(sys.stdin)
except (TypeError, ValueError):
    raise SystemExit(1)
if not isinstance(data, dict) or data.get("ok") is not True or "error" in data or "errors" in data:
    raise SystemExit(1)
result = data.get("result")
workers = result.get("workers") if isinstance(result, dict) else None
if not isinstance(workers, list):
    raise SystemExit(1)
handle, dispatch_id, run_id = sys.argv[1:]
rows = [row for row in workers if isinstance(row, dict) and row.get("agentTerminalHandle") == handle]
if len(rows) != 1:
    raise SystemExit(1)
row = rows[0]
tied = row.get("dispatchId") == dispatch_id or (bool(run_id) and row.get("runId") == run_id)
resource = row.get("resource")
if not tied or not isinstance(resource, dict) or resource.get("ownershipState") != "owned":
    raise SystemExit(1)
' "$terminal" "$id" "$run"; then
      owned=1
    fi
  fi
  if [ "$owned" = 1 ]; then
    retain_dispatch
  else
    printf 'dispatch-worker: reused terminal %s: ownership unproven, dispatch not retained\n' "$terminal" >&2
  fi
fi
if [ -n "$terminal" ] && [ -z "$profile" ]; then
  printf 'dispatch-worker: reused terminal %s: profile unresolved, dispatch not retained\n' "$terminal" >&2
fi
# Report the validated dispatch id on stderr without changing the stdout receipt document.
printf 'dispatch-worker: dispatch %s\n' "$id" >&2
