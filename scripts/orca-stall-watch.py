#!/usr/bin/env python3
"""Report the first Orca worker terminal that is alive but no longer making progress.

Read-only: the only child processes are `orca orchestration worker-list --run <id> --json` and
`orca terminal read --terminal <handle>`. Nothing is sent, released, restarted or written, and no
model is called.

A terminal is busy while the TUI busy marker `esc interrupt` appears anywhere on its screen;
a busy terminal is never a stall. The watched set is every unsettled worker terminal of the run
plus every --expect handle (always watched, settled or not; dispatch id from any row, "-" if
none). An idle tail that stops changing for --idle-minutes is reported once, in one line:

    STALL <terminal> dispatch=<dispatch-id|-> idle=<minutes>m last=<last screen line>

When a terminal's worktree path is known (--worktree HANDLE=PATH, else the worker row's
worktree, else resource.worktree), the session database is authoritative: a session row whose
time_updated is within --idle-minutes is activity; an older one is a stall on the same line.
A stamp more than FUTURE_STAMP_TOLERANCE_MS ahead of the sampled clock is unusable and falls
back to the screen window: trusting it would pin idle at 0 forever and hide a stall.
With no resolved path anywhere the run stays screen-only and stdout is unchanged, while one
stderr line names every watched handle without a worktree path. Any database problem falls
back to the screen window in the same way. Either fallback adds at most one stderr line:

    note: screen-only fallback: <handle>=<reason>[, ...]

Usage: orca-stall-watch.py --run RUN_ID [--idle-minutes 5] [--poll-seconds 60]
       [--max-minutes 55] [--expect HANDLE]... [--worktree HANDLE=PATH]...
       [--session-db PATH]
Exit: 0 on the first STALL or UNREADABLE line; 2 when --max-minutes elapses with no stall
(same convention as orca-watch.py).
"""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import urllib.parse

TAIL_LINES = 5
BUSY_MARKER = "esc interrupt"
SETTLED_TERMINAL_STATES = frozenset({"released", "reclaimable"})
SETTLED_WORKER_STATES = frozenset({"succeeded", "failed", "abandoned"})
SETTLED_DISPATCH_STATES = frozenset({"completed", "failed"})
DEFAULT_SESSION_DB = "~/.local/share/opencode-v2/data/opencode/opencode.db"
# A stamp further ahead of the sampled wall clock than this is clock skew, not activity.
FUTURE_STAMP_TOLERANCE_MS = 5000

ANSI_CSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
SPACE_RE = re.compile(r"\s+")
DURATION_RE = re.compile(r"\b\d+(?:\.\d+)?\s?(?:ms|s|sec|secs|seconds|m|min|mins|minutes|h|hr|hrs|hours)\b")
COUNTER_RE = re.compile(r"\b\d+(?:\.\d+)?k?\s?(?:tokens?|tok)\b")
PERCENT_RE = re.compile(r"\b\d+(?:\.\d+)?\s?%")
SPINNER_RE = re.compile("[\u2800-\u28ff\u2722\u2723\u2726\u2727\u2732\u2733\u2734\u273b\u273d\u2740\u2741]")


def strip_ansi(text):
    return ANSI_CSI_RE.sub("", text)


def collapse(text):
    return SPACE_RE.sub(" ", text).strip()


def normalise_line(line):
    """Strip ANSI and collapse whitespace, then blank volatile duration/counter/spinner tokens."""
    text = collapse(strip_ansi(str(line)))
    if not text:
        return ""
    text = DURATION_RE.sub("<t>", text)
    text = COUNTER_RE.sub("<t>", text)
    text = PERCENT_RE.sub("<p>", text)
    text = SPINNER_RE.sub("<s>", text)
    return collapse(text)


def normalise_tail(text, count=TAIL_LINES):
    """The last `count` non-empty lines, normalised so a ticking TUI timer alone is invisible."""
    lines = [clean for clean in (normalise_line(line) for line in str(text or "").splitlines()) if clean]
    return lines[-count:]


def tail_hash(text, count=TAIL_LINES):
    return hashlib.sha256("\n".join(normalise_tail(text, count)).encode("utf-8")).hexdigest()


