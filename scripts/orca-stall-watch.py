#!/usr/bin/env python3
"""Report the first Orca worker terminal that is alive but no longer making progress.

Read-only: the only child processes are `orca orchestration worker-list --run <id> --json` and
`orca terminal read --terminal <handle>`. Nothing is sent, released, restarted or written, and no
model is called.

A terminal is busy while the TUI busy marker `esc interrupt` appears anywhere on its screen; a
busy terminal is never a stall. The watched set is every unsettled worker terminal of the run
plus every --expect handle; an --expect handle is always watched, whatever its worker rows say
(settled or not), and its dispatch id comes from any row for that terminal, "-" when there is
none. An idle tail that stops changing for --idle-minutes is reported once, in one line:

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
SETTLED_TERMINAL_STATES = frozenset({"released", "reclaimable"})
SETTLED_WORKER_STATES = frozenset({"succeeded", "failed", "abandoned"})
SETTLED_DISPATCH_STATES = frozenset({"completed", "failed"})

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


def main(argv=None, clock=None, run_orca=default_run_orca):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True, help="run id whose workers are watched")
    parser.add_argument("--idle-minutes", type=positive_int, default=5,
                        help="report a terminal whose idle tail is unchanged this long")
    parser.add_argument("--poll-seconds", type=positive_int, default=60, help="delay between polls")
    parser.add_argument("--max-minutes", type=positive_int, default=55, help="give up after this long")
    parser.add_argument("--expect", action="append", default=[], metavar="HANDLE",
                        help="always watch this terminal handle, even when its worker rows are "
                             "settled (repeatable); its dispatch id comes from any row for it")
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
        if not valid_worker_payload(payload):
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
