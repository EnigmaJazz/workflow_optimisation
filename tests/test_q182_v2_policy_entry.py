"""Q182 U1b: the V2 entry runs the writer, family and retired-name checks.

``verify/checkers/check-q182-v2.cjs`` reads the shared functions from
``check-runtime-agents.cjs`` and runs them on a V2 runtime config. Section 9
calls it in the V2 branch. These tests run it on the source config with the
shapes derive adds (an ``-astra`` alias and a Systematic access mirror) and
prove that a planted writer leak, a late wildcard, a family clash and a retired
name each fail with a stable code.

Run: python3 -m unittest tests/test_q182_v2_policy_entry.py -v
"""

import copy
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ENTRY = REPO / "verify" / "checkers" / "check-q182-v2.cjs"
CHECKER = REPO / "verify" / "checkers" / "check-runtime-agents.cjs"
CONFIG = REPO / "global-config" / "opencode.json"
FALLBACK = REPO / "global-config" / "rate-limit-fallback.json"
SECTION_9 = REPO / "verify" / "59-section-8-9-config-runtime.sh"


def derived_shape():
    """Return the source config with the agents derive adds on V2."""
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    agents = config["agent"]
    agents["frontend-dev-premium-astra"] = copy.deepcopy(agents["frontend-dev-premium"])
    agents["systematic-implementer"] = {
        "permission": {
            "sandbox_apply": "ask",
            "task": {writer: "deny" for writer in ("gentle-ai-worker", "frontend-apply", "frontend-apply-local")},
        },
        "tools": {"sandbox_apply": True},
    }
    return config


