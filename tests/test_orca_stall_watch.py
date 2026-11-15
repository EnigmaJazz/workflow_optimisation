"""Tests for scripts/orca-stall-watch.py (spec: criteria A1-A10, odd/tasks/q146-stall-monitor-fix.md).

Every test drives the script's injectable runner and clock with recorded screen fixtures only:
no orca binary, no sleeping, no network, no model call.
Run: python3 -m unittest tests.test_orca_stall_watch -v
"""

import contextlib
import importlib.util
import io
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "orca-stall-watch.py"
_spec = importlib.util.spec_from_file_location("orca_stall_watch", SCRIPT)
watch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(watch)

RUN = "run-q146"
OTHER_RUN = "run-other"
TERMINAL = "t-alpha"
SECOND = "t-beta"

# A working TUI: the busy marker, a spinner and a ticking counter/duration.
BUSY_SCREEN = (
    "  \x1b[2m\u280b Compiling the work unit (1.2k tokens, 12.3s)\x1b[0m\n"
    "  running tests\x1b[K\n"
    "  esc interrupt\n"
)
# The agent finished its turn and sits at an idle prompt.
IDLE_FINISHED = (
    "  Done. 3 files changed.\n"
    "  press enter to continue\n"
)
# The same idle prompt, plus a status line that keeps ticking: only volatility changes.
IDLE_AWAITING_REPLY = (
    "  Waiting for your reply\n"
    "  42 tests passed\n"
)


class VirtualClock:
    """A clock whose sleep advances now(), so a polling loop finishes without real waiting."""

    def __init__(self, start=0.0):
        self.t = float(start)
        self.sleeps = []

    def now(self):
        return self.t

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.t += float(seconds)


def worker(dispatch, terminal, **state):
    row = {"runId": RUN, "dispatchId": dispatch, "agentTerminalHandle": terminal,
           "terminalState": "active", "workerState": "working", "dispatchStatus": "dispatched"}
    row.update(state)
    return row


# The six worker-state combinations the first live Q146 run actually reported, shaped exactly
# like `orca orchestration worker-list --json`. Only the last one is a live worker.
REAL_WORKER_ROWS = (
    ("succeeded", "completed", "retained", "settled"),
    ("succeeded", "completed", "released", "settled"),
    ("failed", "failed", "retained", "settled"),
    ("abandoned", "failed", "retained", "settled"),
    ("failed", "failed", "released", "settled"),
    ("ready", "dispatched", "retained", "live"),
)


def real_worker(dispatch, terminal, worker_state, dispatch_status, terminal_state):
    return {"dispatchId": dispatch, "runId": RUN, "workerState": worker_state,
            "dispatchStatus": dispatch_status, "agentTerminalHandle": terminal,
            "terminalState": terminal_state}


def payload(*workers):
    return {"ok": True, "result": {"workers": list(workers)}}


class Runner:
    """Records every argv and replays a worker list plus per-terminal screens."""

    def __init__(self, workers, screens, fail_list=None, fail_read=()):
        self.workers = workers
        self.screens = screens
        self.fail_list = fail_list
        self.fail_read = set(fail_read)
        self.calls = []

    def __call__(self, argv):
        self.calls.append(list(argv))
        if argv[:3] == ["orca", "orchestration", "worker-list"]:
            if self.fail_list is not None:
                return self.fail_list
            return 0, json.dumps(self.workers), ""
        if argv[:2] == ["orca", "terminal"]:
            handle = argv[argv.index("--terminal") + 1]
            if handle in self.fail_read:
                return 1, "", "terminal not found"
            return 0, self.screens.get(handle, ""), ""
        raise AssertionError("unexpected command: %r" % (argv,))

    def list_calls(self):
        return [c for c in self.calls if c[:3] == ["orca", "orchestration", "worker-list"]]

    def read_calls(self):
        return [c for c in self.calls if c[:2] == ["orca", "terminal"]]


def run_main(workers, screens, *args, fail_list=None, fail_read=(), clock=None, runner=None):
    runner = runner or Runner(workers, screens, fail_list=fail_list, fail_read=fail_read)
    clock = clock or VirtualClock()
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = watch.main(["--run", RUN, *args], clock=clock, run_orca=runner)
    return code, out.getvalue(), runner


class ParseWorkerList(unittest.TestCase):
    def test_keeps_only_this_run_and_carries_dispatch_and_terminal(self):
        rows = watch.parse_worker_list(payload(
            worker("d1", TERMINAL),
            worker("d2", SECOND, runId=OTHER_RUN),
        ), RUN)
        self.assertEqual(rows, [{"dispatch_id": "d1", "terminal": TERMINAL, "settled": False}])

    def test_last_row_per_dispatch_id_wins(self):
        rows = watch.parse_worker_list(payload(
            worker("d1", TERMINAL),
            worker("d1", TERMINAL, terminalState="reclaimable"),
        ), RUN)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["settled"])

    def test_malformed_payloads_fail_closed_to_empty(self):
        for bad in (None, [], {}, {"ok": False}, {"ok": True}, {"ok": True, "result": {}},
                    {"ok": True, "result": {"workers": {}}},
                    {"ok": True, "error": "boom", "result": {"workers": [worker("d1", TERMINAL)]}},
                    {"ok": True, "result": {"workers": ["not-a-dict"]}},
                    "not json at all"):
            self.assertEqual(watch.parse_worker_list(bad, RUN), [], bad)

    def test_is_settled_matches_the_six_real_combinations(self):
        for worker_state, dispatch_status, terminal_state, expected in REAL_WORKER_ROWS:
            row = real_worker("d1", TERMINAL, worker_state, dispatch_status, terminal_state)
            self.assertIs(watch.is_settled(row), expected == "settled", row)
            parsed = watch.parse_worker_list(payload(dict(row)), RUN)
            self.assertEqual(len(parsed), 1, row)
            self.assertIs(parsed[0]["settled"], expected == "settled", row)

    def test_each_settled_signal_alone_settles(self):
        self.assertTrue(watch.is_settled({"terminalState": "released"}))
        self.assertTrue(watch.is_settled({"terminalState": "reclaimable"}))
        self.assertTrue(watch.is_settled({"workerState": "succeeded"}))
        self.assertTrue(watch.is_settled({"workerState": "failed"}))
        self.assertTrue(watch.is_settled({"workerState": "abandoned"}))
        self.assertTrue(watch.is_settled({"dispatchStatus": "completed"}))
        self.assertTrue(watch.is_settled({"dispatchStatus": "failed"}))

    def test_every_unrecognised_value_stays_live(self):
        for row in ({"terminalState": "retained"}, {"terminalState": "active"},
                    {"workerState": "ready"}, {"workerState": "working"},
                    {"workerState": "worker_done"}, {"workerState": "spinning-up"},
                    {"dispatchStatus": "dispatched"}, {"dispatchStatus": "queued"},
                    {"workerState": "unknown", "dispatchStatus": "unknown",
                     "terminalState": "unknown"},
                    {"terminalState": None, "workerState": None, "dispatchStatus": None},
                    {"terminalState": ["retained"], "workerState": {"succeeded": True}},
                    {"terminalState": "Retained", "workerState": "Succeeded"}):
            self.assertFalse(watch.is_settled(row), row)
            row_with_id = dict(row, dispatchId="d1", runId=RUN, agentTerminalHandle=TERMINAL)
            self.assertFalse(watch.parse_worker_list(payload(row_with_id), RUN)[0]["settled"], row)
        self.assertFalse(watch.is_settled("not-a-row"))


