#!/usr/bin/env bash
# Start an Orca supervised worker after making sure its checkout has a CodeGraph index.
# Usage: dispatch-worker.sh <worktree-dir> <orca orchestration worker-start args...>
# The worktree selector is passed as path:<dir>; do not repeat --worktree in the args.
# For `--agent codex`, roles/tier-4.md (the Tier 4 contract, including the command policy) is prepended to
# the inline --spec. A Codex dispatch needs exactly one inline --spec (no --spec-file) and no --terminal:
# Codex is one-shot, and a terminal-only dispatch to a Codex terminal is refused (exit 2).
# OpenCode 2 dispatches are retained for reuse; every other settled worker is released with
# scripts/release-settled-workers.py (see roles/README.md "Session lifecycle").
# `--agent antigravity` is the Tier 3 planning worker (Q186, D42): a fresh, local, Run-bound launch in a
# reserved ~/ai-workspace/worktrees/<repo>/tier3-<name> checkout, with a Tier 3-only `--change-id <id>`
# (and optional `--base-commit <sha>`) that is not forwarded to Orca. roles/tier-3.md is prepended to the
# spec, the model is pinned, one machine-local slot (~/.local/state/orca/tier3-worker.json) is reserved
# before worker-start, and the installed `tier3-readonly` hook is checked before and after the launch.
# Q188: `--tier3-mode implement` (default `draft`) launches the Tier 3 implementer in a linked
# ~/ai-workspace/worktrees/<repo>/tier3-impl-<name> worktree on a feature branch. It needs `--tier3-impl-live`,
# which Tier 2 passes only after the U4 probe passed and the owner confirmed (roles/tier-2.md). It prepends
# roles/tier-3-implementer.md, writes `tier3Mode: implement` in the slot, refuses a multiply linked file and
# checks the pinned test wrapper with the hook, before and after the launch. `--tier3-impl-probe` (exclusive with
# `--tier3-impl-live`) is the owner-authorized U4 probe path: it takes only a tier3-impl-u4probe-<name> worktree and
# records `tier3Probe: true` in the slot; it never enables production.
set -eu
dir=${1:?usage: dispatch-worker.sh <worktree-dir> <worker-start args...>}
shift
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# D42 plan-draft gate (owner 06/12/26): an implementation dispatch (Tier 3 implement mode, an OpenCode 2
# master, or a re-prompt of a master terminal) must name the change's Tier 3 plan draft with
# `--plan-draft <file>` or say why it is routine with `--routine "<reason>"`. Both flags are consumed here
# and never forwarded. Every gated choice is appended to the dispatch log. Codex and Tier 3 draft
# dispatches are not gated.
plan_draft=""
routine=""
have_draft=0
have_routine=0
gated=0
kept=()
# Scan by position: the argument after a value-taking flag is that flag's value, never a flag, so text
# inside --spec or --task-title (even "--spec" itself) cannot hide or fake a gated flag.
owner=""
for a in "$@"; do
  if [ -n "$owner" ]; then
    case $owner in
      --plan-draft) plan_draft=$a ;;
      --routine) routine=$a ;;
      *)
        { [ "$owner" = "--tier3-mode" ] && [ "$a" = "implement" ]; } && gated=1
        { [ "$owner" = "--agent" ] && [ "$a" = "opencode2" ]; } && gated=1
        kept+=("$a") ;;
    esac
    owner=""
    continue
  fi
  case $a in
    --plan-draft) have_draft=1; owner=$a; continue ;;
    --routine) have_routine=1; owner=$a; continue ;;
    --terminal) gated=1; owner=$a ;;
    --spec|--agent|--run|--tier3-mode|--task-title|--change-id|--base-commit|--environment|--model|--worktree|--profile)
      owner=$a ;;
  esac
  kept+=("$a")
done
if [ "$have_draft" = 1 ] && [ "$have_routine" = 1 ]; then
  echo "dispatch-worker: give --plan-draft or --routine, not both" >&2
  exit 2
