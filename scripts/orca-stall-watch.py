#!/usr/bin/env python3
"""Report the first Orca worker terminal that is alive but no longer making progress.

Read-only: the only child processes are `orca orchestration worker-list --run <id> --json` and
`orca terminal read --terminal <handle>`. Nothing is sent, released, restarted or written, and no
model is called.

A terminal is busy while its tail shows the TUI busy marker `esc interrupt`; a busy terminal is
never a stall. An idle tail that stops changing for --idle-minutes is reported once, in one line:

    STALL <terminal> dispatch=<dispatch-id|-> idle=<minutes>m last=<last screen line>

Usage: orca-stall-watch.py --run RUN_ID [--idle-minutes 5] [--poll-seconds 60]
       [--max-minutes 55] [--expect HANDLE]...
Exit: 0 on the first STALL or UNREADABLE line; 2 when --max-minutes elapses with no stall
(same convention as orca-watch.py).
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time

TAIL_LINES = 5
BUSY_MARKER = "esc interrupt"
SETTLED_TERMINAL_STATES = frozenset({"reclaimable"})
SETTLED_WORKER_STATES = frozenset({"worker_done"})
WORKER_STATE_KEYS = ("workerState", "dispatchStatus")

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


def classify_screen(text, count=TAIL_LINES):
    return "busy" if BUSY_MARKER in " ".join(normalise_tail(text, count)) else "idle"


def is_settled(row):
    """Settled on the documented reclaimable signal or a worker_done state; anything unknown is live."""
    if not isinstance(row, dict):
        return False
    if row.get("terminalState") in SETTLED_TERMINAL_STATES:
        return True
    return any(row.get(key) in SETTLED_WORKER_STATES for key in WORKER_STATE_KEYS)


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
    if not isinstance(payload, dict) or payload.get("ok") is not True:
        return []
    if "error" in payload or "errors" in payload:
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
        rows.append({
            "dispatch_id": dispatch_id if isinstance(dispatch_id, str) and dispatch_id else None,
            "terminal": terminal if isinstance(terminal, str) else "",
            "settled": is_settled(raw),
        })
    latest, order = {}, []
    for index, row in enumerate(rows):
        key = row["dispatch_id"] or "\x00%d" % index
        if key not in latest:
            order.append(key)
        latest[key] = row
    return [latest[key] for key in order]


def active_terminals(workers, expected=()):
    """Unsettled terminals plus --expect handles that no worker row mentions, deduped and sorted."""
    known = {row.get("terminal") for row in workers if row.get("terminal")}
    active = {}
    for row in workers:
        terminal = row.get("terminal")
        if not terminal or row.get("settled"):
            continue
        active.setdefault(terminal, row.get("dispatch_id") or "-")
    for handle in expected or ():
        handle = (handle or "").strip()
        if handle and handle not in known:
            active.setdefault(handle, "-")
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
        proc = subprocess.run(argv, capture_output=True, text=True)
    except OSError as exc:
        return 127, "", str(exc)
    return proc.returncode, proc.stdout, proc.stderr


def positive_int(value):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError("not an integer: %r" % (value,))
    if number <= 0:
        raise argparse.ArgumentTypeError("must be positive: %r" % (value,))
    return number


def main(argv=None, clock=None, run_orca=default_run_orca):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True, help="run id whose workers are watched")
    parser.add_argument("--idle-minutes", type=positive_int, default=5,
                        help="report a terminal whose idle tail is unchanged this long")
    parser.add_argument("--poll-seconds", type=positive_int, default=60, help="delay between polls")
    parser.add_argument("--max-minutes", type=positive_int, default=55, help="give up after this long")
    parser.add_argument("--expect", action="append", default=[], metavar="HANDLE",
                        help="also watch this terminal handle (repeatable)")
    args = parser.parse_args(argv)

    clock = clock or Clock()
    tracker = IdleTracker(clock, args.idle_minutes * 60)
    deadline = clock.now() + args.max_minutes * 60

    while True:
        code, out, _ = run_orca(worker_list_argv(args.run))
        if code != 0:
            print("UNREADABLE worker-list")
            return 0
        try:
            payload = json.loads(out)
        except (TypeError, ValueError):
            print("UNREADABLE worker-list")
            return 0
        for target in active_terminals(parse_worker_list(payload, args.run), args.expect):
            handle = target["terminal"]
            read_code, screen, _ = run_orca(terminal_read_argv(handle))
            if read_code != 0:
                print("UNREADABLE %s" % handle)
                return 0
            observed = tracker.observe(handle, screen)
            if observed["crossed"]:
                print(stall_line(handle, target["dispatch"], observed["idle_secs"], observed["last"]))
                return 0
        if clock.now() >= deadline:
            print("TIMEOUT: no stall in run=%s after %dm" % (args.run, args.max_minutes))
            return 2
        clock.sleep(args.poll_seconds)


if __name__ == "__main__":
    sys.exit(main())
