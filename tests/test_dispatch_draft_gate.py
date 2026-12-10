"""D42 plan-draft gate in scripts/dispatch-worker.sh (owner 06/12/26)."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "dispatch-worker.sh"

ORCA_STUB = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$ORCA_CALLS"
case "$1 $2" in
  "terminal list") echo '{"ok":true,"result":{"terminals":[{"handle":"term_1","agentIdentity":"opencode2"}]}}' ;;
  "orchestration worker-start") echo '{"ok":true,"result":{"dispatchId":"ctx_abc123"}}' ;;
  *) echo '{"ok":true,"result":{}}' ;;
esac
"""


class DraftGate(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        scripts = self.tmp / "scripts"
        scripts.mkdir()
        shutil.copy(SCRIPT, scripts / "dispatch-worker.sh")
        (scripts / "codegraph-ensure.sh").write_text("#!/usr/bin/env bash\nexit 0\n")
        bindir = self.tmp / "bin"
        bindir.mkdir()
        (bindir / "orca").write_text(ORCA_STUB)
        for f in (scripts / "codegraph-ensure.sh", bindir / "orca"):
            f.chmod(0o755)
        self.calls = self.tmp / "calls.txt"
        self.log = self.tmp / "log.tsv"
        self.wt = self.tmp / "wt"
        self.wt.mkdir()
        self.env = dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}", ORCA_CALLS=str(self.calls),
                        WORKFLOW_DISPATCH_DRAFT_LOG=str(self.log))

    def run_script(self, *args):
        return subprocess.run(["bash", str(self.tmp / "scripts" / "dispatch-worker.sh"), str(self.wt), *args],
                              env=self.env, capture_output=True, text=True)

    def started(self):
        return self.calls.exists() and "worker-start" in self.calls.read_text()

    def test_master_dispatch_without_flag_is_refused_before_any_orca_call(self):
        r = self.run_script("--agent", "opencode2", "--run", "run_1", "--spec", "do it")
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertIn("D42", r.stderr)
        self.assertFalse(self.calls.exists())
        self.assertFalse(self.log.exists())

    def test_terminal_reprompt_without_flag_is_refused(self):
        r = self.run_script("--terminal", "term_1", "--run", "run_1", "--spec", "do it")
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertFalse(self.calls.exists())

    def test_blank_routine_and_missing_draft_file_are_refused(self):
        r = self.run_script("--agent", "opencode2", "--routine", "  ", "--spec", "x")
        self.assertEqual(r.returncode, 3, r.stderr)
        r = self.run_script("--agent", "opencode2", "--plan-draft", str(self.tmp / "nope.md"), "--spec", "x")
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertFalse(self.calls.exists())

    def test_both_flags_are_refused(self):
        draft = self.tmp / "d.md"
        draft.write_text("draft")
        r = self.run_script("--agent", "opencode2", "--plan-draft", str(draft), "--routine", "tiny", "--spec", "x")
        self.assertEqual(r.returncode, 2, r.stderr)

    def test_routine_reason_dispatches_logs_and_is_not_forwarded(self):
        r = self.run_script("--agent", "opencode2", "--run", "run_1", "--routine", "one-line typo fix", "--spec", "x")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(self.started())
        self.assertNotIn("--routine", self.calls.read_text())
        self.assertNotIn("one-line typo fix", self.calls.read_text())
        row = self.log.read_text().strip().split("\t")
        self.assertEqual(row[1:], [str(self.wt), "routine", "one-line typo fix"])

    def test_plan_draft_file_dispatches_and_logs_its_path(self):
        draft = self.tmp / "d.md"
        draft.write_text("draft")
        r = self.run_script("--agent", "opencode2", "--run", "run_1", "--plan-draft", str(draft), "--spec", "x")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(self.started())
        self.assertNotIn("--plan-draft", self.calls.read_text())
        self.assertEqual(self.log.read_text().strip().split("\t")[2:], ["draft", str(draft.resolve())])

    def test_flag_text_inside_a_spec_is_not_a_flag(self):
        r = self.run_script("--agent", "opencode2", "--spec", "--routine")
        self.assertEqual(r.returncode, 3, r.stderr)

    def test_ungated_dispatch_needs_no_flag_and_rejects_one(self):
        # Positive control for "not gated": a generic agent starts without a flag.
        r = self.run_script("--agent", "claude", "--run", "run_1", "--spec", "review")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(self.started())
        self.assertFalse(self.log.exists())
        r = self.run_script("--agent", "claude", "--routine", "x", "--spec", "review")
        self.assertEqual(r.returncode, 2, r.stderr)

    def test_spec_value_spelled_as_a_flag_does_not_hide_a_real_terminal(self):
        # Codex r1 B1: the literal prompt "--spec" must not consume the next real flag.
        r = self.run_script("--spec", "--spec", "--terminal", "term_1", "--run", "run_1")
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertFalse(self.calls.exists())

    def test_empty_routine_is_a_flag(self):
        # Codex r1 B2: an empty reason still counts as the flag.
        r = self.run_script("--agent", "claude", "--routine", "", "--spec", "review")
        self.assertEqual(r.returncode, 2, r.stderr)
        r = self.run_script("--agent", "opencode2", "--routine", "", "--spec", "x")
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertFalse(self.calls.exists())

    def test_advice_file_is_not_a_plan_draft(self):
        home = self.tmp / "home"
        advice = home / "orca" / "advice" / "repo" / "c.md"
        advice.parent.mkdir(parents=True)
        advice.write_text("advice")
        self.env["HOME"] = str(home)
        r = self.run_script("--agent", "opencode2", "--plan-draft", str(advice), "--spec", "x")
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertIn("advice file", r.stderr)
        self.assertFalse(self.calls.exists())
        draft = home / "orca" / "plan-drafts" / "repo" / "c.md"  # positive control: same HOME, a real draft
        draft.parent.mkdir(parents=True)
        draft.write_text("draft")
        r = self.run_script("--agent", "opencode2", "--run", "run_1", "--plan-draft", str(draft), "--spec", "x")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_empty_draft_file_is_refused(self):
        draft = self.tmp / "empty.md"
        draft.write_text("")
        r = self.run_script("--agent", "opencode2", "--plan-draft", str(draft), "--spec", "x")
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertFalse(self.calls.exists())

    def test_tier3_implement_dispatch_is_gated(self):
        r = self.run_script("--agent", "antigravity", "--tier3-mode", "implement", "--spec", "x")
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertIn("D42", r.stderr)
        self.assertFalse(self.calls.exists())

    def test_terminal_reprompt_with_routine_reason_starts(self):
        r = self.run_script("--terminal", "term_1", "--run", "run_1", "--routine", "follow-up answer",
                            "--spec", "continue")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(self.started())
        calls = self.calls.read_text()
        self.assertIn("term_1", calls)
        self.assertNotIn("--routine", calls)
        self.assertEqual(self.log.read_text().strip().split("\t")[2], "routine")

    def test_advise_dispatch_is_not_gated_and_implement_is_the_control(self):
        r = self.run_script("--agent", "antigravity", "--tier3-mode", "advise", "--run", "run_1", "--spec", "q")
        self.assertNotEqual(r.returncode, 3, r.stderr)  # refused later by tier3 checks, not by the D42 gate
        self.assertNotIn("D42", r.stderr)
        self.assertFalse(self.log.exists())
        r = self.run_script("--agent", "antigravity", "--tier3-mode", "implement", "--run", "run_1", "--spec", "q")
        self.assertEqual(r.returncode, 3, r.stderr)  # control: the gate does fire for implement
        self.assertIn("D42", r.stderr)
        r = self.run_script("--agent", "antigravity", "--tier3-mode", "advise", "--routine", "x", "--spec", "q")
        self.assertEqual(r.returncode, 2, r.stderr)  # the flags stay implementation-only


if __name__ == "__main__":
    unittest.main()
