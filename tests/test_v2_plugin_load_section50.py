"""Section 50 (verify/50-section-0-recover.sh) runs the fatal V2 plugin load check itself (Q184 S2 U2, F8).

These tests execute the section's own V2 block, not the helper alone: the helper supplies
check_plugin_loads, and the section decides when to call it, with which tree and which policy.
A `bun` shim on PATH records every probe, so recovery-only mode is proven probe-free, and the
valid fixture is the positive control that the shim sees a probe when one runs.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SECTION = REPO / "verify" / "50-section-0-recover.sh"
HELPERS = REPO / "verify" / "20-helpers.sh"
SETUP = 'async setup(ctx) { const reg = await ctx.session.hook("prompt", () => {}); return async () => { await reg.dispose() } }'
VALID = f'export default {{ id: "x", {SETUP} }}'
WITH_SERVER = f'export default {{ id: "x", {SETUP}, async server() {{ return {{}} }} }}'
NO_SETUP = 'export default { id: "x" }'
NO_HOOKS = 'export default { id: "x", async setup() { return async () => {} } }'
IMPORT_FAILS = 'throw new Error("broken at import")\n'
TRACKED = "workflow-health-check.ts"
UNTRACKED = "someone-elses-plugin.ts"


def section_block():
    source = SECTION.read_text(encoding="utf-8")
    start = source.index("# --- 0. V2 generated config root drift check ---")
    return source[start:source.index("# Muse and pre-V4.1 DeepSeek models are retired", start)]


def run_section(plugin_source, recovery_only=0, extra=None, hang=None):
    """extra: {name: source} written beside the tracked fixture. hang: a file name whose probe the bun
    shim ends with status 124, the status `timeout` returns, so the timeout branch runs without an 8 s wait."""
    root = Path(tempfile.mkdtemp())
    try:
        (root / "modules" / "checkers").mkdir(parents=True)
        (root / "modules" / "checkers" / "v2-config-check.py").write_text('print("clean\\tstub config root")\n')
        (root / "config" / "plugins").mkdir(parents=True)
        (root / "config" / "plugins" / TRACKED).write_text(plugin_source, encoding="utf-8")
        for name, source in (extra or {}).items():
            (root / "config" / "plugins" / name).write_text(source, encoding="utf-8")
        (root / "bin").mkdir()
        probes = root / "probes.log"
        probes.write_text("")
        shim = root / "bin" / "bun"
        hang_case = f'case "$PLUGIN_LOAD_CHECK_PATH" in */{hang}) exit 124 ;; esac\n' if hang else ""
        shim.write_text(f'#!/bin/sh\necho probe >> "{probes}"\n{hang_case}exec "{shutil.which("bun")}" "$@"\n')
        shim.chmod(0o755)
        script = ("FAIL=0\nFAIL_MESSAGES=()\nSKIPPED_MESSAGES=()\nRECOVERY_ONLY=1\nC_RED=\nC_RESET=\n"
                  + HELPERS.read_text(encoding="utf-8")
                  + f'\nRECOVERY_ONLY={recovery_only}\nOC_MAJOR=2\nVERIFY_MODULE_DIR="{root / "modules"}"\n'
                  + f'WORKSPACE="{REPO}"\nV2_SANDBOX_REPO="{root}"\nV2_CONFIG_ROOT="{root / "config"}"\n'
                  + section_block()
                  + '\nprintf "FATAL=%s\\n" "$FAIL"\nexit "$FAIL"\n')
        env = {**os.environ, "PATH": f"{root / 'bin'}:{os.environ['PATH']}"}
        out = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True,
                             stdin=subprocess.DEVNULL, timeout=120)
        return out.returncode, out.stdout + out.stderr, probes.read_text()
    finally:
        shutil.rmtree(root, ignore_errors=True)


@unittest.skipUnless(shutil.which("bun"), "bun is required to execute plugins")
class Section50PluginLoad(unittest.TestCase):
    def test_valid_v2_plugin_passes_and_the_probe_ran(self):
        rc, out, probes = run_section(VALID)
        self.assertEqual(rc, 0, out)
        self.assertIn("FATAL=0", out)
        self.assertIn("OK plugin factory: workflow-health-check.ts", out)
        self.assertIn("dispose completed", out)
        self.assertIn("probe", probes)  # positive control: the shim records a probe that runs

    def test_server_present_is_fatal_exit_6(self):
        rc, out, _ = run_section(WITH_SERVER)
        self.assertEqual(rc, 1, out)
        self.assertIn("(exit 6)", out)
        self.assertIn("own property server", out)
        self.assertNotIn("needs a callable setup", out)

    def test_setup_missing_is_fatal_exit_6(self):
        rc, out, _ = run_section(NO_SETUP)
        self.assertEqual(rc, 1, out)
        self.assertIn("(exit 6)", out)
        self.assertIn("needs a callable setup", out)
        self.assertNotIn("own property server", out)

    def test_zero_hooks_is_fatal_exit_5(self):
        rc, out, _ = run_section(NO_HOOKS)
        self.assertEqual(rc, 1, out)
        self.assertIn("(exit 5)", out)
        self.assertIn("registered no recognized hook", out)

    def test_untracked_import_failure_is_advisory(self):
        rc, out, _ = run_section(VALID, extra={UNTRACKED: IMPORT_FAILS})
        self.assertEqual(rc, 0, out)
        self.assertIn("FATAL=0", out)
        self.assertIn(f"!! advisory: plugin load check failed: ", out)
        self.assertIn(f"{UNTRACKED} (exit 3)", out)
        self.assertIn(f"OK plugin factory: {TRACKED}", out)

    def test_untracked_timeout_is_advisory(self):
        rc, out, _ = run_section(VALID, extra={UNTRACKED: VALID}, hang=UNTRACKED)
        self.assertEqual(rc, 0, out)
        self.assertIn("FATAL=0", out)
        self.assertIn(f"!! advisory: plugin load timed out: ", out)
        self.assertIn(f"OK plugin factory: {TRACKED}", out)

    def test_tracked_import_failure_is_fatal(self):
        rc, out, _ = run_section(IMPORT_FAILS)
        self.assertEqual(rc, 1, out)
        self.assertIn(f"{TRACKED} (exit 3)", out)
        self.assertNotIn("!! advisory", out)

    def test_tracked_timeout_is_fatal(self):
        rc, out, _ = run_section(VALID, hang=TRACKED)
        self.assertEqual(rc, 1, out)
        self.assertIn(f"plugin load timed out: ", out)
        self.assertNotIn("!! advisory", out)

    def test_recovery_only_runs_no_probe(self):
        rc, out, probes = run_section(WITH_SERVER, recovery_only=1)
        self.assertEqual(rc, 0, out)
        self.assertEqual(probes, "")
        self.assertNotIn("plugin load check failed", out)


if __name__ == "__main__":
    unittest.main()