def last_line(text):
    """The raw (un-normalised) last non-empty line: ANSI stripped, whitespace collapsed, digits kept."""
    for line in reversed(str(text or "").splitlines()):
        clean = collapse(strip_ansi(line))
        if clean:
            return clean
    return ""


def classify_screen(text):
    """Busy if the marker appears anywhere on the normalised screen; a five-line tail can miss it."""
    lines = [normalise_line(line) for line in str(text or "").splitlines()]
    return "busy" if BUSY_MARKER in collapse(" ".join(lines)) else "idle"


def is_settled(row):
    """Settled on any documented settled enum value; every unrecognised value stays live."""
    if not isinstance(row, dict):
        return False
    states = ((row.get("terminalState"), SETTLED_TERMINAL_STATES),
              (row.get("workerState"), SETTLED_WORKER_STATES),
              (row.get("dispatchStatus"), SETTLED_DISPATCH_STATES))
    return any(isinstance(value, str) and value in settled for value, settled in states)


def valid_worker_payload(payload):
    """True only for a well-formed successful envelope; parse_worker_list's fail-closed checks.

    A valid empty result stays valid here, so main() still reports it as a clean TIMEOUT: only a
    broken envelope (not a dict, ok not True, or an error key) is reported as unreadable.
    """
    return (isinstance(payload, dict) and payload.get("ok") is True
            and "error" not in payload and "errors" not in payload)


def parse_worker_list(payload, run_id=None):
    """Rows of `run_id` (any run when omitted), latest row per dispatch id, [] on any malformed shape.

    A JSON text that does not decode also yields [] here; main() reports that case as an
    unreadable worker list because it must distinguish a broken invocation from a valid empty set.
    """
    if isinstance(payload, (bytes, bytearray)):
        payload = payload.decode("utf-8", "replace")
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except (TypeError, ValueError):
            return []
    if not valid_worker_payload(payload):
        return []
    result = payload.get("result")
    workers = result.get("workers") if isinstance(result, dict) else None
    if not isinstance(workers, list):
        return []
    rows = []
    for raw in workers:
        if not isinstance(raw, dict) or (run_id is not None and raw.get("runId") != run_id):
            continue
        terminal = raw.get("agentTerminalHandle")
        dispatch_id = raw.get("dispatchId")
        row = {
            "dispatch_id": dispatch_id if isinstance(dispatch_id, str) and dispatch_id else None,
            "terminal": terminal if isinstance(terminal, str) else "",
            "settled": is_settled(raw),
        }
        worktree = row_worktree(raw)
        if worktree:
            row["worktree"] = worktree
        rows.append(row)
    latest, order = {}, []
    for index, row in enumerate(rows):
        key = row["dispatch_id"] or "\x00%d" % index
        if key not in latest:
            order.append(key)
        latest[key] = row
    return [latest[key] for key in order]


def active_terminals(workers, expected=()):
    """Unsettled terminals, plus EVERY non-blank --expect handle, deduped and sorted.

    An --expect handle is always watched, whatever its worker rows say: a retained master always
    has settled rows, and silently dropping it made --expect a no-op. Its dispatch id comes from
    any row for that terminal (settled or not) and is "-" when no row mentions it.
    """
    dispatch_by_terminal = {}
    for row in workers:
        terminal = row.get("terminal")
        if terminal:
            dispatch_by_terminal.setdefault(terminal, row.get("dispatch_id") or "-")
    active = {}
    for row in workers:
        terminal = row.get("terminal")
        if not terminal or row.get("settled"):
            continue
        active.setdefault(terminal, row.get("dispatch_id") or "-")
    for handle in expected or ():
        handle = (handle or "").strip()
        if handle:
            active.setdefault(handle, dispatch_by_terminal.get(handle, "-"))
    return [{"terminal": terminal, "dispatch": active[terminal]} for terminal in sorted(active)]


