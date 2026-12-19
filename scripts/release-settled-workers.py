#!/usr/bin/env python3
"""Release the terminals of settled workers this Run owns, so sessions do not pile up.

Reads the full `worker-list` view (the concise view has no `resource`). A worker is released only when it is
settled (succeeded or failed), its terminal is reclaimable, and `resource` proves a matching terminal, our
owning dispatch, `owned` and `not_requested`. Retained (OpenCode 2), user-owned, reused, working, pending and
already-released resources are skipped. Each eligible id gets one `worker-release` call per pass.

Tier 3 (Q186, D42): the slot ~/.local/state/orca/tier3-worker.json is cleared only after Orca confirms that
the exact dispatch's terminal is released (an auto-release seen before the pass counts). Dry run changes nothing.
The slot helpers below are also used by scripts/dispatch-worker.sh.

--prune-masters (opt-in, after the release pass): close idle retained OpenCode master terminals of this Run.
Never closes a WORKING master (screen shows "esc interrupt" or "Permission required"), one whose worktree has
uncommitted tracked changes, or one whose terminal cannot be read. Closes a master whose worktree HEAD is merged
into `main` ("merged"), and, per repository, all idle unmerged masters except the newest ("superseded").
Newest = the handle whose last row is latest in worker-list order (rows carry no timestamp).

Usage: release-settled-workers.py [--run RUN_ID] [--dry-run] [--prune-masters]. Exit 1 on a list or release
error, an uncertain release, or a failed master close.
"""
import argparse
import contextlib
import fcntl
import json
import os
import subprocess
import sys
import tempfile

SETTLED = ("succeeded", "failed")
SLOT_KEYS = ("worktree", "runId", "dispatchId", "repo", "changeId")


class OrcaError(Exception):
    pass


def orca(*args):
    # `--environment local`: the quota slot is local, so never use release evidence from an ambient paired environment.
    p = subprocess.run(["orca", "orchestration", *args, "--environment", "local", "--json"],
                       capture_output=True, text=True)
    try:
        data = json.loads(p.stdout)
    except ValueError:
        data = {}
    return p.returncode, data if isinstance(data, dict) else {}


# ---- Tier 3 slot: one machine-local file, mode 0600, updated atomically under a lock ----
def _state_dir():
    return os.path.join(os.path.expanduser("~"), ".local", "state", "orca")


def slot_path():
    return os.path.join(_state_dir(), "tier3-worker.json")


