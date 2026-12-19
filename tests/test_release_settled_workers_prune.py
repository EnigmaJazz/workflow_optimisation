"""Tests for release-settled-workers.py --prune-masters (subprocess mocked; no real Orca or terminal)."""
import contextlib
import importlib.util
import io
import json
import os
import unittest
from types import SimpleNamespace
from unittest import mock

PATH = os.path.join(os.path.dirname(__file__), "..", "scripts", "release-settled-workers.py")
spec = importlib.util.spec_from_file_location("rsw", PATH)
rsw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rsw)

WORKING = ["x", "esc interrupt"]
IDLE = ["x", "ready"]


def row(handle, path):
    return {"runId": "r", "terminalState": "retained",
            "resource": {"terminalHandle": handle, "worktreeId": f"id::{path}"}}


def run_prune(rows, tails, repo=None, dirty=(), merged=(), dry=False):
    """tails: handle -> list of lines, or None for a read failure. repo: path -> git common dir."""
    closes = []

    def fake(cmd, **kw):
        out, code = "", 0
        if cmd[0] == "git":
            path, sub = cmd[2], cmd[3]
            if sub == "rev-parse":
                out = (repo or {}).get(path, "/repo/" + path)
            elif sub == "status":
                out = "M f" if path in dirty else ""
            elif sub == "merge-base":
                code = 0 if path in merged else 1
        elif cmd[2] == "read":
            tail = tails[cmd[4]]
            if tail is None:
                code = 1
            else:
                status, tail = tail if isinstance(tail, tuple) else ("running", tail)
                out = json.dumps({"result": {"terminal": {"status": status, "tail": tail}}})
        elif cmd[2] == "close":
            closes.append(cmd[4])
        return SimpleNamespace(returncode=code, stdout=out, stderr="")

    with mock.patch.object(rsw.subprocess, "run", side_effect=fake), contextlib.redirect_stdout(io.StringIO()) as buf:
        result = rsw.prune_masters(rows, "r", dry)
    return closes, result, buf.getvalue()


class PruneTest(unittest.TestCase):
    def test_detector_positive_control(self):
        with mock.patch.object(rsw.subprocess, "run", return_value=SimpleNamespace(
                returncode=0, stdout=json.dumps({"result": {"terminal": {"status": "running", "tail": WORKING}}}), stderr="")):
            self.assertTrue(rsw.master_working("t"))
        with mock.patch.object(rsw.subprocess, "run", return_value=SimpleNamespace(
                returncode=0, stdout=json.dumps({"result": {"terminal": {"status": "running", "tail": IDLE}}}), stderr="")):
            self.assertFalse(rsw.master_working("t"))

    def test_working_kept(self):
        closes, _, _ = run_prune([row("a", "p1")], {"a": WORKING}, merged={"p1"})
        self.assertEqual(closes, [])

    def test_dirty_kept(self):
        closes, _, _ = run_prune([row("a", "p1")], {"a": IDLE}, dirty={"p1"}, merged={"p1"})
        self.assertEqual(closes, [])

    def test_merged_closed(self):
        closes, res, out = run_prune([row("a", "p1")], {"a": IDLE}, merged={"p1"})
        self.assertEqual(closes, ["a"])
        self.assertEqual(res, (1, 0))
        self.assertIn("merged", out)

    def test_two_idle_one_repo_keeps_newest(self):
        repo = {"p1": "/R", "p2": "/R"}
        closes, _, _ = run_prune([row("old", "p1"), row("new", "p2")], {"old": IDLE, "new": IDLE}, repo=repo)
        self.assertEqual(closes, ["old"])

    def test_two_repos_keep_one_each(self):
        closes, _, _ = run_prune([row("a", "p1"), row("b", "p2")], {"a": IDLE, "b": IDLE})
        self.assertEqual(closes, [])

    def test_dry_run_closes_nothing(self):
        closes, _, out = run_prune([row("a", "p1")], {"a": IDLE}, merged={"p1"}, dry=True)
        self.assertEqual(closes, [])
        self.assertIn("would close a (merged)", out)

    def test_read_failure_skipped(self):
        closes, res, _ = run_prune([row("a", "p1")], {"a": None}, merged={"p1"})
        self.assertEqual((closes, res), ([], (0, 0)))

    def test_exited_terminal_skipped(self):
        # A closed terminal still reads ok, with status "exited" and an empty tail.
        closes, res, _ = run_prune([row("a", "p1")], {"a": ("exited", [])}, merged={"p1"})
        self.assertEqual((closes, res), ([], (0, 0)))


if __name__ == "__main__":
    unittest.main()
