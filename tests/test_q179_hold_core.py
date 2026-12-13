"""Q179 U1: held core packages never reach the generated apply script."""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "host-scripts" / "check-updates.sh"
CONFIG = REPO / "global-config" / "opencode.json"
DERIVE = REPO / "scripts" / "derive-v2-config.py"
TIMER = REPO / "scripts" / "v2-plugin-autoupdate.py"

LOG = """printf '%s %s\\n' "$(basename "$0")" "$*" >> "$STUB_LOG"\n"""
BREW = LOG + (
    'if [ "$1" = outdated ] && [ "$2" = --quiet ] && [ -n "$STUB_BREW_OUTDATED" ]; then\n'
    '  printf \'%s\\n\' "$STUB_BREW_OUTDATED"\n'
    'fi\n'
    'exit 0\n'
)
OPENCODE = LOG + (
    'if [ "$1" = --version ]; then printf \'%s\\n\' 2.5.1; fi\n'
    'exit 0\n'
)


def load_derive():
    spec = importlib.util.spec_from_file_location("derive_v2_hold_core", DERIVE)
    assert spec is not None, f"no import spec for {DERIVE}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    assert spec.loader is not None, f"no loader for {DERIVE}"
    spec.loader.exec_module(mod)
    return mod


class HoldCoreTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="q179-u1-")
        self.bindir = Path(self.home) / ".local" / "bin"
        self.bindir.mkdir(parents=True, exist_ok=True)
        self.stub_log = Path(self.home) / "stub.log"
        self.state = Path(self.home) / ".cache" / "check-updates" / "last-check.txt"
        self.apply = self.bindir / "apply-updates.sh"
        self.env = {
            "HOME": self.home,
            "PATH": f"{self.home}/.local/bin:/usr/bin:/bin",
            "STUB_LOG": str(self.stub_log),
            "STUB_BREW_OUTDATED": "",
        }
        self._stubs()

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def _stub(self, name, body):
        path = self.bindir / name
        path.write_text("#!/usr/bin/env bash\n" + body, encoding="utf-8")
        path.chmod(0o755)

    def _stubs(self):
        for name in ("apt", "snap", "flatpak", "pipx", "uv", "notify-send"):
            self._stub(name, LOG + "exit 0\n")
        self._stub("docker", LOG + "exit 1\n")
        self._stub("brew", BREW)
        self._stub("opencode", OPENCODE)
        self._stub("opencode2", OPENCODE)

    def _run(self, outdated):
        self.env["STUB_BREW_OUTDATED"] = outdated
        return subprocess.run(["bash", str(SCRIPT)], env=self.env,
                              capture_output=True, text=True, timeout=120)

    def _run_apply(self):
        return subprocess.run(["bash", str(self.apply)], env=self.env,
                              capture_output=True, text=True, timeout=120)

    def _state(self):
        return self.state.read_text(encoding="utf-8")

    def _log(self):
        return self.stub_log.read_text(encoding="utf-8") if self.stub_log.exists() else ""

    @staticmethod
    def _held(text):
        return [line for line in text.splitlines() if "held for maintenance session" in line]

    def test_only_the_allowlisted_formula_is_upgraded(self):
        result = self._run("gentle-ai\ngh")
        self.assertEqual(result.returncode, 0, result.stderr)
        apply_text = self.apply.read_text(encoding="utf-8")
        self.assertIn("brew upgrade 'gh'", apply_text)
        self.assertNotIn("'gentle-ai'", apply_text)
        self.assertNotIn("opencode upgrade", apply_text)
        held = self._held(self._state())
        self.assertEqual(len(held), 2, held)
        self.assertTrue(any("gentle-ai" in line for line in held), held)
        self.assertTrue(any("@opencode/cli" in line for line in held), held)
        applied = self._run_apply()
        self.assertEqual(applied.returncode, 0, applied.stderr)
        log = self._log()
        self.assertIn("brew upgrade gh", log)
        self.assertNotIn("brew upgrade gentle-ai", log)
        self.assertFalse([line for line in log.splitlines() if line.startswith("opencode")], log)

    def test_held_items_only_removes_the_stale_script_and_reports_both(self):
        self.apply.write_text("SENTINEL: stale apply script\n", encoding="utf-8")
        result = self._run("gentle-ai")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.apply.exists())
        state = self._state()
        self.assertEqual(len(self._held(state)), 2, state)
        self.assertIn("Nothing to apply", state)
        self.assertNotIn("To apply everything", state)
        self.assertNotIn("Or run the generated script", state)
        self.assertNotIn("opencode upgrade", state)

    def test_a_v2_binary_alias_never_triggers_an_opencode_upgrade(self):
        alias = self.bindir / "opencode2"
        alias.unlink()
        alias.symlink_to(self.bindir / "opencode")
        result = self._run("gentle-ai\ngh")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("opencode", self.apply.read_text(encoding="utf-8"))
        applied = self._run_apply()
        self.assertEqual(applied.returncode, 0, applied.stderr)
        log = self._log()
        self.assertFalse([line for line in log.splitlines()
                          if line.startswith(("opencode", "opencode2"))], log)

    def test_source_carries_the_held_core_settings(self):
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        self.assertIs(cfg["autoupdate"], False)
        self.assertIs(cfg["automations"], False)

    def test_derive_carries_the_settings_and_keeps_the_plugin_projection(self):
        out, _notes = load_derive().derive_config({
            "autoupdate": False,
            "automations": False,
            "plugin": ["@fro.bot/systematic@3.27.0"],
        })
        self.assertEqual(out["plugins"], ["@fro.bot/systematic@~3.27.0"])
        self.assertIs(out["autoupdate"], False)
        self.assertIs(out["automations"], False)
        control, _ = load_derive().derive_config({"plugin": ["@fro.bot/systematic@3.27.0"]})
        self.assertEqual(control["plugins"], out["plugins"])

    def test_the_plugin_timer_cannot_upgrade_the_cli(self):
        text = TIMER.read_text(encoding="utf-8")
        self.assertNotIn("@opencode/cli", text)
        self.assertNotIn("opencode upgrade", text)


if __name__ == "__main__":
    unittest.main()