class ActiveTerminals(unittest.TestCase):
    def test_settled_worker_is_excluded(self):
        rows = watch.parse_worker_list(payload(
            worker("d1", TERMINAL),
            worker("d2", SECOND, workerState="succeeded", dispatchStatus="completed",
                   terminalState="retained"),
        ), RUN)
        self.assertEqual(watch.active_terminals(rows, ()), [{"terminal": TERMINAL, "dispatch": "d1"}])

    def test_expect_handle_absent_from_worker_list_uses_dash_and_sorts(self):
        rows = watch.parse_worker_list(payload(worker("d1", SECOND)), RUN)
        active = watch.active_terminals(rows, ("t-zzz", SECOND))
        self.assertEqual(active, [{"terminal": SECOND, "dispatch": "d1"},
                                 {"terminal": "t-zzz", "dispatch": "-"}])

    def test_expect_handle_of_a_settled_worker_is_still_watched(self):
        # A7: a retained master always has settled rows, so an --expect handle must not be dropped.
        rows = watch.parse_worker_list(payload(real_worker(
            "d-master", SECOND, "succeeded", "completed", "retained")), RUN)
        self.assertEqual(watch.active_terminals(rows, (SECOND,)),
                         [{"terminal": SECOND, "dispatch": "d-master"}])

    def test_expect_handle_that_is_also_unsettled_appears_exactly_once(self):
        # A9: an --expect handle already seeded from a live row must not be duplicated.
        rows = watch.parse_worker_list(payload(worker("d1", SECOND)), RUN)
        self.assertEqual(watch.active_terminals(rows, (SECOND,)),
                         [{"terminal": SECOND, "dispatch": "d1"}])
        rows = watch.parse_worker_list(payload(
            real_worker("d-master", SECOND, "succeeded", "completed", "retained"),
            worker("d-live", SECOND),
        ), RUN)
        self.assertEqual(watch.active_terminals(rows, (SECOND,)),
                         [{"terminal": SECOND, "dispatch": "d-live"}])

    def test_blank_handles_are_ignored_and_report_order_is_lexicographic(self):
        rows = watch.parse_worker_list(payload(worker("d1", ""), worker("d2", "t-zzz"),
                                               worker("d3", "t-aaa")), RUN)
        self.assertEqual([r["terminal"] for r in watch.active_terminals(rows, ("", "  "))],
                         ["t-aaa", "t-zzz"])


class ClassifyScreen(unittest.TestCase):
    def test_busy_marker_is_found_through_ansi_and_spacing(self):
        self.assertEqual(watch.classify_screen(BUSY_SCREEN), "busy")
        self.assertEqual(watch.classify_screen("\x1b[1mesc\x1b[0m   \x1b[2minterrupt\x1b[0m"), "busy")

    def test_idle_screens_are_not_busy(self):
        self.assertEqual(watch.classify_screen(IDLE_FINISHED), "idle")
        self.assertEqual(watch.classify_screen(IDLE_AWAITING_REPLY), "idle")
        self.assertEqual(watch.classify_screen(""), "idle")

    def test_marker_anywhere_on_the_screen_counts(self):
        old = "\n".join(["esc interrupt"] + ["filler line %d" % n for n in range(6)])
        self.assertEqual(watch.classify_screen(old), "busy")
        # Positive control: a plain idle screen (no marker anywhere) is still idle.
        self.assertEqual(watch.classify_screen("  Compiling\n  Linking\n"), "idle")


class NormaliseTail(unittest.TestCase):
    def test_ticking_duration_counter_and_spinner_do_not_change_the_hash(self):
        first = "\x1b[2m\u280b 12.3s 1.2k tokens 45%\x1b[0m\n  Compiling\n"
        second = "\x1b[2m\u2819 47.9s 2.4k tokens 46%\x1b[0m\n  Compiling\n"
        self.assertEqual(watch.tail_hash(first), watch.tail_hash(second))

    def test_real_progress_and_ordinary_digits_do_change_the_hash(self):
        self.assertNotEqual(watch.tail_hash("  Compiling\n"), watch.tail_hash("  Linking\n"))
        self.assertEqual(watch.normalise_tail("  step 42 of 100\n"), ["step 42 of 100"])

    def test_keeps_only_the_last_five_non_empty_normalised_lines(self):
        text = "".join("line %d\n\n" % n for n in range(8))
        self.assertEqual(watch.normalise_tail(text), ["line 3", "line 4", "line 5", "line 6", "line 7"])
        self.assertEqual(watch.last_line("  a  \n\n   final   line  \n\n"), "final line")