class IdleTracker:
    """How long each terminal's idle tail has been unchanged, measured only by the injected clock."""

    def __init__(self, clock, idle_seconds):
        self.clock = clock
        self.idle_seconds = idle_seconds
        self._state = {}

    def observe(self, terminal, screen):
        now = self.clock.now()
        last = last_line(screen)
        if classify_screen(screen) == "busy":
            self._state[terminal] = {"since": now, "hash": None, "busy": True}
            return {"idle_secs": 0.0, "crossed": False, "busy": True, "last": last}
        digest = tail_hash(screen)
        state = self._state.get(terminal)
        if state is None or state["busy"] or state["hash"] != digest:
            state = {"since": now, "hash": digest, "busy": False}
            self._state[terminal] = state
        idle = max(0.0, now - state["since"])
        return {"idle_secs": idle, "crossed": idle >= self.idle_seconds, "busy": False, "last": last}

    def reset(self, terminal):
        """Forget a terminal's screen window so the next idle poll starts measuring afresh."""
        self._state.pop(terminal, None)


def stall_line(terminal, dispatch, idle_secs, last):
    return "STALL %s dispatch=%s idle=%dm last=%s" % (terminal, dispatch or "-", int(idle_secs) // 60, last)


class Clock:
    def now(self):
        return time.monotonic()

    def sleep(self, seconds):
        time.sleep(seconds)


def worker_list_argv(run_id):
    return ["orca", "orchestration", "worker-list", "--run", run_id, "--json"]


def terminal_read_argv(handle):
    return ["orca", "terminal", "read", "--terminal", handle]


def default_run_orca(argv):
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, errors="replace")
    except OSError as exc:
        return 127, "", str(exc)
    except UnicodeDecodeError as exc:
        return 1, "", "undecodable child output: %s" % (exc,)
    return proc.returncode, proc.stdout, proc.stderr


def positive_int(value):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError("not an integer: %r" % (value,))
    if number <= 0:
        raise argparse.ArgumentTypeError("must be positive: %r" % (value,))
    return number


def worktree_argument(value):
    """Parse HANDLE=PATH by splitting on the FIRST '='; a malformed pair is a usage error."""
    handle, separator, path = str(value).partition("=")
    if not separator or not handle or not path:
        raise argparse.ArgumentTypeError("expected HANDLE=PATH: %r" % (value,))
    return handle, path


def row_worktree(raw):
    """A row's own worktree, else resource.worktree; None when neither is a non-empty string."""
    if not isinstance(raw, dict):
        return None
    value = raw.get("worktree")
    if isinstance(value, str) and value:
        return value
    resource = raw.get("resource")
    value = resource.get("worktree") if isinstance(resource, dict) else None
    return value if isinstance(value, str) and value else None


def worktree_paths(rows, cli_paths):
    """Handle -> path: an explicit --worktree wins over a row, which wins over resource.worktree."""
    paths = {}
    for row in rows:
        terminal = row.get("terminal")
        if terminal and row.get("worktree"):
            paths.setdefault(terminal, row["worktree"])
    paths.update({handle: path for handle, path in cli_paths.items() if handle and path})
    return paths


def normalise_directory(directory):
    """expanduser, then strip trailing slashes, then resolve symlinks: both sides use this."""
    expanded = os.path.expanduser(str(directory))
    return os.path.realpath(expanded.rstrip("/") or "/")


def newest_timestamp(values):
    """The largest numeric timestamp among `values`, else the first value (a malformed one)."""
    numbers = []
    for value in values:
        try:
            numbers.append(int(value))
        except (TypeError, ValueError):
            continue
    return max(numbers) if numbers else values[0]


def session_activity_ms(db_path, directory):
    """The newest session.time_updated (epoch ms) for `directory`, plus a reason when unavailable.

    Every stored directory is read (GROUP BY directory) and compared by realpath equality, so a
    trailing slash or a symlinked spelling on either side still matches while a sibling prefix
    never does. Read-only by construction: mode=ro never creates or writes the database, and the
    short timeout fails a locked database fast instead of hanging. Any sqlite3 error other than an
    anchored missing-table error is "db unreadable" (locked, not-a-database, a missing column); an
    empty file lands on "no session table".
    """
    path = os.path.expanduser(str(db_path))
    if not os.path.exists(path):
        return None, "db missing"
    requested = normalise_directory(directory)
    uri = "file:" + urllib.parse.quote(path, safe="/") + "?mode=ro"
    connection = None
    try:
        connection = sqlite3.connect(uri, uri=True, timeout=0.1)
        rows = connection.execute(
            "SELECT directory, MAX(time_updated) FROM session GROUP BY directory").fetchall()
    except sqlite3.Error as exc:
        if "no such table" in str(exc).lower():
            return None, "no session table"
        return None, "db unreadable"
    finally:
        if connection is not None:
            connection.close()
    matched = [stamp for candidate, stamp in rows or ()
               if isinstance(candidate, str) and stamp is not None
               and normalise_directory(candidate) == requested]
    if not matched:
        return None, "no session row"
    value = newest_timestamp(matched)
    try:
        stamp = int(value)
    except (TypeError, ValueError):
        return None, "malformed timestamp"
    return (stamp, None) if stamp > 0 else (None, "malformed timestamp")


