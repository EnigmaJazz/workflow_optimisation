"""Verifier V2 mode (queue Q44): section 0 checks the V2 config root against a derive dry run instead of repairing V1 files."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CHECKER = REPO / "verify" / "checkers" / "v2-config-check.py"
SECTION = REPO / "verify" / "50-section-0-recover.sh"


class Fixture:
    """A fake workspace whose derive script prints chosen output, records its argv and exits with a chosen code."""

    def __init__(self, output="", code=0, with_root=True, with_derive=True):
        self.dir = Path(tempfile.mkdtemp())
        self.workspace = self.dir / "ws"
        (self.workspace / "scripts").mkdir(parents=True)
        (self.workspace / "global-config").mkdir()
        self.root = self.dir / "v2root"
        if with_root:
            self.root.mkdir()
        self.argv_log = self.dir / "argv.log"
        if with_derive:
            body = f"import sys\nopen({str(self.argv_log)!r}, 'w').write(' '.join(sys.argv[1:]))\nprint({output!r})\nsys.exit({code})\n"
            (self.workspace / "scripts" / "derive-v2-config.py").write_text(body)

    def run(self):
        proc = subprocess.run([sys.executable, str(CHECKER), str(self.workspace), str(self.dir / "sandbox"), str(self.root)],
                              capture_output=True, text=True)
        return proc.returncode, proc.stdout.strip()


class Checker(unittest.TestCase):
    def test_a_matching_root_is_clean(self):
        code, out = Fixture("[derive-v2] note: x\n[derive-v2] dry-run - nothing was written. Re-run with --apply to write.").run()
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("clean\t"), out)

    def test_drift_is_an_error_naming_files_and_the_fix(self):
        code, out = Fixture("[derive-v2] would replace /r/opencode.json\n[derive-v2] would create /r/plugins/a.ts\n[derive-v2] dry-run - nothing was written.").run()
        self.assertTrue(out.startswith("error\t"), out)
        self.assertIn("2 V2 config file(s) differ", out)
        self.assertIn("opencode.json", out)
        self.assertIn("derive --apply", out)

    def test_the_dry_run_line_is_not_counted_as_drift(self):
        _, out = Fixture("[derive-v2] dry-run - nothing was written. Re-run with --apply to write.").run()
        self.assertTrue(out.startswith("clean\t"), out)

    def test_a_note_that_merely_contains_the_word_would_is_not_drift(self):
        marker = "[derive-v2] dry-run - nothing was written. Re-run with --apply to write."
        _, out = Fixture("[derive-v2] note: native grep: a global ask would expose it to plugin-owned agents\n" + marker).run()
        self.assertTrue(out.startswith("clean\t"), out)
        _, out = Fixture("[derive-v2] note: it would expose x\n[derive-v2] would replace /r/opencode.json\n" + marker).run()
        self.assertIn("1 V2 config file(s) differ", out)
        self.assertIn("opencode.json", out)

    def test_a_change_line_in_an_unknown_shape_is_an_error_never_clean(self):
        marker = "[derive-v2] dry-run - nothing was written. Re-run with --apply to write."
        _, out = Fixture("[derive-v2] would-replace /r/opencode.json\n" + marker).run()
        self.assertTrue(out.startswith("error\tderive printed a change line this check cannot parse"), out)
        _, out = Fixture("[derive-v2] would /r/opencode.json\n" + marker).run()
        self.assertTrue(out.startswith("error\t"), out)

    def test_a_permission_warning_is_an_error_even_without_drift(self):
        _, out = Fixture("[derive-v2] WARNING: agent a: approval tool t is 'allow', so V2 will not prompt for it\n"
                         "[derive-v2] dry-run - nothing was written.").run()
        self.assertTrue(out.startswith("error\t1 permission or path warning(s)"), out)
        self.assertIn("approval tool t", out)

    def test_output_without_the_completion_marker_is_never_clean(self):
        for output in ("", "[derive-v2] note: dropped 1 legacy setting"):
            _, out = Fixture(output).run()
            self.assertTrue(out.startswith("error\tderive gave no dry-run completion marker"), out)

    def test_notes_about_moved_or_kept_settings_are_shown_on_a_clean_result(self):
        marker = "[derive-v2] dry-run - nothing was written."
        _, out = Fixture("[derive-v2] note: moved subagent_depth to experimental.subagent_depth\n[derive-v2] note: agent x mirrored\n" + marker).run()
        self.assertTrue(out.startswith("clean\t"), out)
        self.assertIn("note: moved subagent_depth", out)
        self.assertNotIn("mirrored", out)

    def test_a_derive_failure_is_an_error_with_its_last_line(self):
        _, out = Fixture("[derive-v2] error: plugin entry needs a decision", code=2).run()
        self.assertTrue(out.startswith("error\tderive failed (2)"), out)
        self.assertIn("needs a decision", out)

    def test_a_missing_root_or_script_is_an_error_not_a_pass(self):
        self.assertTrue(Fixture(with_root=False).run()[1].startswith("error\tthe V2 config root does not exist"))
        self.assertTrue(Fixture(with_derive=False).run()[1].startswith("error\tthe derive script is missing"))

    def test_it_never_asks_derive_to_write(self):
        fixture = Fixture("")
        fixture.run()
        argv = fixture.argv_log.read_text()
        self.assertNotIn("--apply", argv)
        self.assertIn(f"--target {fixture.root}", argv)
        self.assertIn(f"--source {fixture.workspace / 'global-config'}", argv)

    def test_the_real_derive_dry_run_is_understood(self):
        # Against the real script and a temp root: an empty root differs from global-config, which must read as drift (not a crash).
        root = Path(tempfile.mkdtemp())
        sandbox = Path.home() / "agent-sandbox-integration"
        if not sandbox.is_dir():
            self.skipTest("the sandbox repository is not present")
        proc = subprocess.run([sys.executable, str(CHECKER), str(REPO), str(sandbox), str(root)], capture_output=True, text=True)
        self.assertTrue(proc.stdout.startswith("error\t"), proc.stdout)
        self.assertIn("differ from global-config", proc.stdout)
        self.assertEqual(list(root.iterdir()), [])  # read-only: nothing was written

    def test_a_changed_or_absent_workflow_copy_is_drift(self):
        # Q199 S3: the derive dry run compares every staged file, so the WORKFLOW.md copy needs no second check.
        sandbox = Path.home() / "agent-sandbox-integration"
        if not sandbox.is_dir():
            self.skipTest("the sandbox repository is not present")
        root = Path(tempfile.mkdtemp()) / "v2root"
        subprocess.run([sys.executable, str(REPO / "scripts" / "derive-v2-config.py"), "--source", str(REPO / "global-config"),
                        "--sandbox-repo", str(sandbox), "--out", str(root), "--root-path", str(root)], check=True, capture_output=True)

        def check():
            return subprocess.run([sys.executable, str(CHECKER), str(REPO), str(sandbox), str(root)], capture_output=True, text=True).stdout

        overlay = root.parent / "home" / ".config" / "opencode"  # --out does not publish the Systematic HOME overlay
        overlay.mkdir(parents=True)
        shutil.copy2(root / "systematic.jsonc", overlay)
        copy = root / "WORKFLOW.md"
        self.assertEqual(copy.read_bytes(), (REPO / "WORKFLOW.md").read_bytes())
        self.assertTrue(check().startswith("clean\t"), check())  # positive control
        for label, change in (("changed", lambda: copy.write_text("stale")), ("absent", copy.unlink)):
            with self.subTest(label):
                change()
                out = check()
                self.assertTrue(out.startswith("error\t1 V2 config file(s) differ"), out)
                self.assertIn("WORKFLOW.md", out)


class Wiring(unittest.TestCase):
    text = SECTION.read_text()

    def test_the_script_parses(self):
        self.assertEqual(subprocess.run(["bash", "-n", str(SECTION)]).returncode, 0)

    def test_v2_runs_the_checker_and_the_v1_recovery_body_is_gone(self):
        # Q184 S1a U3 deletes the V1 recovery body, so the section is the V2 check alone. The first two assertions
        # are positive controls. The same scan must still find the V2 gate and its checker.
        self.assertIn('[ "${OC_MAJOR:-0}" = "2" ]', self.text)
        self.assertIn("v2-config-check.py", self.text)
        for delegate in ("recover_opencode_config", "recover_tui_config", "recover-cli-config.py", "recover_agents_file",
                         "recover_reviewed_router_skills", "recover_systematic_config", "recover_fallback_policy",
                         "LOCAL_AUTO_UPDATE_SURFACE_INVALID"):
            self.assertNotIn(delegate, self.text, delegate)

    def test_the_section_has_no_v1_else_branch(self):
        section, marker, shared = self.text.partition("\n# Muse and pre-V4.1 DeepSeek models")
        self.assertTrue(marker, "shared-check marker missing")
        branch = r"(?m)^[ \t]*(?:else|elif)\b"
        self.assertRegex(shared, branch, "recovery-only branch is the positive control")
        self.assertNotRegex(section, branch)

    def test_the_section_closes_before_the_shared_checks(self):
        self.assertRegex(self.text, r"\nfi\n\n# Muse and pre-V4\.1 DeepSeek models")


if __name__ == "__main__":
    unittest.main()
