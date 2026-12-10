"""Tests for scripts/plan_compare.py. No network: the HTTP call is stubbed."""
import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "plan_compare", Path(__file__).resolve().parent.parent / "scripts" / "plan_compare.py")
pc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pc)

NAMES = list(pc.QUESTIONS)


class Stub:
    def __init__(self, values=None, error=None):
        self.values = values if values is not None else {n: 0.1 for n in NAMES}
        self.error = error
        self.calls = []

    def __call__(self, url, key, body, timeout):
        self.calls.append((url, key, body, timeout))
        if self.error:
            raise self.error
        return {"answers": {n: {"noul": v} for n, v in self.values.items()}}


class PlanCompareTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.plan = self.write("plan.md", "plan text")
        self.draft = self.write("draft.md", "draft text")
        self._env = dict(os.environ)
        os.environ["TYPESAFE_API_KEY"] = "k"
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(self._env)))

    def write(self, name, text):
        p = Path(self.tmp.name) / name
        p.write_text(text)
        return str(p)

    def run_cli(self, stub, *extra, plan=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = pc.main([plan or self.plan, self.draft, "--no-log", *extra], post=stub)
        text = out.getvalue()
        return code, (json.loads(text) if text.strip().startswith("{") else text)

    def test_all_low_is_same(self):
        stub = Stub()
        code, res = self.run_cli(stub)
        self.assertEqual((code, res["verdict"], res["schema"]), (0, "same", "plan-compare/v1"))
        self.assertEqual(len(stub.calls), 1)
        self.assertEqual(stub.calls[0][2]["model"], "jev-latest")
        self.assertEqual(set(stub.calls[0][2]["questions"]), set(NAMES))

    def test_threshold_is_read(self):
        vals = {n: 0.1 for n in NAMES}
        vals[NAMES[0]] = 0.3
        code, res = self.run_cli(Stub(vals))
        self.assertEqual((code, res["verdict"]), (10, "read"))

    def test_band_value_is_read(self):
        vals = {n: 0.1 for n in NAMES}
        vals[NAMES[2]] = 0.5
        code, res = self.run_cli(Stub(vals))
        self.assertEqual((code, res["verdict"]), (10, "read"))

    def test_missing_answer_is_read(self):
        vals = {n: 0.1 for n in NAMES[:-1]}
        code, res = self.run_cli(Stub(vals))
        self.assertEqual((code, res["verdict"], res["reason"]), (10, "read", "missing_answer"))

    def test_http_error_is_read(self):
        code, res = self.run_cli(Stub(error=OSError("boom")))
        self.assertEqual((code, res["verdict"], res["reason"]), (10, "read", "api_failure"))

    def test_oversize_no_call_with_positive_control(self):
        big = self.write("big.md", "x" * (4 * 70000))
        stub = Stub()
        code, res = self.run_cli(stub, plan=big)
        self.assertEqual((code, res["verdict"], res["reason"]), (10, "read", "input_too_large"))
        self.assertEqual(stub.calls, [])
        small = Stub()
        self.run_cli(small)
        self.assertEqual(len(small.calls), 1)

    def test_single_question_limit(self):
        # state just over 32000 tokens alone trips the per-question limit
        mid = self.write("mid.md", "x" * (4 * 32000))
        stub = Stub()
        code, res = self.run_cli(stub, plan=mid)
        self.assertEqual(res["reason"], "input_too_large")
        self.assertEqual(stub.calls, [])

    def test_missing_key_no_call(self):
        del os.environ["TYPESAFE_API_KEY"]
        stub = Stub()
        code, res = self.run_cli(stub)
        self.assertEqual((code, res["verdict"], res["reason"]), (10, "read", "no_key"))
        self.assertEqual(stub.calls, [])

    def test_dry_run_no_call(self):
        stub = Stub()
        code, res = self.run_cli(stub, "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(stub.calls, [])
        self.assertIn("request", res)
        self.assertIn("tokens_estimate", res)

    def test_calibrate_requires_yes_send(self):
        rows = self.write("pairs.tsv", f"{self.plan}\t{self.draft}\tsame\n")
        stub = Stub()
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = pc.main(["--calibrate", rows, "--no-log"], post=stub)
        self.assertEqual(code, 2)
        self.assertEqual(stub.calls, [])

    def test_calibrate_with_yes_send(self):
        rows = self.write("pairs.tsv", f"{self.plan}\t{self.draft}\tsame\n{self.plan}\t{self.draft}\tread\n")
        stub = Stub()
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = pc.main(["--calibrate", rows, "--yes-send", "--no-log"], post=stub)
        self.assertEqual(code, 0)
        self.assertEqual(len(stub.calls), 2)
        res = json.loads(out.getvalue())
        self.assertEqual((res["rows"], res["agree"]), (2, 1))

    def test_log_line_written(self):
        log = Path(self.tmp.name) / "log.tsv"
        with contextlib.redirect_stdout(io.StringIO()):
            pc.main([self.plan, self.draft, "--log", str(log)], post=Stub())
        fields = log.read_text().rstrip("\n").split("\t")
        self.assertEqual(fields[1:4], [self.plan, self.draft, "same"])

    def test_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(pc.main([], post=Stub()), 2)
            self.assertEqual(pc.main(["/nonexistent", self.draft, "--no-log"], post=Stub()), 2)


if __name__ == "__main__":
    unittest.main()
