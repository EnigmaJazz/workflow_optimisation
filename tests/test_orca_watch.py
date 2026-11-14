"""Tests for scripts/orca-watch.py (unit orca-watch-noise: heartbeat and self-authored noise).

Every test injects the module-level fetch() and the time module with mock.patch.object, so no orca
binary runs, no real second elapses and nothing is printed outside a captured buffer.
Run: python3 -m unittest tests.test_orca_watch -v
"""

import contextlib
import importlib.util
import io
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "orca-watch.py"
_spec = importlib.util.spec_from_file_location("orca_watch", SCRIPT)
watch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(watch)

TIMEOUT = "TIMEOUT: no new messages\n"


class FakeTime:
    """The `time` module's duck type: sleep() advances time() so the poll loop finishes at once."""

    def __init__(self, start=0.0):
        self.t = float(start)
        self.sleeps = []

    def time(self):
        return self.t

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.t += float(seconds)


class StubFetch:
    """fetch(limit) stand-in: call 1 is the startup snapshot, later calls are poll results."""

    def __init__(self, seed=(), polls=()):
        self.calls = []
        self._seed = list(seed)
        self._polls = [list(poll) for poll in polls]
        self._poll = 0

    def __call__(self, limit):
        self.calls.append(limit)
        if len(self.calls) == 1:
            return list(self._seed)
        if self._poll < len(self._polls):
            self._poll += 1
            return list(self._polls[self._poll - 1])
        return []


def message(mid="m-1", subject="Question about the patch", **fields):
    body = {"id": mid, "subject": subject, "from_handle": "run:abc", "body": "please review"}
    body.update(fields)
    return body


def run_main(argv, stub, fake_time=None):
    out = io.StringIO()
    with mock.patch.object(watch, "time", fake_time or FakeTime()), \
            mock.patch.object(watch, "fetch", stub):
        with contextlib.redirect_stdout(out):
            code = watch.main(argv)
    return code, out.getvalue()


# --timeout-seconds below --interval-seconds: the first sleep ends the loop deterministically.
ONE_POLL = ["--timeout-seconds", "10", "--interval-seconds", "20"]


class SubstantiveRule(unittest.TestCase):
    def test_self_authored_run_reply_is_noise(self):
        for subject in ("Re:Question", "Question about the patch", "Report"):
            self.assertFalse(
                watch.substantive(message(subject=subject, run_id="abc", from_handle="run:abc")),
                subject,
            )

    def test_heartbeat_type_with_phase_subject_is_noise(self):
        for kind in ("heartbeat", " Heartbeat ", "HEARTBEAT"):
            for subject in ("Phase 2 of 4 complete", "phase 3 dispatched"):
                self.assertFalse(watch.substantive(message(subject=subject, type=kind)),
                                 (kind, subject))

    def test_heartbeat_type_with_newsy_subject_is_noise(self):
        for kind in ("heartbeat", " HearTBeat\t", "HEARTBEAT"):
            for subject in ("Question about the patch", "Build failed: 3 tests", "worker_done"):
                self.assertFalse(watch.substantive(message(subject=subject, type=kind)),
                                 (kind, subject))

    def test_question_worker_done_escalation_and_worker_reply_are_substantive(self):
        for kind in ("question", "worker_done", "escalation", "message", None):
            self.assertTrue(watch.substantive(message(subject="Question about the patch",
                                                      type=kind)), kind)
        self.assertTrue(watch.substantive(message(subject="Question about the patch")))

    def test_reply_from_a_different_worker_is_substantive(self):
        self.assertTrue(watch.substantive(message(run_id="abc", from_handle="run:def")))
        # Exact handle match only: a padded or longer handle is not this run's own handle.
        self.assertTrue(watch.substantive(message(run_id="abc", from_handle="run:abc ")))
        self.assertTrue(watch.substantive(message(run_id="abc", from_handle="run:abcd")))

    def test_message_without_a_run_id_is_substantive(self):
        self.assertTrue(watch.substantive(message(from_handle="run:abc")))
        self.assertTrue(watch.substantive(message(run_id="", from_handle="run:")))

    def test_legacy_alive_and_heartbeat_subjects_are_still_ignored(self):
        for subject in ("alive", " Heartbeat ", "HEARTBEAT", "\talive\n"):
            self.assertFalse(watch.substantive(message(subject=subject, type="message")), subject)

    def test_non_string_or_missing_type_passes_through(self):
        for kind in (None, "", 0, False, ["heartbeat"], {"type": "heartbeat"}):
            self.assertTrue(watch.substantive(message(type=kind)), kind)


class MainNoiseFilter(unittest.TestCase):
    def test_question_wakes_with_the_unchanged_output_format(self):
        fresh = message("m-q", "Question about the design")
        stub = StubFetch(seed=[], polls=[[fresh]])
        code, out = run_main(ONE_POLL, stub)
        self.assertEqual((code, out), (0, "### m-q run:abc Question about the design\n"
                                          "please review\n"))
        self.assertEqual(stub.calls, [50, 50])  # one startup snapshot, one poll

    def test_worker_done_wakes(self):
        fresh = message("m-done", "worker_done", type="worker_done")
        code, out = run_main(ONE_POLL, StubFetch(seed=[], polls=[[fresh]]))
        self.assertEqual((code, out), (0, "### m-done run:abc worker_done\nplease review\n"))

    def test_self_authored_reply_in_the_poll_does_not_wake(self):
        noise = message("m-self", "Re:Question", run_id="abc", from_handle="run:abc")
        stub = StubFetch(seed=[], polls=[[noise]])
        code, out = run_main(ONE_POLL, stub)
        self.assertEqual((code, out), (2, TIMEOUT))
        self.assertEqual(stub.calls, [50, 50])

    def test_heartbeat_with_a_phase_subject_in_the_poll_does_not_wake(self):
        noise = message("m-beat", "Phase 2 of 4 complete", type="heartbeat")
        code, out = run_main(ONE_POLL, StubFetch(seed=[], polls=[[noise]]))
        self.assertEqual((code, out), (2, TIMEOUT))

    def test_seed_snapshot_alone_never_wakes(self):
        stale = message("m-old", "Question from before the snapshot")
        stub = StubFetch(seed=[stale], polls=[[stale]])
        code, out = run_main(ONE_POLL, stub)
        self.assertEqual((code, out), (2, TIMEOUT))

    def test_help_lists_the_unchanged_options(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit) as caught:
                watch.main(["--help"])
        self.assertEqual(caught.exception.code, 0)
        for option in ("--run", "--from-prefix", "--timeout-seconds", "--interval-seconds",
                       "--limit"):
            self.assertIn(option, out.getvalue())
