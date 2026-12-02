"""Q44 unit 3: global-config/cli.json is mirrored before the first V2 TUI start, and the plugin-cache prune
and its health approval know about it.

V2 migrates only tui.json to cli.json on first TUI start, which would copy V1-only plugins across; a
mirrored cli.json (owned by this repo) prevents that. cli.json uses the key `plugins` (V1 files use `plugin`).

Q184 S1a U4 deletes verify/checkers/recover-cli-config.py with the V1 recovery body it served, so the
Recovery and RealSource test classes and their `recover()` helper are deleted too. V2's config root is
checked read-only by v2-config-check.py."""
import hashlib
import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PRUNE = REPO / "prune-opencode-plugin-cache.py"


class Wiring(unittest.TestCase):
    def test_env_defines_the_cli_config_paths(self):
        text = (REPO / "verify" / "10-env.sh").read_text()
        self.assertIn("CLI_CONFIG_FILE=", text)
        self.assertIn("global-config/cli.json", text)

    def test_the_v1_cli_recovery_checker_is_gone(self):
        # Control: the same scan finds V2's read-only config checker, so an absent V1 one is a deletion, not a bad scan.
        self.assertFalse((REPO / "verify" / "checkers" / "recover-cli-config.py").exists())
        self.assertTrue((REPO / "verify" / "checkers" / "v2-config-check.py").exists())


def load_prune():
    spec = importlib.util.spec_from_file_location("prune_mod", PRUNE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Prune(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "opencode.json").write_text(json.dumps({"plugin": ["a@1.0.0"]}))

    def test_cli_json_plugins_are_protected_from_pruning(self):
        (self.tmp / "cli.json").write_text(json.dumps({"plugins": ["b@2.0.0"]}))
        ids, versions, refs, digests = load_prune().configured_plugins(self.tmp)
        self.assertEqual(ids, {"a", "b"})
        self.assertEqual(versions["b"], {"2.0.0"})
        self.assertIn("b@2.0.0", refs)
        self.assertIn("cli.json", digests)

    def test_without_cli_json_nothing_changes(self):
        ids, _, refs, digests = load_prune().configured_plugins(self.tmp)
        self.assertEqual((ids, refs, sorted(digests)), ({"a"}, ["a@1.0.0"], ["opencode.json"]))

    def test_cli_json_counts_for_the_running_config_mtime(self):
        (self.tmp / "cli.json").write_text("{}")
        os.utime(self.tmp / "opencode.json", (1000, 1000))
        os.utime(self.tmp / "cli.json", (5000, 5000))
        self.assertEqual(load_prune().config_mtime(self.tmp), 5000)


class Approval(unittest.TestCase):
    def approve(self, with_cli):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "opencode.json").write_text(json.dumps({"plugin": ["a@1.0.0"]}))
        (tmp / "tui.json").write_text(json.dumps({"plugin": []}))
        if with_cli:
            (tmp / "cli.json").write_text(json.dumps({"plugins": ["b@2.0.0"]}))
        script = f'source "{REPO}/verify/30-recover-config.sh"\nwrite_cache_prune_approval\n'
        env = {**os.environ, "CACHE_PRUNE_APPROVAL": str(tmp / "approval.json"),
               "OPENCODE_CONFIG_FILE": str(tmp / "opencode.json"), "TUI_CONFIG_FILE": str(tmp / "tui.json"),
               "CLI_CONFIG_FILE": str(tmp / "cli.json")}
        r = subprocess.run(["bash", "-c", script, str(REPO / "verify-workflow.sh")], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads((tmp / "approval.json").read_text()), tmp

    def test_present_cli_json_is_in_the_approval(self):
        approval, tmp = self.approve(True)
        self.assertEqual(approval["config_sha256"]["cli.json"], hashlib.sha256((tmp / "cli.json").read_bytes()).hexdigest())
        self.assertIn("b@2.0.0", approval["plugin_references"])

    def test_absent_cli_json_leaves_the_approval_as_before(self):
        approval, _ = self.approve(False)
        self.assertEqual(sorted(approval["config_sha256"]), ["opencode.json", "tui.json"])


if __name__ == "__main__":
    unittest.main()