class V2PolicyEntry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runtime = shutil.which("node") or shutil.which("bun")
        if cls.runtime is None:
            raise unittest.SkipTest("no JavaScript runtime found (node or bun)")

    def run_entry(self, config, checker=CHECKER, debug_dir=None):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "opencode.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            shutil.copytree(CONFIG.parent / "prompts", Path(tmp) / "prompts")
            args = [self.runtime, str(ENTRY), str(path), str(FALLBACK), str(checker)]
            if debug_dir is not None:
                args.append(str(debug_dir))
            result = subprocess.run(
                args, capture_output=True, text=True, check=False,
            )
        failures = [line.strip()[3:].strip() for line in result.stderr.splitlines() if line.strip().startswith("!!")]
        return result.returncode, failures

    def test_derived_shape_passes(self):
        code, failures = self.run_entry(derived_shape())
        self.assertEqual((code, failures), (0, []))

    def test_planted_glob_leak_fails(self):
        config = derived_shape()
        config["agent"]["vision"]["permission"]["task"]["gentle-*"] = "allow"
        self.assertEqual(
            self.run_entry(config),
            (1, ["WRITER_DISPATCH_GLOB_GRANT_OUTSIDE_ALLOWLIST: vision.gentle-ai-worker"]),
        )

    def test_late_wildcard_on_the_astra_alias_fails(self):
        config = derived_shape()
        task = config["agent"]["frontend-dev-premium-astra"]["permission"]["task"]
        task["*"] = task.pop("*")
        self.assertEqual(
            self.run_entry(config),
            (1, [
                "WRITER_DISPATCH_WILDCARD_GRANT_OUTSIDE_ALLOWLIST: frontend-dev-premium-astra.gentle-ai-worker",
                "WRITER_DISPATCH_WILDCARD_GRANT_OUTSIDE_ALLOWLIST: frontend-dev-premium-astra.frontend-apply",
                "WRITER_DISPATCH_WILDCARD_GRANT_OUTSIDE_ALLOWLIST: frontend-dev-premium-astra.frontend-apply-local",
            ]),
        )

    def test_planted_family_clash_fails(self):
        config = derived_shape()
        config["agent"]["gentle-ai-verify-lean"]["model"] = config["agent"]["gentle-ai-worker"]["model"]
        code, failures = self.run_entry(config)
        self.assertEqual(code, 1)
        self.assertEqual(len(failures), 1)
        self.assertTrue(failures[0].startswith("PRIMARY_REVIEW_SAME_FAMILY: configured gentle-ai-worker and gentle-ai-verify-lean"))

    def test_planted_retired_name_fails(self):
        source = CHECKER.read_text(encoding="utf-8")
        declaration = (
            '\nconst RETIRED_AGENT_NAMES=['
            '"pm-odd","pm-systematic","planner","planner-evidence",'
            '"advisor-design-pre","advisor-design-post",'
            '"advisor-integration-pre","advisor-integration-post",'
            '"advisor-maintainability-pre","advisor-maintainability-post",'
            '"advisor-security-pre","advisor-security-post",'
            '"advisor-spec-pre","advisor-spec-post",'
            '"advisor-testing-pre","advisor-testing-post",'
            '"advisor-evidence",'
            '"gentle-ai-verify","gentle-ai-verify-routine","odd-apply",'
            '"gentle-ai-verify-astra","gentle-ai-verify-routine-astra","odd-apply-astra"'
            ']\n'
        )
        self.assertEqual(source.count(declaration), 1)
        with tempfile.TemporaryDirectory() as tmp:
            checker = Path(tmp) / "check-runtime-agents.cjs"
            checker.write_text(
                source.replace(declaration, '\nconst RETIRED_AGENT_NAMES=["vision"]\n'),
                encoding="utf-8",
            )
            self.assertEqual(self.run_entry(derived_shape(), checker), (1, [
                "RETIRED_AGENT_PRESENT: config: vision",
                "RETIRED_AGENT_PRESENT: fallback: vision",
            ]))

    def test_missing_shared_function_is_an_input_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            checker = Path(tmp) / "check-runtime-agents.cjs"
            checker.write_text(
                CHECKER.read_text(encoding="utf-8").replace("function lastTaskRule(", "function renamedRule("),
                encoding="utf-8",
            )
            code, failures = self.run_entry(derived_shape(), checker)
        self.assertEqual(code, 2)
        self.assertTrue(failures[0].startswith("Q182_V2_INPUT_INVALID"), failures)

    def test_section_9_calls_the_entry_in_the_v2_branch(self):
        text = SECTION_9.read_text(encoding="utf-8")
        v2_branch = text[text.index('if [ "${OC_MAJOR:-0}" = "2" ]; then'):text.index("SECTION_9_RUNTIME_AGENT_CHECKER_NOT_RUN")]
        self.assertIn('"$VERIFY_MODULE_DIR/checkers/check-q182-v2.cjs"', v2_branch)
        self.assertIn('fail "Q182_V2_POLICY_CHECK_FAILED"', v2_branch)

    def test_unreadable_fallback_path_is_an_input_error(self):
        config = derived_shape()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "opencode.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            missing = Path(tmp) / "no-such-fallback.json"
            result = subprocess.run(
                [self.runtime, str(ENTRY), str(path), str(missing), str(CHECKER)],
                capture_output=True, text=True, check=False,
            )
        self.assertEqual(result.returncode, 2)
        self.assertIn("Q182_V2_INPUT_INVALID", result.stderr)
        # Positive control: a readable fallback on the same config passes.
        self.assertEqual(self.run_entry(config), (0, []))

    def test_absent_task_map_fails_and_disabled_task_tool_passes(self):
        config = derived_shape()
        del config["agent"]["frontend-dev"]["permission"]["task"]
        code, failures = self.run_entry(config)
        self.assertEqual(code, 1)
        self.assertIn("WRITER_DISPATCH_TASK_MAP_ABSENT: frontend-dev", failures)
        # Positive control: the same absent map is exempt with task disabled.
        config = derived_shape()
        del config["agent"]["frontend-dev"]["permission"]["task"]
        config["agent"]["frontend-dev"]["tools"]["task"] = False
        self.assertEqual(self.run_entry(config), (0, []))

    def test_corrupt_debug_file_is_an_input_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            debug = Path(tmp) / "debug"
            debug.mkdir()
            (debug / "gentle-ai-worker.json").write_text("{not json", encoding="utf-8")
            code, failures = self.run_entry(derived_shape(), debug_dir=debug)
        self.assertEqual(code, 2)
        self.assertTrue(any("Q182_V2_INPUT_INVALID" in f for f in failures))
        # Positive control: an empty debug directory in the same shape skips.
        with tempfile.TemporaryDirectory() as tmp:
            debug = Path(tmp) / "debug"
            debug.mkdir()
            self.assertEqual(self.run_entry(derived_shape(), debug_dir=debug), (0, []))

    def test_missing_debug_file_is_skipped_and_corrupt_one_is_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            debug = Path(tmp) / "debug"
            debug.mkdir()
            self.assertEqual(self.run_entry(derived_shape(), debug_dir=debug), (0, []))
            (debug / "gentle-ai-worker.json").write_text("{not json", encoding="utf-8")
            self.assertEqual(self.run_entry(derived_shape(), debug_dir=debug)[0], 2)

    def test_unsearchable_debug_dir_is_an_input_error(self):
        # An existing debug file whose directory cannot be searched must not be
        # silently skipped; existsSync() hides it, so the entry must stat it.
        with tempfile.TemporaryDirectory() as tmp:
            debug = Path(tmp) / "debug"
            debug.mkdir()
            (debug / "gentle-ai-worker.json").write_text("{not json", encoding="utf-8")
            original = debug.stat().st_mode & 0o777
            try:
                debug.chmod(0o000)
                code, failures = self.run_entry(derived_shape(), debug_dir=debug)
            finally:
                debug.chmod(original)
        self.assertEqual(code, 2)
        self.assertTrue(any("Q182_V2_INPUT_INVALID" in f for f in failures), failures)

    def test_unreadable_debug_path_is_an_input_error(self):
        # A directory in place of the debug file cannot be read; the read-error
        # path must exit 2 rather than treating the probe as absent.
        with tempfile.TemporaryDirectory() as tmp:
            debug = Path(tmp) / "debug"
            debug.mkdir()
            (debug / "gentle-ai-worker.json").mkdir()
            code, failures = self.run_entry(derived_shape(), debug_dir=debug)
        self.assertEqual(code, 2)
        self.assertTrue(any("Q182_V2_INPUT_INVALID" in f for f in failures), failures)


if __name__ == "__main__":
    unittest.main()
