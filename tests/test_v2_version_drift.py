"""Fixture-driven controls for the Q179 U2 drift checker and its section-50 advisory site."""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CHECKER = REPO / "verify" / "checkers" / "v2-version-drift.py"
SECTION = REPO / "verify" / "50-section-0-recover.sh"
EXPECTED = {"opencode2": "2.5.1", "gentle-ai": "5.3.0"}


def write_config(path, key, entries):
    path.write_text(json.dumps({key: entries}), encoding="utf-8")


def stub_binary(path, body):
    path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
    path.chmod(0o755)


class DriftChecker(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.source = self.root / "source.json"
        self.live = self.root / "live.json"
        self.expected = self.root / "expected.json"
        self.cache = self.root / "cache.bin"
        self.cache.write_bytes(b"untouched cache")
        self.expected.write_text(json.dumps(EXPECTED), encoding="utf-8")
        self.oc = self.root / "opencode2"
        self.ga = self.root / "gentle-ai"
        stub_binary(self.oc, 'echo "opencode2 2.5.1"')
        stub_binary(self.ga, 'echo "gentle-ai 5.3.0"')
        write_config(self.source, "plugin", ["@scope/pkg@1.2.3"])
        write_config(self.live, "plugins", ["@scope/pkg@~1.2.3"])

    def run_checker(self, **overrides):
        args = {"source": self.source, "live": self.live, "expected": self.expected,
                "opencode": self.oc, "gentle_ai": self.ga}
        args.update(overrides)
        cmd = [sys.executable, "-B", str(CHECKER)]
        for flag, value in (("--source", args["source"]), ("--live", args["live"]),
                            ("--expected", args["expected"]), ("--opencode", args["opencode"]),
                            ("--gentle-ai", args["gentle_ai"])):
            cmd += [flag, str(value)]
        out = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30)
        return out.returncode, out.stdout + out.stderr

    def test_clean_scoped_range_and_exact_with_both_core_lines(self):
        rc, out = self.run_checker()
        self.assertEqual(rc, 0, out)
        self.assertIn("npm @scope/pkg: source 1.2.3, live 1.2.3: clean", out)
        self.assertIn("opencode2: expected 2.5.1, observed 2.5.1: clean", out)
        self.assertIn("gentle-ai: expected 5.3.0, observed 5.3.0: clean", out)
        self.assertIn("result: clean (0 drift, 0 unavailable)", out)
        write_config(self.live, "plugins", [{"package": "@scope/pkg@1.2.3"}])
        rc, out = self.run_checker()
        self.assertEqual(rc, 0, out)
        self.assertIn("npm @scope/pkg: source 1.2.3, live 1.2.3: clean", out)

    def test_live_range_bump_drifts_and_core_stays_clean(self):
        write_config(self.live, "plugins", ["@scope/pkg@~1.2.4"])
        rc, out = self.run_checker()
        self.assertEqual(rc, 1, out)
        self.assertIn("npm @scope/pkg: source 1.2.3, live 1.2.4: drift", out)
        self.assertIn("opencode2: expected 2.5.1, observed 2.5.1: clean", out)
        self.assertIn("result: drift (1 drift, 0 unavailable)", out)

    def test_each_changed_core_names_component_and_both_versions(self):
        stub_binary(self.oc, 'echo "opencode2 2.5.2"')
        rc, out = self.run_checker()
        self.assertEqual(rc, 1, out)
        self.assertIn("opencode2: expected 2.5.1, observed 2.5.2: drift", out)
        stub_binary(self.oc, 'echo "opencode2 2.5.1"')
        stub_binary(self.ga, 'echo "gentle-ai 5.3.1"')
        rc, out = self.run_checker()
        self.assertEqual(rc, 1, out)
        self.assertIn("gentle-ai: expected 5.3.0, observed 5.3.1: drift", out)

    def test_missing_and_unexpected_omit_local_refs_and_known_drops(self):
        write_config(self.source, "plugin", [
            "@scope/kept@1.0.0", "@scope/gone@2.0.0", "file:///tmp/fork.ts",
            "file:///tmp/opencode-plugin-auto-update-local/index.js", "opencode-usage-total@0.3.0",
        ])
        write_config(self.live, "plugins", ["@scope/kept@1.0.0", "@scope/new@3.0.0"])
        rc, out = self.run_checker()
        self.assertEqual(rc, 1, out)
        self.assertIn("npm @scope/gone: source 2.0.0, live missing: drift", out)
        self.assertIn("npm @scope/new: source missing, live 3.0.0: drift", out)
        for skipped in ("file:", "opencode-usage-total", "auto-update"):
            self.assertNotIn(skipped, out)

    def test_invalid_duplicate_and_failed_binary_name_unavailable_input(self):
        self.source.write_text("{not json", encoding="utf-8")
        rc, out = self.run_checker()
        self.assertEqual(rc, 2, out)
        self.assertIn("config source: unavailable", out)
        self.assertIn("opencode2: expected 2.5.1, observed 2.5.1: clean", out)
        write_config(self.source, "plugin", ["@scope/pkg@1.2.3", "@scope/pkg@1.2.4"])
        rc, out = self.run_checker()
        self.assertEqual(rc, 2, out)
        self.assertIn("config source: unavailable (duplicate package name: @scope/pkg)", out)
        write_config(self.source, "plugin", ["@scope/pkg@1.2.3"])
        stub_binary(self.oc, "exit 3")
        rc, out = self.run_checker()
        self.assertEqual(rc, 2, out)
        self.assertIn("opencode2: expected 2.5.1, observed unavailable", out)
        self.assertIn("gentle-ai: expected 5.3.0, observed 5.3.0: clean", out)

    def test_unsupported_live_range_is_unreadable(self):
        write_config(self.live, "plugins", ["@scope/pkg@^1.2.3"])
        rc, out = self.run_checker()
        self.assertEqual(rc, 2, out)
        self.assertIn("npm @scope/pkg: unreadable (unsupported version '^1.2.3')", out)

    def test_derive_produced_exact_aft_pin_is_clean_against_exact_live(self):
        spec = importlib.util.spec_from_file_location("derive_v2_config", REPO / "scripts" / "derive-v2-config.py")
        derive = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(derive)
        live_plugins, _ = derive.derive_plugins(["@cortexkit/aft-opencode@0.66.0"])
        self.assertEqual(live_plugins, ["@cortexkit/aft-opencode@0.66.0"])
        write_config(self.source, "plugin", ["@cortexkit/aft-opencode@0.66.0"])
        write_config(self.live, "plugins", live_plugins)
        rc, out = self.run_checker()
        self.assertEqual(rc, 0, out)
        self.assertIn("@cortexkit/aft-opencode: source 0.66.0, live 0.66.0: clean", out)

    def test_checker_writes_nothing(self):
        watched = (self.source, self.live, self.expected, self.cache)
        before = {path: path.read_bytes() for path in watched}
        self.run_checker()
        drift_live = self.root / "drift-live.json"
        write_config(drift_live, "plugins", ["@scope/pkg@~1.2.4"])
        self.run_checker(live=drift_live)
        for path in watched:
            self.assertEqual(path.read_bytes(), before[path], path)


