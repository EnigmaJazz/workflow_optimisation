#!/usr/bin/env bash
# Q188 pinned test wrapper for the Tier 3 (Antigravity) implementer.
#
# Usage, from the slot worktree: <tracker checkout>/scripts/tier3-run-tests.sh <suite>
#   suite `py`          python3 -m unittest discover -s tests
#   suite `py:<module>` python3 -m unittest <module>
#
# The worktree comes from the implement-mode slot ~/.local/state/orca/tier3-worker.json, never from argv.
# The tests run under bwrap: every namespace unshared (user and net checked inside), root read-only, HOME
# hidden by a read-only tmpfs, /tmp and /run fresh tmpfs, and the git dirs read-only. The worktree is a tmpfs
# overlay (Codex U2 r1 B2): tests see the tree and can write to it, but no write reaches the host worktree,
# so a test cannot change .envrc, agent settings or tracked files there. The implementer edits files only with
# its edit tools. Inside, HOME is /tmp/home and TMPDIR is /tmp. Every check that cannot pass fails closed:
#   exit 2  refused before bwrap (usage, slot, cwd, git pointer, hard link, scan error)
#   exit 3  the sandbox could not be made or verified (bwrap missing or failed, namespace or mount check)
#   other   the exit status of the test run (124 on timeout)
set -euo pipefail
export PATH=/usr/local/bin:/usr/bin:/bin
LIMIT=900
die() { echo "tier3-run-tests: $1 (fail closed)" >&2; exit "${2:-2}"; }

[ $# -eq 1 ] || die "usage: tier3-run-tests.sh <suite>"
suite=$1
[[ $suite =~ ^py(:[A-Za-z_][A-Za-z0-9_.]*)?$ ]] || die "suite must be py or py:<module>"
if [ "$suite" = py ]; then run=(python3 -m unittest discover -s tests); else run=(python3 -m unittest "${suite#py:}"); fi

home=$(cd "${HOME:?}" && pwd -P) || die "HOME is not a directory"
# Prints the worktree, its gitdir and the common git dir, one per line, after checking the slot and the pointer.
paths=$(python3 -I - "$home" <<'PY'
import json, os, sys
home = sys.argv[1]
def fail(msg):
    sys.exit("tier3-run-tests: " + msg)
try:
    with open(os.path.join(home, ".local", "state", "orca", "tier3-worker.json"), encoding="utf-8") as f:
        slot = json.load(f)
except (OSError, ValueError):
    fail("the Tier 3 slot is missing or unreadable")
if not isinstance(slot, dict) or slot.get("tier3Mode") != "implement":
    fail("the Tier 3 slot is not in implement mode")
wt = slot.get("worktree")
if not isinstance(wt, str) or not os.path.isabs(wt) or os.path.realpath(wt) != wt or not os.path.isdir(wt):
    fail("the slot worktree is not a real absolute directory")
rel = os.path.relpath(wt, os.path.join(home, "ai-workspace", "worktrees")).split(os.sep)
if len(rel) != 2 or rel[0] in ("", ".", "..") or not rel[1].startswith("tier3-impl-"):
    fail("the slot worktree is not ~/ai-workspace/worktrees/<repo>/tier3-impl-<name>")
ptr = os.path.join(wt, ".git")
if os.path.islink(ptr) or not os.path.isfile(ptr):
    fail("the worktree .git is not a regular file")
with open(ptr, encoding="utf-8") as f:
    line = f.readline().rstrip("\n")
if not line.startswith("gitdir: "):
    fail("the worktree .git is not a gitdir pointer")
gitdir = os.path.realpath(os.path.join(wt, line[len("gitdir: "):]))
try:
    with open(os.path.join(gitdir, "commondir"), encoding="utf-8") as f:
        common = os.path.realpath(os.path.join(gitdir, f.readline().rstrip("\n")))
except OSError:
    fail("the worktree gitdir or its commondir is missing")
if not os.path.isdir(os.path.join(common, "objects")):
    fail("the common git dir is missing")
for p in (wt, gitdir, common):
    if "\n" in p:
        fail("a path holds a newline")
print(wt, gitdir, common, sep="\n")
PY
) || die "the slot or the worktree git pointer is not valid"
{ read -r wt; read -r gitdir; read -r common; } <<<"$paths"
[ "$(pwd -P)" = "$wt" ] || die "the current directory is not the slot worktree"

# A file with more than one link can change a file outside the worktree. Ignored files are scanned too.
links=$(find "$wt" -xdev -path "$wt/.git" -prune -o -type f -links +1 -print) || die "the hard-link scan failed"
[ -z "$links" ] || die "the worktree holds a multiply linked file: ${links%%$'\n'*}"

bwrap=${TIER3_RUN_TESTS_BWRAP:-/usr/bin/bwrap}  # test-only override; production leaves it unset
[ -x "$bwrap" ] || die "bwrap is not available at $bwrap" 3
host_user=$(readlink /proc/self/ns/user) && host_net=$(readlink /proc/self/ns/net) \
  || die "cannot read the host namespaces" 3

args=(--unshare-all --die-with-parent --new-session --cap-drop ALL --clearenv
      --setenv PATH /usr/local/bin:/usr/bin:/bin --setenv HOME /tmp/home --setenv TMPDIR /tmp
      --setenv LANG C.UTF-8 --setenv PYTHONDONTWRITEBYTECODE 1
      --ro-bind / / --tmpfs /run --tmpfs /tmp --dir /tmp/home --dev /dev --proc /proc
      --tmpfs "$home" --ro-bind "$common" "$common")
case $gitdir/ in "$common"/*) ;; *) args+=(--ro-bind "$gitdir" "$gitdir") ;; esac
args+=(--overlay-src "$wt" --tmp-overlay "$wt" --ro-bind "$wt/.git" "$wt/.git" --remount-ro "$home" --chdir "$wt")

# Inside: the user and net namespaces differ from the host's, and the hidden HOME is read-only.
inner='u=$(readlink /proc/self/ns/user) && n=$(readlink /proc/self/ns/net) && [ "$u" != "$1" ] && [ "$n" != "$2" ] \
  || { echo "tier3-run-tests: namespace check failed inside the sandbox" >&2; exit 97; }
if ( : > "$3/.tier3-probe" ) 2>/dev/null; then echo "tier3-run-tests: HOME is writable inside" >&2; exit 97; fi
shift 3; exec "$@"'
"$bwrap" "${args[@]}" -- /bin/sh -c "$inner" sh "$host_user" "$host_net" "$home" /bin/true || die "the sandbox check failed (bwrap, namespace or mount)" 3
set +e
timeout -k 10 "$LIMIT" "$bwrap" "${args[@]}" -- /bin/sh -c "$inner" sh "$host_user" "$host_net" "$home" "${run[@]}"
rc=$?
set -e
[ "$rc" -ne 97 ] || die "the sandbox check failed during the run" 3
exit "$rc"