fi
if [ "$gated" = 1 ]; then
  draft_log=${WORKFLOW_DISPATCH_DRAFT_LOG:-$HOME/orca/plan-drafts/dispatch-log.tsv}
  if [ "$have_draft" = 1 ]; then
    if [ ! -f "$plan_draft" ] || [ ! -s "$plan_draft" ]; then
      echo "dispatch-worker: D42: --plan-draft $plan_draft is not a non-empty file; dispatch refused" >&2
      exit 3
    fi
    choice="draft"; value=$(realpath "$plan_draft")
    case $value in "$(realpath -m "$HOME/orca/advice")"/*)
      echo "dispatch-worker: D42: --plan-draft $plan_draft is a Tier 3 advice file, not a plan draft; dispatch refused" >&2
      exit 3 ;;
    esac
  elif [ -n "$(printf '%s' "$routine" | tr -d '[:space:]')" ]; then
    choice="routine"; value=$(printf '%s' "$routine" | tr '\t\n' '  ')
  else
    echo "dispatch-worker: D42: an implementation dispatch needs --plan-draft <file> or --routine \"<reason>\" (roles/tier-2.md \"Tier 3 draft (D42)\"); dispatch refused" >&2
    exit 3
  fi
  mkdir -p "$(dirname "$draft_log")"
  printf '%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$dir" "$choice" "$value" >> "$draft_log"
elif [ "$have_draft$have_routine" != 00 ]; then
  echo "dispatch-worker: --plan-draft and --routine apply only to implementation dispatches" >&2
  exit 2
fi
set -- "${kept[@]}"

"$here/codegraph-ensure.sh" "$dir" >/dev/null

# Record profile and terminal metadata while preserving the worker-start argument vector.
agent=""
terminal=""
run=""
is_codex=0
change_id_flag=0
tier3_mode=draft
# Scan by position (as the D42 scan): the argument after a value-taking flag is its value, never a flag.
owner=""
for a in "$@"; do
  if [ -n "$owner" ]; then
    case $owner in
      --agent) agent=$a; [ "$a" = "codex" ] && is_codex=1 ;;
      --terminal) terminal=$a ;;
      --run) run=$a ;;
      --tier3-mode) tier3_mode=$a; change_id_flag=1 ;;
      --change-id) change_id_flag=1 ;;
    esac
    owner=""
    continue
  fi
  case $a in
    --tier3-impl-live|--tier3-impl-probe) change_id_flag=1 ;;
    --agent|--terminal|--run|--tier3-mode|--change-id|--spec|--spec-file|--base-commit|--task-title|--environment|--model|--worktree|--profile)
      owner=$a ;;
  esac
done
if [ "$agent" != "antigravity" ] && [ "$change_id_flag" = 1 ]; then
  echo "dispatch-worker: --change-id, --tier3-mode, --tier3-impl-live and --tier3-impl-probe are only for --agent antigravity" >&2
  exit 2
fi

# Codex is one-shot and always starts fresh with its contract: refuse any terminal route to a Codex terminal,
# and fail closed when the terminal's identity cannot be resolved (Q104).
if [ -n "$terminal" ]; then
  if [ "$is_codex" = 1 ]; then
    echo "dispatch-worker: Codex is one-shot; --agent codex with --terminal is refused. Start a fresh --agent codex dispatch" >&2
    exit 2
  fi
  if ! term_json=$(orca terminal list --json) || ! identity=$(printf '%s' "$term_json" | python3 -c '
import json, sys
try:
    data = json.load(sys.stdin)
except (TypeError, ValueError):
    raise SystemExit(1)
if not isinstance(data, dict) or data.get("ok") is not True or "error" in data or "errors" in data:
    raise SystemExit(1)
result = data.get("result")
terminals = result.get("terminals") if isinstance(result, dict) else None
if not isinstance(terminals, list):
    raise SystemExit(1)
rows = [t for t in terminals if isinstance(t, dict) and t.get("handle") == sys.argv[1]]
ids = [t.get("agentIdentity") for t in rows]
if not rows or not all(isinstance(i, str) and i for i in ids):
    raise SystemExit(1)  # handle not found, or identity missing or null: unresolved
print("codex" if "codex" in ids else "other")
' "$terminal") || [ -z "$identity" ]; then
    echo "dispatch-worker: cannot resolve the identity of terminal $terminal; dispatch refused" >&2
    exit 2
  fi
  if [ "$identity" = "codex" ]; then
    echo "dispatch-worker: terminal $terminal runs Codex, which is one-shot; start a fresh --agent codex dispatch" >&2
    exit 2
  fi
fi

# Tier 3 helper (Python): validates the launch, reserves the slot, and later binds or drops it.
read -r -d '' TIER3_PY <<'PY' || true
import importlib.util, json, os, re, stat, subprocess, sys
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\Z")  # \Z, not $: a final newline is not part of an id
# Per-mode model allowlists, first = default (the hook keeps the same table in MODEL_ALLOW; a test checks they agree).
MODELS = {"draft": ("gemini-pro-orchestrator-neon", "claude-sonnet-5-5-high"),
          "advise": ("claude-opus-5-5-high", "gemini-pro-orchestrator-neon", "gemini-pro-orchestrator", "gemini-4-carbon-high", "gemini-4-neon-high"),
          "implement": ("gemini-pro-orchestrator-neon",)}
TRACKER_HOOK = ("/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/"
                "scripts/antigravity-tier3-hook.py")
TRACKER_WRAPPER = ("/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/"
                   "scripts/tier3-run-tests.sh")
STATUS_IMPL = "git --no-optional-locks --no-pager status --short"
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

def wrapper():
    """The pinned test wrapper path; WORKFLOW_TIER3_WRAPPER is a test-only override."""
    return os.environ.get("WORKFLOW_TIER3_WRAPPER") or TRACKER_WRAPPER

def wrapper_ok():
    w = wrapper()
    return os.path.isabs(w) and not os.path.islink(w) and os.path.isfile(w) and os.access(w, os.X_OK)

def guards_ok(mode):
    return hooks_ok() and (mode != "implement" or wrapper_ok())

def hard_linked(d):
    """The first regular file under d (not .git, same file system, ignored files too) with more than one link."""
    def fail(e):
        raise e
    dev = os.lstat(d).st_dev
    for root, dirs, files in os.walk(d, onerror=fail):
        dirs[:] = [x for x in dirs if not (root == d and x == ".git") and os.lstat(os.path.join(root, x)).st_dev == dev]
        for f in files:
            st = os.lstat(os.path.join(root, f))
            if stat.S_ISREG(st.st_mode) and st.st_nlink > 1:
                return os.path.join(root, f)
    return None

def git(d, *a):
    """Stdout of a git command, or None when it fails."""
    p = subprocess.run(["git", "-C", d, *a], capture_output=True, text=True)
    return p.stdout.strip("\n") if p.returncode == 0 else None

def prepare(d, outfile, argv):
    keep, brief, cid, base, model, seen = [], None, None, None, None, set()
    mode, live, probe = "draft", False, False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--tier3-impl-live", "--tier3-impl-probe"):
            if a in seen: refuse("repeated argument " + a)
            seen.add(a)
            live, probe = live or a == "--tier3-impl-live", probe or a == "--tier3-impl-probe"
            i += 1
            continue
        if "dangerously-skip-permissions" in a: refuse("--dangerously-skip-permissions is not allowed")
        if a == "--terminal": refuse("Tier 3 launches a fresh session; --terminal is not allowed")
        takes = a in ("--change-id", "--base-commit", "--spec", "--spec-file", "--model", "--run", "--environment",
                      "--agent", "--task-title", "--tier3-mode")
        if not takes: refuse("unsupported argument " + a)
        if a in seen or (a in ("--spec", "--spec-file") and seen & {"--spec", "--spec-file"}):
            refuse("repeated argument " + a)
        seen.add(a)
        if i + 1 >= len(argv):
            refuse(a + " needs a value")
        v = argv[i + 1] if takes else None
        if a == "--change-id": cid = v
        elif a == "--base-commit": base = v
        elif a == "--tier3-mode": mode = v
        elif a in ("--spec", "--spec-file"):
            if brief is not None: refuse("give exactly one brief (--spec or --spec-file)")
            if a == "--spec-file":
                try: v = open(v, encoding="utf-8").read()
                except OSError: refuse("cannot read --spec-file")
            brief = v
            keep.append("--spec"); keep.append(None)
        else:
            if a == "--model": model = v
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
    if mode not in MODELS: refuse("--tier3-mode must be draft, advise or implement")
    if model is not None and model not in MODELS[mode]:
        refuse("model must be one of " + ", ".join(MODELS[mode]) + " (mode " + mode + ")")
    model = model or MODELS[mode][0]
    if (live or probe) and mode != "implement":
        refuse("--tier3-impl-live and --tier3-impl-probe are only for --tier3-mode implement")
    if live and probe: refuse("--tier3-impl-live and --tier3-impl-probe are mutually exclusive")
    if mode == "implement" and not (live or probe):
        refuse("implement dispatch stays off until the U4 probe passes and the owner confirms; "
               "only then does Tier 2 pass --tier3-impl-live (roles/tier-2.md)")
    if probe:  # the owner-authorized U4 probe: only a tier3-impl-u4probe-<name> worktree
        name_re = r"^tier3-impl-u4probe-[A-Za-z0-9._-]+\Z"
    elif mode == "implement":  # production never takes a probe worktree
        name_re = r"^tier3-impl-(?!u4probe-)[A-Za-z0-9._-]+\Z"
    elif mode == "advise":
        name_re = r"^tier3-advice-[A-Za-z0-9._-]+\Z"
    else:
        name_re = r"^tier3-(?!impl-|advice-)[A-Za-z0-9._-]+\Z"
    home = os.path.realpath(HOME)
    parts = os.path.relpath(d, os.path.join(home, "ai-workspace", "worktrees")).split(os.sep) if d.startswith(home + os.sep) else []
    if (not os.path.isabs(d) or os.path.realpath(d) != d or len(parts) != 2 or not ID.match(parts[0])
            or not re.match(name_re, parts[1]) or parts[0] == ".."):
        refuse("checkout must be the canonical ~/ai-workspace/worktrees/<repo>/%s<name>"
               % ("tier3-impl-u4probe-" if probe else "tier3-impl-<not u4probe-> " if mode == "implement" else "tier3-advice-" if mode == "advise" else "tier3-"))
    repo = parts[0]
    if os.path.realpath(git(d, "rev-parse", "--show-toplevel") or "/nonexistent") != d: refuse("checkout is not a git root")
    if not (base and re.match(r"^[0-9a-f]{40}\Z", base)): refuse("--base-commit <full sha> is required")
    if git(d, "rev-parse", "HEAD") != base: refuse("checkout is not at the agreed base commit")
    if mode == "implement":  # before any index read: with core.splitIndex set, git status would make the split
        gitdir = git(d, "rev-parse", "--absolute-git-dir")
        split = git(d, "config", "--bool", "core.splitIndex") == "true"
        if not gitdir or split or any(n.startswith("sharedindex.") for n in os.listdir(gitdir)):
            refuse("implement refuses a split index: every index read would touch sharedindex.* in the gitdir")
    status = git(d, "status", "--porcelain", "--untracked-files=all")
    if status is None: refuse("git status failed in the checkout")
    dirty = [l for l in status.splitlines() if l[3:] != ".codegraph" and not l[3:].startswith(".codegraph/")]
    if dirty: refuse("worktree is not clean: " + dirty[0])
    branch = None
    if mode == "implement":
        ptr = os.path.join(d, ".git")
        if os.path.islink(ptr) or not os.path.isfile(ptr): refuse("implement needs a linked worktree (.git file)")
        ref = git(d, "symbolic-ref", "-q", "HEAD") or ""
        branch = ref[len("refs/heads/"):] if ref.startswith("refs/heads/") else ""
        if not branch or branch in ("main", "master"): refuse("implement needs a feature branch, not detached, main or master")
        try: linked = hard_linked(d)
        except OSError: refuse("the hard-link scan failed")
        if linked: refuse("the worktree holds a multiply linked file: " + linked)
        if not wrapper_ok(): refuse("the pinned test wrapper is missing or not executable: " + wrapper())
    if not hooks_ok():
        refuse("tier3-readonly hook entry is missing or invalid in ~/.gemini/config/hooks.json "
               "(Orca may have rewritten hooks.json); refusing to start")
    slot = {"worktree": d, "runId": run, "dispatchId": None, "repo": repo, "changeId": cid}
    if mode in ("implement", "advise"): slot["tier3Mode"] = mode
    slot["model"] = model
    if probe: slot["tier3Probe"] = True
    if not rsw.reserve(slot):
        refuse("a Tier 3 slot already exists; settle and release that worker first", 11)
    if mode == "implement":
        role = open(os.path.join(here, "..", "roles", "tier-3-implementer.md"), encoding="utf-8").read()
        text = ("%s\n## Dispatch\nRepository: %s\nChange ID: %s\nWorktree: %s\nBranch: %s\nBase commit: %s\n"
                "Test command: %s py\nStatus command: %s\n\n## Task\n%s"
                % (role, repo, cid, d, branch, base, wrapper(), STATUS_IMPL, brief))
    elif mode == "advise":
        role = open(os.path.join(here, "..", "roles", "tier-3-advise.md"), encoding="utf-8").read()
        advice = os.path.join(home, "orca", "advice", repo, cid + ".md")
        os.makedirs(os.path.dirname(advice), exist_ok=True)
        text = "%s\n## Dispatch\nRepository: %s\nChange ID: %s\nAdvice path: %s\n\n## Task\n%s" % (role, repo, cid, advice, brief)
    else:
        role = open(os.path.join(here, "..", "roles", "tier-3.md"), encoding="utf-8").read()
        draft = os.path.join(home, "orca", "plan-drafts", repo, cid + ".md")
        text = "%s\n## Dispatch\nRepository: %s\nChange ID: %s\nDraft path: %s\n\n## Task\n%s" % (role, repo, cid, draft, brief)
    keep[keep.index(None)] = text
    if "--model" not in keep: keep += ["--model", model]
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
elif cmd == "hooks":  # mode: the hook, plus the pinned test wrapper in implement mode
    sys.exit(0 if guards_ok(sys.argv[3]) else 1)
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
  contract_file="$here/../roles/tier-4.md"
  if [ ! -f "$contract_file" ] || [ ! -s "$contract_file" ]; then
    echo "dispatch-worker: roles/tier-4.md is missing or empty; a Codex dispatch needs its contract" >&2
    exit 2
  fi
  contract=$(cat "$contract_file")
  case $contract in
    *"# Tier 4: Codex"*) ;;
    *) echo "dispatch-worker: roles/tier-4.md has no \"# Tier 4: Codex\" contract text; a Codex dispatch needs its contract" >&2
       exit 2 ;;
  esac
  if [ -z "$(printf '%s' "$contract" | tr -d '[:space:]')" ]; then
    echo "dispatch-worker: roles/tier-4.md is blank; a Codex dispatch needs its contract" >&2
    exit 2
  fi
  # Scan by position as the D42 scan does: the argument after a value-taking flag is its value, never a flag.
  owner=""
  specs=0
  for a in "$@"; do
    if [ -n "$owner" ]; then
      if [ "$owner" = "--spec" ]; then
        specs=$((specs + 1))
        a="$contract"$'\n\n'"## Task"$'\n'"$a"
      fi
      args+=("$a")
      owner=""
      continue
    fi
    case $a in
      --spec-file)
        echo "dispatch-worker: a Codex dispatch takes an inline --spec; --spec-file is refused" >&2
        exit 2 ;;
      --spec|--agent|--run|--tier3-mode|--task-title|--change-id|--base-commit|--environment|--model|--worktree|--profile|--terminal|--plan-draft|--routine)
        owner=$a ;;
    esac
    args+=("$a")
  done
  if [ "$specs" != 1 ]; then
    echo "dispatch-worker: a Codex dispatch needs exactly one inline --spec (found $specs)" >&2
    exit 2
  fi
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
  if ! python3 -c "$TIER3_PY" hooks "$here" "$tier3_mode"; then
    printf 'dispatch-worker: tier3: UNGUARDED dispatch %s: tier3-readonly is gone from hooks.json (or the implement test wrapper is gone) after launch. Stop this exact worker and do not accept its work; the slot is kept.\n' "$id" >&2
    exit 6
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