class IdleTrackerCase(unittest.TestCase):
    def test_unchanged_idle_tail_crosses_after_the_threshold(self):
        clock = VirtualClock()
        tracker = watch.IdleTracker(clock, 300)
        self.assertEqual(tracker.observe(TERMINAL, IDLE_FINISHED)["crossed"], False)
        clock.sleep(299)
        self.assertEqual(tracker.observe(TERMINAL, IDLE_FINISHED)["idle_secs"], 299)
        self.assertEqual(tracker.observe(TERMINAL, IDLE_FINISHED)["crossed"], False)
        clock.sleep(1)
        observed = tracker.observe(TERMINAL, IDLE_FINISHED)
        self.assertEqual((observed["idle_secs"], observed["crossed"]), (300, True))

    def test_changed_tail_resets_the_timer(self):
        clock = VirtualClock()
        tracker = watch.IdleTracker(clock, 300)
        tracker.observe(TERMINAL, IDLE_FINISHED)
        clock.sleep(240)
        self.assertEqual(tracker.observe(TERMINAL, "  waiting, then progress\n")["idle_secs"], 0)
        clock.sleep(240)
        self.assertEqual(tracker.observe(TERMINAL, "  waiting, then progress\n")["crossed"], False)

    def test_busy_resets_the_timer_and_never_crosses(self):
        clock = VirtualClock()
        tracker = watch.IdleTracker(clock, 300)
        tracker.observe(TERMINAL, IDLE_FINISHED)
        for _ in range(4):
            clock.sleep(600)
            observed = tracker.observe(TERMINAL, BUSY_SCREEN)
            self.assertEqual((observed["idle_secs"], observed["crossed"]), (0.0, False))
        clock.sleep(600)
        self.assertFalse(tracker.observe(TERMINAL, BUSY_SCREEN)["crossed"])


class ChangingRunner(Runner):
    """A terminal whose tail changes on every poll, so no idle window ever completes."""

    def __init__(self, workers, lines):
        super().__init__(workers, {})
        self.lines = iter(lines)

    def __call__(self, argv):
        if argv[:2] == ["orca", "terminal"]:
            self.calls.append(list(argv))
            return 0, next(self.lines), ""
        return super().__call__(argv)