def section_block():
    text = SECTION.read_text(encoding="utf-8")
    start = text.index("# --- 0. V2 generated config root drift check ---")
    return text[start:text.index("# Muse and pre-V4.1 DeepSeek models are retired", start)]


def run_section(config_result, recovery_only=0):
    root = Path(tempfile.mkdtemp())
    try:
        checkers = root / "modules" / "checkers"
        checkers.mkdir(parents=True)
        (checkers / "v2-config-check.py").write_text(f"print({config_result!r})\n")
        (checkers / "v2-version-drift.py").write_text(
            'print("npm x: source 1.0.0, live 2.0.0: drift")\n'
            'print("opencode2: expected 2.5.1, observed 2.5.2: drift")\n'
            "raise SystemExit(1)\n")
        (root / "config").mkdir()
        script = ("FAIL=0\n"
                  'fail() { FAIL=1; echo "FAIL: $*"; }\n'
                  'check_plugin_loads() { echo "stub load: $*"; }\n'
                  f"RECOVERY_ONLY={recovery_only}\nOC_MAJOR=2\n"
                  f'VERIFY_MODULE_DIR="{root / "modules"}"\n'
                  f'WORKSPACE="{REPO}"\nV2_SANDBOX_REPO="{root}"\nV2_CONFIG_ROOT="{root / "config"}"\n'
                  + section_block()
                  + '\nprintf "FATAL=%s\\n" "$FAIL"\nexit "$FAIL"\n')
        out = subprocess.run(["bash", "-c", script], capture_output=True, text=True,
                             stdin=subprocess.DEVNULL, timeout=30)
        return out.returncode, out.stdout + out.stderr
    finally:
        shutil.rmtree(root, ignore_errors=True)


class SectionAdvisory(unittest.TestCase):
    def test_advisory_prints_with_clean_and_failing_existing_check(self):
        rc, out = run_section("clean\tstub config root")
        self.assertEqual(rc, 0, out)
        self.assertIn("FATAL=0", out)
        self.assertIn("advisory: npm x: source 1.0.0, live 2.0.0: drift", out)
        self.assertIn("advisory: opencode2: expected 2.5.1, observed 2.5.2: drift", out)
        self.assertNotIn("!! advisory", out)
        rc, out = run_section("error\tstub config drift")
        self.assertEqual(rc, 1, out)
        self.assertIn("FATAL=1", out)
        self.assertIn("advisory: npm x: source 1.0.0, live 2.0.0: drift", out)

    def test_recovery_only_prints_no_advisory(self):
        rc, out = run_section("clean\tstub config root", recovery_only=1)
        self.assertEqual(rc, 0, out)
        self.assertNotIn("advisory:", out)


if __name__ == "__main__":
    unittest.main()
