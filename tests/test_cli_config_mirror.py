"""Q44 unit 3: cli.json is mirrored before the first V2 start; V1's tui.json is retired.

The prune and the health approval both use the V2 `plugins` key for opencode.json and
cli.json. The approval writer takes exactly three positional paths plus $0 (verifier).
The harness sources the real 10-env.sh and 21-opencode-major.sh so the four config
variables are derived, never pre-set.
"""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PRUNE = REPO / "prune-opencode-plugin-cache.py"
DISABLED_NOTE = "V2_PACKAGE_PRUNING_DISABLED"
CANONICAL_APPROVAL = "/home/james/ai-workspace/workflow_optimisation/.atl/opencode-cache-prune-approval.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_prune():
    spec = importlib.util.spec_from_file_location("prune_mod", PRUNE)
    mod = importlib.util.module_from_spec(spec)
    # Python 3.13 dataclasses resolve their module through sys.modules.
    sys.modules["prune_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


class Wiring(unittest.TestCase):
    def test_env_defines_the_cli_config_paths(self):
        text = (REPO / "verify" / "10-env.sh").read_text()
        self.assertIn("CLI_CONFIG_FILE=", text)
        self.assertIn("global-config/cli.json", text)
        self.assertIn("RUNTIME_CONFIG_DIR=", text)
        self.assertIn('RUNTIME_CLI_CONFIG_FILE="$RUNTIME_CONFIG_DIR/cli.json"', text)
        for gone in ("TUI_CONFIG_FILE", "TUI_CONFIG_SOURCE"):
            self.assertNotIn(gone, text, gone)

    def test_the_v1_cli_recovery_checker_is_gone(self):
        # Control: the same scan finds V2's read-only config checker, so an absent V1 one is a deletion, not a bad scan.
        self.assertFalse((REPO / "verify" / "checkers" / "recover-cli-config.py").exists())
        self.assertTrue((REPO / "verify" / "checkers" / "v2-config-check.py").exists())

    def test_v2_defaults_in_the_prune_match_the_environment_module(self):
        prune = PRUNE.read_text()
        env = (REPO / "verify" / "10-env.sh").read_text()
        self.assertIn('".local" / "share" / "opencode-v2" / "config" / "opencode"', prune)
        self.assertIn('".local" / "share" / "opencode-v2" / "cache" / "opencode" / "npm"', prune)
        self.assertIn('"workflow_optimisation" / ".atl" / "opencode-cache-prune-approval.json"',
                      " ".join(prune.split()))
        self.assertIn('${OPENCODE_V2_RELAY_HOME:-$HOME}/ai-workspace/workflow_optimisation/.atl/opencode-cache-prune-approval.json', env)

    def test_summary_executes_only_the_runtime_v2_call(self):
        summary = (REPO / "verify" / "62-section-11-summary.sh").read_text()
        self.assertIn('write_cache_prune_approval "$CACHE_PRUNE_APPROVAL" "$RUNTIME_CONFIG_FILE" "$RUNTIME_CLI_CONFIG_FILE"', summary)
        # The retired V1 call must be absent from the WHOLE file, comment or not.
        self.assertNotIn('write_cache_prune_approval "$CACHE_PRUNE_APPROVAL" "$OPENCODE_CONFIG_FILE"', summary)

    def test_runtime_config_file_is_the_v2_root_in_the_major_module(self):
        major = (REPO / "verify" / "21-opencode-major.sh").read_text()
        self.assertIn('RUNTIME_CONFIG_FILE="${WORKFLOW_VERIFY_RUNTIME_CONFIG_FILE:-$V2_CONFIG_ROOT/opencode.json}"', major)

    def test_approval_path_triangle_agrees_after_home_substitution(self):
        env = (REPO / "verify" / "10-env.sh").read_text()
        prune = PRUNE.read_text()
        path_unit = (REPO / "systemd" / "opencode-cache-prune.path").read_text()
        service_unit = (REPO / "systemd" / "opencode-cache-prune.service").read_text()
        env_line = next(line for line in env.splitlines()
                        if "CACHE_PRUNE_APPROVAL=" in line and "WORKFLOW_VERIFY_CACHE_PRUNE_APPROVAL" in line)
        suffix = env_line.split("${OPENCODE_V2_RELAY_HOME:-$HOME}", 1)[1].split('}"', 1)[0]
        env_path = "/home/james" + suffix
        self.assertIn('"workflow_optimisation" / ".atl" / "opencode-cache-prune-approval.json"',
                      " ".join(prune.split()))
        prune_path = "/home/james/ai-workspace/workflow_optimisation/.atl/opencode-cache-prune-approval.json"
        matched = re.search(r"PathChanged=%h(/[^\s]+)", path_unit)
        self.assertIsNotNone(matched)
        systemd_path = "/home/james" + matched.group(1)
        self.assertEqual((env_path, prune_path, systemd_path),
                         (CANONICAL_APPROVAL, CANONICAL_APPROVAL, CANONICAL_APPROVAL))
        self.assertIn("/home/james/ai-workspace/workflow_optimisation-main/prune-opencode-plugin-cache.py",
                      service_unit)

    def test_approval_directory_is_writable_in_the_secure_v2_profile(self):
        # The health-check plugin runs the verifier inside the secure V2 sandbox,
        # so the approval write must land in a directory that profile allows.
        profile = Path("/home/james/agent-sandbox-integration/nono/profile/opencode-v2-secure.json")
        if not profile.exists():
            self.skipTest("secure V2 profile is not on this host")
        allow = json.loads(profile.read_text(encoding="utf-8"))["filesystem"]["allow"]
        granted = {entry.replace("$HOME", "/home/james") for entry in allow}
        approval_dir = str(Path(CANONICAL_APPROVAL).parent)
        self.assertIn(approval_dir, granted)
        control = "/home/james/ai-workspace/workflow_optimisation-main/.atl"
        self.assertNotIn(control, granted, "control: the main checkout .atl is not granted")

    def test_allowed_units_and_exact_component_cgroup_match(self):
        prune = PRUNE.read_text()
        self.assertIn('{"secure-opencode-v2.service", "ai-proxy.service"}', prune)
        self.assertIn("start-secure-opencode-v2", prune)
        self.assertNotIn('f"/{unit}" in cgroup', prune)
        self.assertIn('def cgroup_matching_units', prune)
        self.assertNotIn('rstrip("/")', prune)

    def test_cgroup_match_requires_a_whole_component(self):
        mod = load_prune()
        units = {"secure-opencode-v2.service", "ai-proxy.service"}
        match = mod.cgroup_matching_units
        self.assertEqual(match("0::/user.slice/secure-opencode-v2.service", units),
                         ["secure-opencode-v2.service"])
        # Exact component only: .d/.bak suffixes and trailing-slash directories are NOT the unit.
        for cgroup in ("0::/x/secure-opencode-v2.service.d",
                       "0::/x/secure-opencode-v2.service.bak",
                       "0::/x/secure-opencode-v2.service/",
                       "0::/x/evil.service/secure-opencode-v2.service/",
                       "0::/x/evil.service/secure-opencode-v2.service/y",
                       "0::/x/myopencode.service"):
            self.assertEqual(match(cgroup, units), [], cgroup)
        # Positive control: per-line parsing must find an allowed unit on a later,
        # newline-terminated line, not just on the first line.
        multiline = ("9:cpu:/init.scope\n"
                     "0::/user.slice/ai-proxy.service\n"
                     "12:pids:/user.slice/secure-opencode-v2.service\n")
        self.assertEqual(match(multiline, units),
                         ["ai-proxy.service", "secure-opencode-v2.service"])

    def test_strict_config_root_applies_only_to_the_v2_unit(self):
        prune = PRUNE.read_text()
        self.assertIn('if unit == "secure-opencode-v2.service" and runtime_config_dir != config_dir', prune)
        self.assertNotIn('if unit == "ai-proxy.service" and runtime_config_dir != config_dir', prune)

    def test_package_pruning_disabled_note_is_not_a_delete_gate(self):
        prune = PRUNE.read_text()
        self.assertIn(DISABLED_NOTE, prune)
        self.assertIn("V2_PACKAGE_PRUNING_ENABLED = False", prune)
        self.assertIn("if V2_PACKAGE_PRUNING_DISABLED:", prune)
        for line in prune.splitlines():
            if "rmtree" in line or "unlink" in line or "path.unlink" in line:
                self.assertNotIn("V2_PACKAGE_PRUNING", line, line)

    def test_no_v1_tokens_remain_in_the_prune(self):
        prune = PRUNE.read_text()
        self.assertIn("opencode.json", prune)  # positive control: the scan reads the real source
        for token in ("tui.json", "TUI", "OpenCode/TUI"):
            self.assertNotIn(token, prune, token)

    def test_verifier_header_comment_has_no_v1_wording(self):
        header = "\n".join((REPO / "verify-workflow.sh").read_text().splitlines()[:77])
        self.assertIn("# BEGIN VERIFY_MODULES", "".join((REPO / "verify-workflow.sh").read_text().splitlines()[:100]))
        self.assertNotIn("tui.json", header)
        self.assertNotIn("TUI", header)


class Prune(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "opencode.json").write_text(json.dumps({"plugins": ["a@1.0.0"]}))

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

    def test_tui_json_is_ignored_even_when_present(self):
        (self.tmp / "tui.json").write_text(json.dumps({"plugin": ["legacy@9.9.9"]}))
        ids, _, refs, digests = load_prune().configured_plugins(self.tmp)
        self.assertEqual((ids, refs, sorted(digests)), ({"a"}, ["a@1.0.0"], ["opencode.json"]))

    def test_cli_json_counts_for_the_running_config_mtime(self):
        (self.tmp / "cli.json").write_text("{}")
        os.utime(self.tmp / "opencode.json", (1000, 1000))
        os.utime(self.tmp / "cli.json", (5000, 5000))
        self.assertEqual(load_prune().config_mtime(self.tmp), 5000)


class Approval(unittest.TestCase):
    """Real 10-env.sh + 21-opencode-major.sh derive the paths; no variable is pre-set."""

    def fixture(self, with_cli):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        host_home = tmp / "host-home"
        sandbox_home = tmp / "sandbox-home"
        legacy = host_home / ".config" / "opencode"
        legacy.mkdir(parents=True)
        (legacy / "opencode.json").write_text(json.dumps({"plugin": ["v1-only@1.0.0"]}))
        decoy = sandbox_home / ".config" / "opencode"
        decoy.mkdir(parents=True)
        (decoy / "opencode.json").write_text(json.dumps({"plugin": ["sandbox-decoy@1.0.0"]}))
        runtime = tmp / "v2-root" / "config" / "opencode"
        runtime.mkdir(parents=True)
        (runtime / "opencode.json").write_text(json.dumps({"plugins": ["a@1.0.0"]}))
        if with_cli:
            (runtime / "cli.json").write_text(json.dumps({"plugins": ["b@2.0.0"]}))
        v2_base = tmp / "v2-base"
        binary = v2_base / "prefix" / "node_modules" / ".bin" / "opencode"
        binary.parent.mkdir(parents=True)
        binary.write_text('#!/usr/bin/env bash\nprintf "opencode v2.2.0\\n"\n')
        binary.chmod(0o755)
        return {"tmp": tmp, "host_home": host_home, "sandbox_home": sandbox_home,
                "legacy": legacy, "runtime": runtime, "v2_base": v2_base, "decoy": decoy}

    def issue(self, fx, relay_home=None):
        relay = relay_home or fx["sandbox_home"]
        script = (
            'source "%s/verify/10-env.sh"\n'
            'source "%s/verify/21-opencode-major.sh"\n'
            'printf "RESOLVED|%%s|%%s|%%s|%%s|%%s\\n" "$RUNTIME_CONFIG_FILE" '
            '"$RUNTIME_CLI_CONFIG_FILE" "$OPENCODE_CONFIG_FILE" "$CLI_CONFIG_FILE" "$CACHE_PRUNE_APPROVAL"\n'
            'source "%s/verify/30-recover-config.sh"\n'
            'FAIL=0\nSKIPPED_MESSAGES=()\nAUTO_REPAIRED=0\n'
            'fail() { echo "FAIL:$*"; }\n'
            'source "%s/verify/62-section-11-summary.sh"\n'
        ) % (REPO, REPO, REPO, REPO)
        env = {k: v for k, v in os.environ.items() if not k.startswith("WORKFLOW_VERIFY_")}
        env.pop("OC_MAJOR", None)
        env.update({
            "HOME": str(fx["host_home"]),
            "OPENCODE_V2_RELAY_HOME": str(relay),
            "WORKFLOW_VERIFY_OPENCODE_CONFIG_DIR": str(fx["legacy"]),
            "WORKFLOW_VERIFY_V2_CONFIG_ROOT": str(fx["runtime"]),
            "WORKFLOW_VERIFY_V2_BASE_DIR": str(fx["v2_base"]),
            "WORKFLOW_VERIFY_OPENCODE_MAJOR": "2",
            "VERIFY_MODULE_DIR": str(REPO / "verify"),
        })
        result = subprocess.run(["bash", "-c", script, str(REPO / "verify-workflow.sh")],
                                capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ok: issued a config-bound cache-prune approval", result.stdout)
        resolved = next(line for line in result.stdout.splitlines() if line.startswith("RESOLVED|"))
        parts = resolved.split("|")
        self.assertEqual(len(parts), 6, resolved)
        return {"paths": parts[1:], "approval_path": Path(parts[5]), "relay": relay}

    def validate(self, fx, approval_path):
        mod = load_prune()
        _, _, references, digests = mod.configured_plugins(fx["runtime"])
        mod.validate_approval(approval_path, references, digests, 30)
        return references, digests

    def test_derived_paths_and_approval_bind_fake_v2_files(self):
        fx = self.fixture(True)
        issued = self.issue(fx)
        runtime_file, cli_file, legacy_file, legacy_cli, _approval_text = issued["paths"]
        approval_path = issued["approval_path"]
        self.assertEqual(runtime_file, str(fx["runtime"] / "opencode.json"))
        self.assertEqual(cli_file, str(fx["runtime"] / "cli.json"))
        self.assertEqual(legacy_file, str(fx["legacy"] / "opencode.json"))
        self.assertEqual(legacy_cli, str(fx["legacy"] / "cli.json"))
        self.assertTrue(str(approval_path).startswith(str(fx["sandbox_home"])))
        self.assertFalse(str(approval_path).startswith(str(fx["host_home"])))
        approval = json.loads(approval_path.read_text())
        expected = {"opencode.json": sha256(fx["runtime"] / "opencode.json"),
                    "cli.json": sha256(fx["runtime"] / "cli.json")}
        self.assertEqual(approval["config_sha256"], expected)
        self.assertNotIn(sha256(fx["legacy"] / "opencode.json"), approval["config_sha256"].values())
        self.assertNotIn(sha256(fx["decoy"] / "opencode.json"), approval["config_sha256"].values())
        refs, digests = self.validate(fx, approval_path)
        self.assertEqual((refs, sorted(digests)), (["a@1.0.0", "b@2.0.0"], ["cli.json", "opencode.json"]))

    def test_absent_cli_json_approval_is_readable_by_the_prune(self):
        fx = self.fixture(False)
        issued = self.issue(fx)
        approval = json.loads(issued["approval_path"].read_text())
        self.assertEqual(sorted(approval["config_sha256"]), ["opencode.json"])
        refs, digests = self.validate(fx, issued["approval_path"])
        self.assertEqual((refs, sorted(digests)), (["a@1.0.0"], ["opencode.json"]))

    def test_changed_config_bytes_with_same_refs_refuse(self):
        fx = self.fixture(True)
        issued = self.issue(fx)
        self.validate(fx, issued["approval_path"])
        (fx["runtime"] / "opencode.json").write_text(json.dumps({"plugins": ["a@1.0.0"], "note": "byte drift"}))
        mod = load_prune()
        _, _, after_refs, after_digests = mod.configured_plugins(fx["runtime"])
        self.assertEqual(after_refs, ["a@1.0.0", "b@2.0.0"])  # positive control: references did NOT change
        with self.assertRaises(mod.SafetyRefusal) as caught:
            mod.validate_approval(issued["approval_path"], after_refs, after_digests, 30)
        self.assertIn("configuration changed after health approval", str(caught.exception))

    def test_approval_path_follows_the_relay_home(self):
        fx = self.fixture(True)
        first = self.issue(fx)
        other = fx["tmp"] / "other-relay-home"
        second = self.issue(fx, relay_home=other)
        self.assertTrue(str(second["approval_path"]).startswith(str(other)))
        self.assertNotEqual(first["approval_path"], second["approval_path"])
        self.assertTrue(second["approval_path"].is_file())

    def test_writer_takes_three_positional_args_plus_verifier(self):
        text = (REPO / "verify" / "30-recover-config.sh").read_text()
        self.assertIn('python3 - "$1" "$2" "$3" "$0"', text)
        self.assertIn('Path(sys.argv[4]).resolve(strict=True)', text)
        self.assertIn('"plugins"', text)
        self.assertNotIn("TUI_CONFIG_FILE", text)


if __name__ == "__main__":
    unittest.main()