class Main(unittest.TestCase):
    def test_busy_terminal_is_never_flagged_however_far_the_clock_advances(self):
        code, out, runner = run_main(payload(worker("d1", TERMINAL)), {TERMINAL: BUSY_SCREEN},
                                     "--idle-minutes", "1", "--poll-seconds", "300",
                                     "--max-minutes", "60")
        self.assertEqual(code, 2)
        self.assertNotIn("STALL", out)
        self.assertGreaterEqual(len(runner.list_calls()), 12)
        self.assertGreaterEqual(len(runner.read_calls()), 12)

    def test_unchanged_idle_tail_is_silent_early_and_flagged_after_the_threshold(self):
        early, out, _ = run_main(payload(worker("d1", TERMINAL)), {TERMINAL: IDLE_FINISHED},
                                 "--idle-minutes", "5", "--poll-seconds", "60", "--max-minutes", "4")
        self.assertEqual(early, 2)
        self.assertNotIn("STALL", out)

        late, out, runner = run_main(payload(worker("d1", TERMINAL)), {TERMINAL: IDLE_FINISHED},
                                     "--idle-minutes", "5", "--poll-seconds", "60",
                                     "--max-minutes", "55")
        self.assertEqual(late, 0)
        self.assertEqual(out.count("STALL"), 1)
        self.assertEqual(runner.read_calls()[-1], ["orca", "terminal", "read", "--terminal", TERMINAL])

    def test_exit_two_when_every_tail_keeps_changing(self):
        runner = ChangingRunner(payload(worker("d1", TERMINAL)),
                                ["  step %d\n" % n for n in range(200)])
        code, out, _ = run_main(None, None, "--idle-minutes", "2", "--poll-seconds", "60",
                                "--max-minutes", "10", runner=runner)
        self.assertEqual(code, 2)
        self.assertNotIn("STALL", out)

    def test_stall_line_is_one_line_with_idle_minutes_and_last_screen_line(self):
        code, out, _ = run_main(payload(worker("d1", TERMINAL)), {TERMINAL: IDLE_FINISHED},
                                "--idle-minutes", "5", "--poll-seconds", "60")
        self.assertEqual(code, 0)
        self.assertEqual(out, "STALL t-alpha dispatch=d1 idle=5m last=press enter to continue\n")

    def test_expect_handle_is_watched_with_dispatch_dash(self):
        code, out, runner = run_main(payload(), {SECOND: IDLE_FINISHED},
                                     "--idle-minutes", "5", "--poll-seconds", "60",
                                     "--max-minutes", "55", "--expect", SECOND)
        self.assertEqual(code, 0)
        self.assertEqual(out, "STALL t-beta dispatch=- idle=5m last=press enter to continue\n")
        self.assertEqual(runner.read_calls()[0], ["orca", "terminal", "read", "--terminal", SECOND])

    def test_expect_handle_with_only_a_settled_row_is_still_watched_and_reported(self):
        # A7 at main() level: the defect-2 live case — a retained master whose row is settled.
        code, out, runner = run_main(payload(real_worker(
            "d-master", SECOND, "succeeded", "completed", "retained")), {SECOND: IDLE_FINISHED},
            "--idle-minutes", "5", "--poll-seconds", "60", "--max-minutes", "55",
            "--expect", SECOND)
        self.assertEqual(code, 0, out)
        self.assertEqual(out, "STALL t-beta dispatch=d-master idle=5m last=press enter to continue\n")
        self.assertEqual(runner.read_calls()[0], ["orca", "terminal", "read", "--terminal", SECOND])
        # Nothing else is watched: the settled row is not resurrected as a second target.
        self.assertEqual(len(runner.read_calls()), len(runner.list_calls()))

    def test_expect_handle_that_is_also_a_live_worker_is_read_once_per_poll(self):
        # A9 at main() level: no duplicate terminal read for a handle in both sets.
        code, out, runner = run_main(payload(worker("d-live", SECOND)), {SECOND: "  Still thinking\n"},
                                     "--idle-minutes", "5", "--poll-seconds", "60", "--max-minutes", "4",
                                     "--expect", SECOND)
        self.assertEqual(code, 2, out)
        self.assertEqual(len(runner.read_calls()), len(runner.list_calls()))
        self.assertEqual({c[-1] for c in runner.read_calls()}, {SECOND})

    def test_settled_dispatch_is_never_read(self):
        code, out, runner = run_main(payload(worker("d1", TERMINAL, workerState="succeeded",
                                                    dispatchStatus="completed",
                                                    terminalState="retained")),
                                     {TERMINAL: IDLE_FINISHED},
                                     "--idle-minutes", "5", "--poll-seconds", "60", "--max-minutes", "2")
        self.assertEqual(code, 2)
        self.assertEqual(out, "TIMEOUT: no stall in run=run-q146 after 2m\n")
        self.assertEqual(runner.read_calls(), [])

    def test_live_defect_reads_only_the_live_terminal(self):
        # The Q146 live defect: five settled (finished but retained) rows plus one live worker.
        # The old is_settled ignored every settled row, read all six terminals, and aborted on the
        # first dead handle with UNREADABLE.
        workers = [real_worker("d%d" % n, "t-settled-%d" % n, worker_state, dispatch_status,
                               terminal_state)
                   for n, (worker_state, dispatch_status, terminal_state, _) in
                   enumerate(REAL_WORKER_ROWS[:-1])]
        workers.append(real_worker("d-live", "t-live", *REAL_WORKER_ROWS[-1][:3]))
        screens = {"t-live": IDLE_FINISHED}
        for row in workers[:-1]:
            screens[row["agentTerminalHandle"]] = ""
        code, out, runner = run_main(payload(*workers), screens,
                                     "--idle-minutes", "5", "--poll-seconds", "60")
        self.assertEqual(code, 0, out)
        self.assertEqual(out, "STALL t-live dispatch=d-live idle=5m last=press enter to continue\n")
        settled_handles = {row["agentTerminalHandle"] for row in workers[:-1]}
        self.assertEqual({c[-1] for c in runner.read_calls()}, {"t-live"}, "settled handle read")
        self.assertFalse(settled_handles & {c[-1] for c in runner.read_calls()}, "settled read")
        # One read per poll, always the single live terminal: exactly one watched worker.
        self.assertEqual(len(runner.read_calls()), len(runner.list_calls()))

    def test_unknown_values_are_still_watched(self):
        workers = [real_worker("d%s" % name, "t-%s" % name, *state)
                   for name, state in (("spin", ("spinning-up", "queued", "retained")),
                                       ("clip", ("ready", "running", "active")))]
        screens = {"t-spin": IDLE_FINISHED, "t-clip": "  Still thinking\n"}
        # Below the idle threshold on purpose: only the watched set is under test here.
        code, out, runner = run_main(payload(*workers), screens,
                                     "--idle-minutes", "5", "--poll-seconds", "60",
                                     "--max-minutes", "4")
        self.assertEqual(code, 2, out)
        self.assertNotIn("STALL", out)
        self.assertEqual({c[-1] for c in runner.read_calls()}, {"t-clip", "t-spin"})

    def test_unknown_value_row_reaches_a_stall_report(self):
        row = real_worker("dspin", "t-spin", "spinning-up", "queued", "retained")
        code, out, _ = run_main(payload(row), {"t-spin": IDLE_FINISHED},
                                "--idle-minutes", "5", "--poll-seconds", "60")
        self.assertEqual(code, 0, out)
        self.assertEqual(out, "STALL t-spin dispatch=dspin idle=5m last=press enter to continue\n")

    def test_unreadable_worker_list_prints_one_line_and_exits_zero(self):
        for failure in ((1, "", "orca: error"), (0, "not json", "")):
            code, out, runner = run_main(payload(worker("d1", TERMINAL)), {TERMINAL: IDLE_FINISHED},
                                         fail_list=failure)
            self.assertEqual(code, 0)
            self.assertEqual(out, "UNREADABLE worker-list\n")
            self.assertEqual(len(runner.list_calls()), 1)
            self.assertEqual(runner.read_calls(), [])

    def test_valid_but_malformed_worker_list_is_not_unreadable(self):
        code, out, runner = run_main({"ok": True, "result": {}}, {TERMINAL: IDLE_FINISHED},
                                     "--idle-minutes", "1", "--poll-seconds", "60", "--max-minutes", "2")
        self.assertEqual(code, 2)
        self.assertEqual(out, "TIMEOUT: no stall in run=run-q146 after 2m\n")
        self.assertEqual(runner.read_calls(), [])

    def test_broken_envelope_is_unreadable_and_reads_no_terminal(self):
        # R3-003: a payload that is not a dict, ok is not True, or carries error/errors is loud.
        broken = {
            "ok false": {"ok": False, "result": {"workers": [worker("d1", TERMINAL)]}},
            "ok missing": {"result": {"workers": [worker("d1", TERMINAL)]}},
            "ok string": {"ok": "true", "result": {"workers": [worker("d1", TERMINAL)]}},
            "error key": {"ok": True, "error": "boom",
                          "result": {"workers": [worker("d1", TERMINAL)]}},
            "error ok false": {"ok": False, "error": "boom"},
            "errors key": {"ok": True, "errors": ["boom"],
                           "result": {"workers": [worker("d1", TERMINAL)]}},
            "not a dict": [[worker("d1", TERMINAL)]],
        }
        for name, body in broken.items():
            code, out, runner = run_main(body, {TERMINAL: IDLE_FINISHED},
                                         "--idle-minutes", "5", "--poll-seconds", "60")
            self.assertEqual((code, out), (0, "UNREADABLE worker-list\n"), name)
            self.assertEqual(runner.read_calls(), [], name)

    def test_unreadable_terminal_prints_one_line_and_exits_zero(self):
        code, out, runner = run_main(payload(worker("d1", TERMINAL)), {TERMINAL: IDLE_FINISHED},
                                     fail_read=(TERMINAL,))
        self.assertEqual(code, 0)
        self.assertEqual(out, "UNREADABLE t-alpha\n")
        self.assertEqual(runner.read_calls(), [["orca", "terminal", "read", "--terminal", TERMINAL]])

    def test_help_exits_zero(self):
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                watch.main(["--help"], clock=VirtualClock(), run_orca=Runner({}, {}))
        self.assertEqual(caught.exception.code, 0)

    def test_time_flags_must_be_positive(self):
        for flag in ("--idle-minutes", "--poll-seconds", "--max-minutes"):
            for bad in ("0", "-5", "abc"):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as caught:
                        watch.main(["--run", RUN, flag, bad], clock=VirtualClock(),
                                   run_orca=Runner({}, {}))
                self.assertEqual(caught.exception.code, 2, (flag, bad))

    def test_run_flag_is_required(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                watch.main([], clock=VirtualClock(), run_orca=Runner({}, {}))
        self.assertEqual(caught.exception.code, 2)


class DefaultRunOrca(unittest.TestCase):
    """R3-002: a decode failure degrades to the one-line UNREADABLE result, never a traceback."""

    def test_child_output_is_read_with_errors_replace(self):
        completed = subprocess.CompletedProcess(["orca"], 0, "ok", "")
        with mock.patch.object(watch.subprocess, "run", return_value=completed) as run:
            self.assertEqual(watch.default_run_orca(["orca", "--version"]), (0, "ok", ""))
        self.assertEqual(run.call_args.kwargs.get("errors"), "replace")

    def test_decode_failure_degrades_to_unreadable_instead_of_raising(self):
        with mock.patch.object(watch.subprocess, "run",
                               side_effect=UnicodeDecodeError("utf-8", b"\xff", 0, 1, "bad")):
            code, out, err = watch.default_run_orca(["orca", "--version"])
        self.assertNotEqual(code, 0)
        self.assertEqual(out, "")
        self.assertTrue(err)

    def test_oserror_still_degrades(self):
        with mock.patch.object(watch.subprocess, "run", side_effect=OSError("no orca")):
            code, out, err = watch.default_run_orca(["orca", "--version"])
        self.assertEqual((code, out), (127, ""))
        self.assertIn("no orca", err)

    def test_decode_failure_on_the_worker_list_is_one_line_and_exit_zero(self):
        with mock.patch.object(watch.subprocess, "run",
                               side_effect=UnicodeDecodeError("utf-8", b"\xff", 0, 1, "bad")):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = watch.main(["--run", RUN], clock=VirtualClock())
        self.assertEqual(code, 0)
        self.assertEqual(out.getvalue(), "UNREADABLE worker-list\n")


class ReadOnly(unittest.TestCase):
    def test_only_worker_list_and_terminal_read_are_invoked(self):
        _, _, runner = run_main(payload(worker("d1", TERMINAL)), {TERMINAL: IDLE_FINISHED},
                                "--idle-minutes", "5", "--poll-seconds", "60")
        self.assertTrue(runner.calls)
        for argv in runner.calls:
            self.assertIn(argv, (["orca", "orchestration", "worker-list", "--run", RUN, "--json"],
                                 ["orca", "terminal", "read", "--terminal", TERMINAL]), argv)


class Cli(unittest.TestCase):
    """A7 through the real entry point: the CLI itself, not only main()."""

    def test_help_exits_zero(self):
        proc = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("--idle-minutes", proc.stdout)

    def test_rejects_a_zero_idle_window_and_requires_a_run(self):
        zero = subprocess.run([sys.executable, str(SCRIPT), "--run", RUN, "--idle-minutes", "0"],
                              capture_output=True, text=True)
        self.assertEqual(zero.returncode, 2, zero.stderr)
        missing = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(missing.returncode, 2, missing.stderr)


NOW_MS = 1_700_000_000_000
WORKTREE = "/tmp/orca-wt-fixture"
FALLBACK_ARGS = ("--idle-minutes", "5", "--poll-seconds", "60", "--max-minutes", "55")


def now_ms_at(value):
    return lambda: value


class WallClockNow:
    """A wall-clock sample (epoch ms) that advances with the injected monotonic clock."""

    def __init__(self, clock, base=NOW_MS):
        self.clock, self.base = clock, base

    def __call__(self):
        return self.base + int(self.clock.now() * 1000)


def worktree_worker(dispatch, terminal, path, **state):
    row = worker(dispatch, terminal, **state)
    row["worktree"] = path
    return row


def run_main_note(workers, screens, *args, now_ms=None, runner=None, clock=None):
    """run_main, plus stderr capture and injected monotonic and wall clocks."""
    runner = runner or Runner(workers, screens)
    clock = clock or VirtualClock()
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = watch.main(["--run", RUN, *args], clock=clock, run_orca=runner,
                          now_ms=now_ms or now_ms_at(NOW_MS))
    return code, out.getvalue(), err.getvalue()


class SessionDbCase(unittest.TestCase):
    """Temp sqlite3 fixture DBs only: the real opencode database is never opened."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def build_db(self, name="session.db", updated=NOW_MS - 60000, directory=WORKTREE,
                 rows=None, table=True):
        path = os.path.join(self.tmp.name, name)
        con = sqlite3.connect(path)
        try:
            if table:
                con.execute("CREATE TABLE session (id TEXT PRIMARY KEY, parent_id TEXT,"
                            " directory TEXT, time_updated INTEGER)")
                if rows is None:
                    rows = [("master", None, "/elsewhere/master", 1),
                            ("child", "master", directory, updated)]
                con.executemany("INSERT INTO session VALUES (?, ?, ?, ?)", rows)
            con.commit()
        finally:
            con.close()
        return path

    def broken_db(self):
        path = os.path.join(self.tmp.name, "broken.db")
        with open(path, "wb") as handle:
            handle.write(b"definitely not a sqlite database")
        return path


class SessionActivity(SessionDbCase):
    """The session DB is authoritative whenever a terminal's worktree path is resolved."""

    def test_recent_child_session_keeps_the_master_active(self):
        # Positive control: old screen logic would cross the 1m window; the DB says active.
        db = self.build_db(updated=NOW_MS - 1000)
        code, out, err = run_main_note(
            payload(worktree_worker("d1", TERMINAL, WORKTREE)), {TERMINAL: IDLE_FINISHED},
            "--idle-minutes", "1", "--poll-seconds", "60", "--max-minutes", "10",
            "--session-db", db)
        self.assertEqual((code, out, err), (2, "TIMEOUT: no stall in run=run-q146 after 10m\n", ""))

    def test_old_timestamp_stalls_on_the_first_poll(self):
        db = self.build_db(updated=NOW_MS - 600000)
        code, out, err = run_main_note(
            payload(worktree_worker("d1", TERMINAL, WORKTREE)), {TERMINAL: IDLE_FINISHED},
            *FALLBACK_ARGS, "--session-db", db)
        self.assertEqual(code, 0)
        self.assertEqual(out, "STALL t-alpha dispatch=d1 idle=10m last=press enter to continue\n")
        self.assertEqual(err, "")

    def test_old_timestamp_overrides_a_busy_screen(self):
        db = self.build_db(updated=NOW_MS - 600000)
        code, out, err = run_main_note(
            payload(worktree_worker("d1", TERMINAL, WORKTREE)), {TERMINAL: BUSY_SCREEN},
            *FALLBACK_ARGS, "--session-db", db)
        self.assertEqual((code, out, err),
                         (0, "STALL t-alpha dispatch=d1 idle=10m last=esc interrupt\n", ""))

    def test_future_stamp_is_activity_not_a_malformed_value(self):
        # A stamp newer than the sample is activity (the clamp keeps idle at 0), never malformed.
        db = self.build_db(updated=NOW_MS + 1000)
        code, out, err = run_main_note(
            payload(worktree_worker("d1", TERMINAL, WORKTREE)), {TERMINAL: IDLE_FINISHED},
            "--idle-minutes", "1", "--poll-seconds", "60", "--max-minutes", "10",
            "--session-db", db)
        self.assertEqual((code, out, err), (2, "TIMEOUT: no stall in run=run-q146 after 10m\n", ""))


class FutureStampTolerance(SessionDbCase):
    """F3: a stamp far ahead of the sampled clock is unusable, not an eternal fresh signal."""

    def test_far_future_stamp_falls_back_and_stalls_on_the_screen_window(self):
        # 60s ahead: trusting it would pin idle at 0 forever; the screen window must report instead.
        db = self.build_db(updated=NOW_MS + 60000)
        code, out, err = run_main_note(
            payload(worktree_worker("d1", TERMINAL, WORKTREE)), {TERMINAL: IDLE_FINISHED},
            *FALLBACK_ARGS, "--session-db", db)
        self.assertEqual(code, 0)
        self.assertEqual(out, "STALL t-alpha dispatch=d1 idle=5m last=press enter to continue\n")
        self.assertEqual(err, "note: screen-only fallback: t-alpha=future timestamp\n")

    def test_stamp_one_second_ahead_is_fresh_without_a_fallback_note(self):
        db = self.build_db(updated=NOW_MS + 1000)
        code, out, err = run_main_note(
            payload(worktree_worker("d1", TERMINAL, WORKTREE)), {TERMINAL: IDLE_FINISHED},
            "--idle-minutes", "1", "--poll-seconds", "60", "--max-minutes", "10",
            "--session-db", db)
        self.assertEqual((code, out, err), (2, "TIMEOUT: no stall in run=run-q146 after 10m\n", ""))

    def test_within_tolerance_stamp_ages_out_as_the_clock_advances(self):
        # 4s ahead is still usable: later polls see a larger now, so the row ages normally.
        db = self.build_db(updated=NOW_MS + 4000)
        clock = VirtualClock()
        code, out, err = run_main_note(
            payload(worktree_worker("d1", TERMINAL, WORKTREE)), {TERMINAL: IDLE_FINISHED},
            *FALLBACK_ARGS, "--session-db", db, clock=clock, now_ms=WallClockNow(clock))
        self.assertEqual(code, 0)
        self.assertEqual(out, "STALL t-alpha dispatch=d1 idle=5m last=press enter to continue\n")
        self.assertEqual(err, "")


class PollOrderRunner(Runner):
    """Counts the terminal reads seen since the latest worker-list call (the current poll)."""

    def __init__(self, workers, screens, fail_list=None, fail_read=()):
        super().__init__(workers, screens, fail_list=fail_list, fail_read=fail_read)
        self.reads_in_poll = 0

    def __call__(self, argv):
        if argv[:3] == ["orca", "orchestration", "worker-list"]:
            self.reads_in_poll = 0
        elif argv[:2] == ["orca", "terminal"]:
            self.reads_in_poll += 1
        return super().__call__(argv)


class PostReadClock:
    """Records, for every wall-clock sample, whether this poll already read its terminal."""

    def __init__(self, runner, value=NOW_MS):
        self.runner = runner
        self.value = value
        self.after_read = []

    def __call__(self):
        self.after_read.append(self.runner.reads_in_poll > 0)
        return self.value


class ReadTimeSampling(SessionDbCase):
    """F2: sample the wall clock after each terminal read, not once before the poll loop."""

    def test_the_wall_clock_is_sampled_after_the_terminal_read(self):
        # Direct ordering control: a pre-read sampler records False for every poll and fails here,
        # whatever value it returns. The behavioural half: a 1s-newer stamp is activity, not a stall.
        db = self.build_db(updated=NOW_MS + 1000)
        runner = PollOrderRunner(payload(worktree_worker("d1", TERMINAL, WORKTREE)),
                                 {TERMINAL: IDLE_FINISHED})
        wall = PostReadClock(runner)
        code, out, err = run_main_note(
            payload(worktree_worker("d1", TERMINAL, WORKTREE)), {TERMINAL: IDLE_FINISHED},
            *FALLBACK_ARGS, "--session-db", db, runner=runner, now_ms=wall)
        self.assertTrue(runner.read_calls())
        self.assertTrue(wall.after_read)
        self.assertTrue(all(wall.after_read), wall.after_read)
        self.assertEqual((code, out), (2, "TIMEOUT: no stall in run=run-q146 after 55m\n"))
        self.assertNotIn("STALL", out)
        self.assertNotIn("future timestamp", err)


class SessionDbConnect(SessionDbCase):
    """F1: the read-only URI keeps mode=ro, drops immutable, and bounds the lock timeout."""

    def test_connect_is_read_only_without_immutable_and_bounded(self):
        db = self.build_db(updated=NOW_MS - 1000)
        calls = []
        real_connect = sqlite3.connect

        def spy(*args, **kwargs):
            calls.append((args, kwargs))
            return real_connect(*args, **kwargs)

        with mock.patch.object(watch.sqlite3, "connect", side_effect=spy):
            stamp, reason = watch.session_activity_ms(db, WORKTREE)
        self.assertEqual((stamp, reason), (NOW_MS - 1000, None))
        self.assertEqual(len(calls), 1)
        args, kwargs = calls[0]
        uri = args[0] if args else kwargs["database"]
        self.assertTrue(uri.startswith("file:"), uri)
        self.assertIn("mode=ro", uri)
        self.assertNotIn("immutable", uri)
        self.assertIs(kwargs.get("uri"), True)
        self.assertIn("timeout", kwargs)
        self.assertGreater(kwargs["timeout"], 0)
        self.assertLessEqual(kwargs["timeout"], 1)


class DirectoryMatch(SessionDbCase):
    """PATH: both sides are realpath-normalised, so spellings match but siblings never do."""

    def activity(self, requested, rows, name="dirs.db"):
        return watch.session_activity_ms(self.build_db(name=name, rows=rows), requested)

    def test_trailing_slash_on_either_side_matches(self):
        for name, (stored, requested) in enumerate(
                ((WORKTREE + "/", WORKTREE), (WORKTREE, WORKTREE + "/"))):
            with self.subTest((stored, requested)):
                stamp, reason = self.activity(
                    requested, [("c", None, stored, NOW_MS - 1000)], "slash-%d.db" % name)
                self.assertEqual((stamp, reason), (NOW_MS - 1000, None))

    def test_symlinked_spelling_matches_the_real_directory(self):
        real = os.path.join(self.tmp.name, "real-wt")
        os.makedirs(real)
        link = os.path.join(self.tmp.name, "link-wt")
        os.symlink(real, link)
        for name, (stored, requested) in enumerate(((real, link), (link, real))):
            with self.subTest((stored, requested)):
                stamp, reason = self.activity(
                    requested, [("c", None, stored, NOW_MS - 1000)], "link-%d.db" % name)
                self.assertEqual((stamp, reason), (NOW_MS - 1000, None))

    def test_sibling_directory_is_no_session_row(self):
        parent = os.path.join(self.tmp.name, "wt")
        sibling = os.path.join(self.tmp.name, "wt2")
        self.assertEqual(self.activity(parent, [("c", None, sibling, NOW_MS - 1000)]),
                         (None, "no session row"))

    def test_sibling_directory_falls_back_to_the_screen_window(self):
        parent = os.path.join(self.tmp.name, "wt")
        sibling = os.path.join(self.tmp.name, "wt2")
        db = self.build_db(rows=[("c", None, sibling, NOW_MS - 600000)])
        code, out, err = run_main_note(
            payload(worktree_worker("d1", TERMINAL, parent)), {TERMINAL: IDLE_FINISHED},
            *FALLBACK_ARGS, "--session-db", db)
        self.assertEqual(code, 0, out)
        self.assertEqual(out, "STALL t-alpha dispatch=d1 idle=5m last=press enter to continue\n")
        self.assertEqual(err, "note: screen-only fallback: t-alpha=no session row\n")


class ScreenOnlyFallback(SessionDbCase):
    """Every DB problem degrades to the screen window plus exactly one stderr note."""

    def assert_fallback(self, db, token):
        code, out, err = run_main_note(
            payload(worktree_worker("d1", TERMINAL, WORKTREE)), {TERMINAL: IDLE_FINISHED},
            *FALLBACK_ARGS, "--session-db", db)
        self.assertEqual(code, 0)
        self.assertEqual(out, "STALL t-alpha dispatch=d1 idle=5m last=press enter to continue\n")
        self.assertEqual(err, "note: screen-only fallback: t-alpha=%s\n" % token)

    def test_missing_db(self):
        self.assert_fallback(os.path.join(self.tmp.name, "absent.db"), "db missing")

    def test_unreadable_db(self):
        self.assert_fallback(self.broken_db(), "db unreadable")

    def test_missing_session_table(self):
        self.assert_fallback(self.build_db(table=False), "no session table")

    def test_no_session_row(self):
        for name, rows in (("empty", []), ("other-dir", [("x", None, "/other", NOW_MS - 1000)])):
            with self.subTest(name):
                self.assert_fallback(self.build_db(name + ".db", rows=rows), "no session row")

    def test_malformed_timestamps(self):
        for name, value in (("zero", 0), ("text", "not-a-timestamp")):
            with self.subTest(name):
                self.assert_fallback(self.build_db(name + ".db", updated=value),
                                     "malformed timestamp")


class DbAwareScreenOnly(SessionDbCase):
    def test_pathless_handle_is_noted_when_another_handle_uses_the_db(self):
        db = os.path.join(self.tmp.name, "absent.db")
        workers = payload(worktree_worker("d1", SECOND, WORKTREE), worker("d2", TERMINAL))
        code, out, err = run_main_note(workers, {TERMINAL: IDLE_FINISHED, SECOND: IDLE_FINISHED},
                                       *FALLBACK_ARGS, "--session-db", db)
        self.assertEqual(code, 0)
        self.assertEqual(out, "STALL t-alpha dispatch=d2 idle=5m last=press enter to continue\n")
        self.assertEqual(err, "note: screen-only fallback: t-alpha=no worktree path,"
                              " t-beta=db missing\n")


class WorktreeOption(SessionDbCase):
    def test_repeatable_and_authoritative(self):
        db = self.build_db(rows=[("c", None, "/wt/cli", NOW_MS - 600000)])
        code, out, err = run_main_note(
            payload(worker("d1", TERMINAL)), {TERMINAL: IDLE_FINISHED},
            "--worktree", TERMINAL + "=/wt/cli", "--worktree", SECOND + "=/wt/unused",
            *FALLBACK_ARGS, "--session-db", db)
        self.assertEqual((code, out, err),
                         (0, "STALL t-alpha dispatch=d1 idle=10m last=press enter to continue\n", ""))

    def test_duplicate_handle_last_wins(self):
        missing = os.path.join(self.tmp.name, "absent.db")
        db = self.build_db(rows=[("c", None, WORKTREE, NOW_MS - 1000)])
        code, out, err = run_main_note(
            payload(worker("d1", TERMINAL)), {TERMINAL: IDLE_FINISHED},
            "--worktree", TERMINAL + "=" + missing, "--worktree", TERMINAL + "=" + WORKTREE,
            "--idle-minutes", "1", "--poll-seconds", "60", "--max-minutes", "10",
            "--session-db", db)
        self.assertEqual((code, out, err), (2, "TIMEOUT: no stall in run=run-q146 after 10m\n", ""))

    def test_malformed_pairs_exit_two(self):
        for bad in ("abc", "=p", "h=", ""):
            with self.subTest(bad):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as caught:
                        watch.main(["--run", RUN, "--worktree", bad], clock=VirtualClock(),
                                   run_orca=Runner({}, {}), now_ms=now_ms_at(NOW_MS))
                self.assertEqual(caught.exception.code, 2, bad)


class WorktreePrecedence(SessionDbCase):
    """CLI --worktree beats row worktree beats row resource.worktree."""

    def setUp(self):
        super().setUp()
        self.db = self.build_db(rows=[("cli", None, "/wt/cli", NOW_MS - 1000),
                                      ("row", None, "/wt/row", NOW_MS - 600000),
                                      ("res", None, "/wt/res", NOW_MS - 600000)])
        self.row = worker("d1", TERMINAL, resource={"worktree": "/wt/res"})
        self.row["worktree"] = "/wt/row"

    def run_case(self, row, *extra):
        return run_main_note(payload(row), {TERMINAL: IDLE_FINISHED},
                             "--idle-minutes", "1", "--poll-seconds", "60", "--max-minutes", "10",
                             "--session-db", self.db, *extra)

    def test_cli_worktree_beats_row_and_resource(self):
        code, out, err = self.run_case(self.row, "--worktree", TERMINAL + "=/wt/cli")
        self.assertEqual((code, out, err), (2, "TIMEOUT: no stall in run=run-q146 after 10m\n", ""))

    def test_row_worktree_beats_resource(self):
        code, out, err = self.run_case(self.row)
        self.assertEqual((code, out, err),
                         (0, "STALL t-alpha dispatch=d1 idle=10m last=press enter to continue\n", ""))

    def test_resource_worktree_is_used_when_nothing_else_is_set(self):
        code, out, err = self.run_case(worker("d1", TERMINAL, resource={"worktree": "/wt/res"}))
        self.assertEqual((code, out, err),
                         (0, "STALL t-alpha dispatch=d1 idle=10m last=press enter to continue\n", ""))


class RowWorktreeKey(unittest.TestCase):
    def test_top_level_wins_then_resource_then_absent(self):
        def row_key(extra):
            return watch.parse_worker_list(payload(dict(worker("d1", TERMINAL), **extra)), RUN)[0]
        self.assertEqual(row_key({"worktree": "/top", "resource": {"worktree": "/res"}})["worktree"],
                         "/top")
        self.assertEqual(row_key({"resource": {"worktree": "/res"}})["worktree"], "/res")
        self.assertEqual(row_key({"worktree": "", "resource": {"worktree": "/res"}})["worktree"],
                         "/res")
        self.assertNotIn("worktree", row_key({}))


class LegacyScreenOnly(SessionDbCase):
    """C1: with no resolved worktree path the run is screen-only, and it says so on stderr."""

    def test_no_resolved_path_opens_no_database(self):
        # An old row would stall instantly if opened; a 4m timeout proves the DB is untouched.
        db = self.build_db(updated=NOW_MS - 600000)
        code, out, err = run_main_note(payload(worker("d1", TERMINAL)), {TERMINAL: IDLE_FINISHED},
                                       "--idle-minutes", "5", "--poll-seconds", "60",
                                       "--max-minutes", "4", "--session-db", db)
        self.assertEqual(code, 2)
        self.assertEqual(out, "TIMEOUT: no stall in run=run-q146 after 4m\n")
        self.assertEqual(err, "note: screen-only fallback: t-alpha=no worktree path\n")

    def test_every_pathless_watched_handle_is_named_in_sorted_order(self):
        workers = payload(worker("d1", SECOND), worker("d2", TERMINAL))
        code, out, err = run_main_note(workers, {TERMINAL: IDLE_FINISHED,
                                                 SECOND: "  Still thinking\n"},
                                       "--idle-minutes", "5", "--poll-seconds", "60",
                                       "--max-minutes", "4")
        self.assertEqual(code, 2)
        self.assertEqual(out, "TIMEOUT: no stall in run=run-q146 after 4m\n")
        self.assertEqual(err, "note: screen-only fallback: t-alpha=no worktree path,"
                              " t-beta=no worktree path\n")

    def test_stall_exit_keeps_stdout_and_puts_the_note_on_stderr(self):
        code, out, err = run_main_note(payload(worker("d1", TERMINAL)), {TERMINAL: IDLE_FINISHED},
                                       *FALLBACK_ARGS)
        self.assertEqual(code, 0)
        self.assertEqual(out, "STALL t-alpha dispatch=d1 idle=5m last=press enter to continue\n")
        self.assertEqual(err, "note: screen-only fallback: t-alpha=no worktree path\n")

    def test_unreadable_terminal_exit_still_carries_the_note(self):
        workers = payload(worker("d1", TERMINAL))
        code, out, err = run_main_note(None, None, "--idle-minutes", "5", "--poll-seconds", "60",
                                       runner=Runner(workers, {}, fail_read=(TERMINAL,)))
        self.assertEqual(code, 0)
        self.assertEqual(out, "UNREADABLE t-alpha\n")
        self.assertEqual(err, "note: screen-only fallback: t-alpha=no worktree path\n")


if __name__ == "__main__":
    unittest.main()