@contextlib.contextmanager
def locked():
    os.makedirs(_state_dir(), mode=0o700, exist_ok=True)
    fd = os.open(os.path.join(_state_dir(), "tier3-worker.lock"), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def read_slot():
    """The slot as a dict, or None when it is missing or malformed."""
    try:
        with open(slot_path(), encoding="utf-8") as f:
            slot = json.load(f)
    except (OSError, ValueError):
        return None
    ok = isinstance(slot, dict) and all(k in slot for k in SLOT_KEYS)
    ok = ok and all(isinstance(slot[k], str) for k in SLOT_KEYS if k != "dispatchId")
    if ok:  # Q188: an absent tier3Mode is draft; implement and draft each need their own worktree namespace
        mode, impl_wt = slot.get("tier3Mode", "draft"), os.path.basename(slot["worktree"]).startswith("tier3-impl-")
        wt = os.path.basename(slot["worktree"])
        ok = ((mode == "draft" and not impl_wt and not wt.startswith("tier3-advice-"))
              or (mode == "implement" and impl_wt)
              or (mode == "advise" and wt.startswith("tier3-advice-")))
        if ok and "tier3Probe" in slot:  # the U4 probe record: true, implement, a tier3-impl-u4probe-* worktree
            ok = (slot["tier3Probe"] is True and mode == "implement"
                  and os.path.basename(slot["worktree"]).startswith("tier3-impl-u4probe-"))
    return slot if ok else None


def write_slot(slot):
    fd, tmp = tempfile.mkstemp(dir=_state_dir(), prefix=".tier3-worker.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(slot, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, slot_path())


def reserve(slot):
    """Create the slot unless one exists (even an unreadable one). True when this caller holds it."""
    with locked():
        if os.path.lexists(slot_path()):
            return False
        write_slot(slot)
        return True


def update_slot(worktree, run, expect_dispatch, new_dispatch=None):
    """Bind (new_dispatch set) or remove (None) the slot that matches worktree, run and dispatch."""
    with locked():
        s = read_slot()
        if not s or s["runId"] != run or s["dispatchId"] != expect_dispatch or (worktree and s["worktree"] != worktree):
            return False
        if new_dispatch:
            write_slot(dict(s, dispatchId=new_dispatch))
        else:
            os.unlink(slot_path())
        return True


# ---- worker rows ----
def list_rows(run):
    """All rows of the full view, following page.nextCursor unchanged. Returns (rows, resolved run)."""
    rows, cursor, seen = [], None, set()
    while True:
        args = ["worker-list", "--full"] + (["--run", run] if run else []) + (["--cursor", cursor] if cursor else [])
        code, data = orca(*args)
        res = data.get("result")
        if (code or data.get("ok") is not True or "error" in data or "errors" in data
                or not isinstance(res, dict) or not isinstance(res.get("workers"), list)):
            raise OrcaError("worker-list failed")
        if not run:
            scope = res.get("scope") if isinstance(res.get("scope"), dict) else {}
            if scope.get("source") not in ("flag", "bound") or not isinstance(scope.get("run"), str):
                raise OrcaError("no single Run resolved; pass --run")
            run = scope["run"]
        rows += [w for w in res["workers"] if isinstance(w, dict)]
        page = res.get("page") if isinstance(res.get("page"), dict) else {}
        cursor = page.get("nextCursor") if page.get("hasMore") else None
        if not cursor:
            return rows, run
        if cursor in seen:
            raise OrcaError("worker-list cursor repeated")
        seen.add(cursor)


def releasable(w, run=None):
    r = w.get("resource")
    handle = w.get("agentTerminalHandle")
    return (
        isinstance(r, dict)
        and w.get("workerState") in SETTLED
        and w.get("terminalState") == "reclaimable"
        and bool(handle) and r.get("terminalHandle") == handle
        and r.get("ownerDispatchId") == w.get("dispatchId")
        and r.get("ownershipState") == "owned"
        and r.get("releaseState") == "not_requested"
        and (run is None or w.get("runId") == run)
    )


def outcome(w):
    """`released` only when the terminal AND the resource are confirmed released for this very dispatch."""
    r = w.get("resource") if isinstance(w.get("resource"), dict) else {}
    handle = w.get("agentTerminalHandle")
    if (w.get("terminalState") == "released" and r.get("releaseState") == "released"
            and r.get("ownershipState") == "released" and bool(handle) and r.get("terminalHandle") == handle
            and r.get("ownerDispatchId") == w.get("dispatchId")):
        return "released"
    state = w.get("terminalState")
    return state if state and state != "released" else "unconfirmed"


# ---- idle master pruning ----
def _git(path, *args):
    p = subprocess.run(["git", "-C", path, *args], capture_output=True, text=True)
    return p.returncode, p.stdout.strip()


def master_working(handle):
    """True/False from the screen tail; None when the terminal cannot be read."""
    p = subprocess.run(["orca", "terminal", "read", "--terminal", handle, "--environment", "local", "--json"],
                       capture_output=True, text=True)
    try:
        term = json.loads(p.stdout)["result"]["terminal"]
        tail = term["tail"]
    except (ValueError, KeyError, TypeError):
        return None
    # A closed terminal still reads ok with status "exited"; only a running one is a master to prune.
    if p.returncode or term.get("status") != "running" or not isinstance(tail, list):
        return None
    text = "\n".join(str(x) for x in tail[-8:])
    return "esc interrupt" in text or "Permission required" in text


def prune_masters(rows, run, dry_run):
    """Close idle retained masters that are merged or superseded. Returns (closed, failed)."""
    masters = {}  # handle -> worktree path; dict order = order of each handle's latest row
    for w in rows:
        r = w.get("resource") if isinstance(w.get("resource"), dict) else {}
        handle, wt = r.get("terminalHandle"), str(r.get("worktreeId") or "")
        if w.get("terminalState") != "retained" or not handle or "::" not in wt or w.get("runId") != run:
            continue
        masters.pop(handle, None)
        masters[handle] = wt.split("::", 1)[1]
    to_close, idle = [], {}
    for handle, path in masters.items():
        code, common = _git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")
        if code or not common or master_working(handle) is not False:
            continue
        code, dirty = _git(path, "status", "--porcelain", "--untracked-files=no")
        if code or dirty:
            continue
        if _git(path, "merge-base", "--is-ancestor", "HEAD", "main")[0] == 0:
            to_close.append((handle, "merged"))
        else:
            idle.setdefault(common, []).append(handle)
    for handles in idle.values():
        to_close += [(h, "superseded") for h in handles[:-1]]
    closed = failed = 0
    for handle, reason in to_close:
        if dry_run:
            print(f"would close {handle} ({reason})")
            continue
        p = subprocess.run(["orca", "terminal", "close", "--terminal", handle, "--environment", "local", "--json"],
                           capture_output=True, text=True)
        if p.returncode:
            failed += 1
            print(f"close failed {handle}", file=sys.stderr)
        else:
            closed += 1
            print(f"closed {handle} ({reason})")
    return closed, failed


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--run")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--prune-masters", action="store_true")
    a = p.parse_args(argv)
    try:
        rows, run = list_rows(a.run)
        todo = list({w["dispatchId"]: w for w in rows if releasable(w, run)}.values())
        if a.dry_run:
            for w in todo:
                verdict = ((w.get("projection") or {}).get("liveness") or {}).get("verdict")
                print(f"would release {w['dispatchId']} (liveness {verdict})")
            print(f"{len(todo)} matched")
            if a.prune_masters:
                prune_masters(rows, run, True)
            return 0
        failed = {}
        for w in todo:
            code, reply = orca("worker-release", "--dispatch", w["dispatchId"])
            failed[w["dispatchId"]] = code != 0 or reply.get("ok") is not True or "error" in reply or "errors" in reply
        if todo:
            rows, _ = list_rows(a.run or run)
    except OrcaError as e:
        print(f"release-settled-workers: {e}", file=sys.stderr)
        return 1
    by_id = {w.get("dispatchId"): w for w in rows if w.get("runId") == run}
    released, bad = 0, 0
    for w in todo:
        d = w["dispatchId"]
        state = outcome(by_id.get(d, {}))
        if failed[d] and state != "release_unknown":
            state = "error"
        released += state == "released"
        bad += state not in ("released", "retained")
        print(f"{d} {state}")
    slot = read_slot()
    if (slot and slot["runId"] == run and slot["dispatchId"] and not failed.get(slot["dispatchId"])
            and outcome(by_id.get(slot["dispatchId"], {})) == "released"):
        update_slot(slot["worktree"], slot["runId"], slot["dispatchId"])
    print(f"{released} released")
    pruned_failed = 0
    if a.prune_masters:
        closed, pruned_failed = prune_masters(rows, run, False)
        print(f"{closed} masters closed, {pruned_failed} failed")
    return 1 if bad or pruned_failed else 0


if __name__ == "__main__":
    sys.exit(main())