def fallback_note(notes):
    """The one stderr line: fallback handles in lexicographic order, with their reason."""
    return "note: screen-only fallback: " + ", ".join(
        "%s=%s" % (handle, notes[handle]) for handle in sorted(notes))


def default_now_ms():
    return int(time.time() * 1000)


def main(argv=None, clock=None, run_orca=default_run_orca, now_ms=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True, help="run id whose workers are watched")
    parser.add_argument("--idle-minutes", type=positive_int, default=5,
                        help="report a terminal whose idle tail is unchanged this long")
    parser.add_argument("--poll-seconds", type=positive_int, default=60, help="delay between polls")
    parser.add_argument("--max-minutes", type=positive_int, default=55, help="give up after this long")
    parser.add_argument("--expect", action="append", default=[], metavar="HANDLE",
                        help="always watch this terminal handle, even when its worker rows are "
                             "settled (repeatable); its dispatch id comes from any row for it")
    parser.add_argument("--worktree", action="append", default=[], type=worktree_argument,
                        metavar="HANDLE=PATH",
                        help="terminal runs in this worktree (repeatable); beats the row's "
                             "worktree, which beats resource.worktree")
    parser.add_argument("--session-db", default=DEFAULT_SESSION_DB, metavar="PATH",
                        help="session database that tells an active worker from a stalled one")
    args = parser.parse_args(argv)

    now_ms = now_ms or default_now_ms
    cli_paths = dict(args.worktree)
    clock = clock or Clock()
    tracker = IdleTracker(clock, args.idle_minutes * 60)
    deadline = clock.now() + args.max_minutes * 60
    notes = {}

    def finish(text, code):
        if notes:
            print(fallback_note(notes), file=sys.stderr)
        print(text)
        return code

    while True:
        exit_code, out, _ = run_orca(worker_list_argv(args.run))
        if exit_code != 0:
            return finish("UNREADABLE worker-list", 0)
        try:
            payload = json.loads(out)
        except (TypeError, ValueError):
            return finish("UNREADABLE worker-list", 0)
        if not valid_worker_payload(payload):
            return finish("UNREADABLE worker-list", 0)
        rows = parse_worker_list(payload, args.run)
        targets = active_terminals(rows, args.expect)
        paths = worktree_paths(rows, cli_paths)
        for target in targets:
            if not paths.get(target["terminal"]):
                notes.setdefault(target["terminal"], "no worktree path")
        for target in targets:
            handle = target["terminal"]
            read_code, screen, _ = run_orca(terminal_read_argv(handle))
            if read_code != 0:
                return finish("UNREADABLE %s" % handle, 0)
            observed = tracker.observe(handle, screen)
            path = paths.get(handle)
            if path:
                now_value = now_ms()
                stamp, reason = session_activity_ms(args.session_db, path)
                if stamp is not None and stamp - now_value > FUTURE_STAMP_TOLERANCE_MS:
                    reason = "future timestamp"
                elif stamp is not None:
                    idle_ms = max(0, now_value - stamp)
                    if idle_ms < args.idle_minutes * 60000:
                        tracker.reset(handle)
                        continue
                    return finish(stall_line(handle, target["dispatch"], idle_ms // 1000,
                                             observed["last"]), 0)
                notes[handle] = reason
            if observed["crossed"]:
                return finish(stall_line(handle, target["dispatch"], observed["idle_secs"],
                                         observed["last"]), 0)
        if clock.now() >= deadline:
            return finish("TIMEOUT: no stall in run=%s after %dm" % (args.run, args.max_minutes), 2)
        clock.sleep(args.poll_seconds)


if __name__ == "__main__":
    sys.exit(main())
