"""Q184 S2 U1: workflow-health-check.ts is V2-only, and the entry it hashes is the main checkout verifier.

The absence tests are RED on the base tree (the V1 `server` entry still exists there) and GREEN on U1.
HealthCheckNotices and VerifierLaunch were folded in from test_health_check_dual_mode.py in U2a.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PLUGIN = REPO / "global-config" / "plugins" / "workflow-health-check.ts"

RUNNER = """
const mod = await import(%s)
const plugin = mod.default
const hooks = {}
let disposed = 0
const out = { id: plugin.id, hasSetup: typeof plugin.setup, hasServer: typeof plugin.server,
  namedFunctionExports: Object.entries(mod).filter(([k, v]) => typeof v === "function").map(([k]) => k) }
const ctx = { session: { hook: async (name, cb) => { hooks[name] = cb; return { dispose: async () => { disposed++ } } } } }
const cleanup = await plugin.setup(ctx)
const event = { system: [{ type: "text", text: "base" }] }
hooks.context(event)
out.system = event.system
out.registered = Object.keys(hooks)
await cleanup()
out.disposed = disposed
console.log(JSON.stringify(out))
"""
V1_ENTRY = re.compile(r"(?m)^\s*server:\s|async function serverV1")


MAIN_ENTRY = Path("/home/james/ai-workspace/workflow_optimisation-main/verify-workflow.sh")


def is_main_entry(path) -> bool:
    return Path(path) == MAIN_ENTRY


def run(health=None, path=PLUGIN):
    env = {**os.environ, "WORKFLOW_HEALTH_CHECK_PROBE": "1"}
    if health is not None:
        env["WORKFLOW_HEALTH_CHECK_TEST_HEALTH"] = json.dumps(health)
    out = subprocess.run(["bun", "-e", RUNNER % json.dumps(str(path))], env=env, cwd=str(REPO), capture_output=True,
                         text=True, stdin=subprocess.DEVNULL, timeout=60)
    return out.returncode, (json.loads(out.stdout.strip().splitlines()[-1]) if out.returncode == 0 else out.stderr)


def v2_only(r):
    return (r["id"], r["hasSetup"], r["hasServer"]) == ("workflow-health-check", "function", "undefined")


@unittest.skipUnless(shutil.which("bun"), "bun is required to execute the plugin")
class HealthCheckV2Only(unittest.TestCase):
    def test_the_default_export_is_a_v2_setup_object_with_no_server_entry(self):
        rc, r = run()
        self.assertEqual(rc, 0, r)
        self.assertTrue(v2_only(r), r)
        # Positive control: the same runner and predicate reject the real plugin once a `server` entry is added.
        with tempfile.TemporaryDirectory() as d:
            mutant = Path(d) / "mutant.ts"
            mutant.write_text(f"import p from {json.dumps(str(PLUGIN))}\nexport default {{ ...p, server: async () => ({{}}) }}\n")
            rc, m = run(path=mutant)
        self.assertEqual(rc, 0, m)
        self.assertFalse(v2_only(m), m)
        self.assertEqual(r["namedFunctionExports"], [])
        self.assertEqual((r["registered"], r["disposed"]), (["context"], 1))

    def test_the_v1_server_entry_is_gone_from_the_source(self):
        source = PLUGIN.read_text(encoding="utf-8")
        self.assertIsNone(V1_ENTRY.search(source))
        # Positive control: the same predicate finds a V1 entry once it is put back into the real source.
        mutant = source.replace("  setup: setupV2,", "  setup: setupV2,\n  server: serverV1,", 1)
        self.assertNotEqual(mutant, source)
        self.assertIsNotNone(V1_ENTRY.search(mutant))
        self.assertIn("async function setupV2", source)

    def test_the_hashed_entry_is_the_main_checkout_verifier(self):
        source = PLUGIN.read_text(encoding="utf-8")
        match = re.search(r'(?m)^const VERIFY_SCRIPT = "([^"]+)"', source)
        self.assertIsNotNone(match, "VERIFY_SCRIPT must stay a single-line const string")
        entry = Path(match.group(1))
        self.assertTrue(entry.is_absolute(), entry)
        self.assertNotIn("worktrees", entry.parts, "the plugin must hash the main checkout entry, not a worktree copy")
        self.assertFalse(is_main_entry("/home/james/ai-workspace/workflow_optimisation/verify-workflow.sh"))
        # A copy in another directory with the same directory name is not the main checkout entry.
        self.assertFalse(is_main_entry("/tmp/workflow_optimisation-main/verify-workflow.sh"))
        self.assertTrue(is_main_entry("/home/james/ai-workspace/workflow_optimisation-main/verify-workflow.sh"))
        self.assertTrue(is_main_entry(entry), entry)

    def test_the_pin_is_the_pin_verifier_manifest_records_and_checks(self):
        import contextlib
        import io
        import sys
        sys.path.insert(0, str(REPO / "scripts"))
        import verifier_manifest
        source = PLUGIN.read_text(encoding="utf-8")
        pin = re.search(r'(?m)^const VERIFY_SCRIPT_SHA256 = "([0-9a-f]{64})";', source).group(1)
        branch_entry = REPO / "verify-workflow.sh"
        self.assertEqual(pin, verifier_manifest.PIN.search(source).group(0).split('"')[1])
        self.assertEqual(pin, hashlib.sha256(branch_entry.read_bytes()).hexdigest())
        self.assertEqual(verifier_manifest.current_block(branch_entry.read_text(encoding="utf-8")).group(1),
                         verifier_manifest.render(REPO / "verify"), "the manifest the pin binds must be current")

        def check(root):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return verifier_manifest.main(["check", "--root", str(root)])

        self.assertEqual(check(REPO), 0)
        # Positive control: the same check rejects a copy whose source pin differs from the recorded one.
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            shutil.copytree(REPO / "verify", root / "verify", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            shutil.copy2(branch_entry, root / "verify-workflow.sh")
            (root / "global-config/plugins").mkdir(parents=True)
            (root / "global-config/plugins/workflow-health-check.ts").write_text(source.replace(pin, "0" * 64), encoding="utf-8")
            self.assertEqual(check(root), 1)


@unittest.skipUnless(shutil.which("bun"), "bun is required to execute the plugin")
class HealthCheckNotices(unittest.TestCase):
    """Folded in from test_health_check_dual_mode.py in U2a: setup injects the health notice text."""

    def system(self, health=None):
        rc, r = run(health)
        self.assertEqual(rc, 0, r)
        return r["system"]

    def test_clean_state_injects_nothing(self):
        self.assertEqual(self.system({"state": "clean", "tail": ""}), [{"type": "text", "text": "base"}])

    def test_no_state_injects_nothing(self):
        self.assertEqual(self.system(), [{"type": "text", "text": "base"}])

    def test_failed_notice_text(self):
        notice = self.system({"state": "failed", "tail": "boom line"})[1]["text"]
        self.assertIn("## Workflow health check FAILED", notice)
        self.assertIn("boom line", notice)
        self.assertIn("verify-workflow.sh", notice)

    def test_repaired_notice_text(self):
        notice = self.system({"state": "repaired", "tail": "fixed it"})[1]["text"]
        self.assertIn("## Workflow health check SELF-REPAIRED", notice)
        self.assertIn("recommend restarting OpenCode", notice)

    def test_probe_guard_text_is_still_present_for_the_verifier(self):
        self.assertIn("WORKFLOW_HEALTH_CHECK_PROBE", PLUGIN.read_text(encoding="utf-8"))


LAUNCH_RUNNER = """
const mod = await import(%s)
const plugin = mod.default
await plugin.setup({ session: { hook: async () => ({ dispose: async () => {} }) } })
await new Promise((resolve) => setTimeout(resolve, 1500))
""" % json.dumps(str(PLUGIN))


def launched(extra_env=None):
    """True if starting the plugin launched the verifier. The verifier's first step is `sha256sum`, so a
    fake one on PATH that leaves a marker shows the launch without running the real verifier."""
    import os
    import stat
    import tempfile
    work = Path(tempfile.mkdtemp())
    shim = work / "bin"
    shim.mkdir()
    marker = work / "launched"
    tool = shim / "sha256sum"
    tool.write_text(f"#!/bin/sh\necho launched > {marker}\necho 0000 $2\n")
    tool.chmod(tool.stat().st_mode | stat.S_IEXEC)
    env = {**os.environ, "PATH": f"{shim}:{os.environ['PATH']}", **(extra_env or {})}
    env.pop("WORKFLOW_HEALTH_CHECK_PROBE", None)
    env.pop("RUN_ENTRY", None)
    out = subprocess.run(["bun", "-e", LAUNCH_RUNNER], env=env, cwd=str(REPO), capture_output=True, text=True,
                         stdin=subprocess.DEVNULL, timeout=60)
    assert out.returncode == 0, out.stderr
    return marker.exists()


@unittest.skipUnless(shutil.which("bun"), "bun is required to execute the plugin")
class VerifierLaunch(unittest.TestCase):
    """The V2 setup entry keeps the opt-in gate: the verifier run is still not launched by a plain V2 start."""

    def test_setup_does_not_launch_the_verifier_by_default(self):
        self.assertFalse(launched())

    def test_setup_launches_it_only_when_explicitly_opted_in(self):
        self.assertTrue(launched({"WORKFLOW_HEALTH_CHECK_V2": "1"}))


if __name__ == "__main__":
    unittest.main()
