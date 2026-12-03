"""workflow-health-check.ts is V2-only since Q184 S2 (the file keeps its historical name).

The V1 `server` entry is gone; `setup` registers the context hook and injects the same notice text."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PLUGIN = REPO / "global-config" / "plugins" / "workflow-health-check.ts"

RUNNER = """
const mod = await import(%s)
const plugin = mod.default
const out = { id: plugin.id, hasSetup: typeof plugin.setup, hasServer: typeof plugin.server,
  namedFunctionExports: Object.entries(mod).filter(([k, v]) => typeof v === "function").map(([k]) => k) }
const hooks = {}
let disposed = 0
const ctx = { session: { hook: async (name, cb) => { hooks[name] = cb; return { dispose: async () => { disposed++ } } } } }
const cleanup = await plugin.setup(ctx)
const v2 = { system: [{ type: "text", text: "base" }] }
hooks.context(v2)
out.v2System = v2.system
out.registered = Object.keys(hooks)
await cleanup()
out.disposed = disposed
console.log(JSON.stringify(out))
""" % json.dumps(str(PLUGIN))


def run(health=None):
    import os
    env = {**os.environ, "WORKFLOW_HEALTH_CHECK_PROBE": "1"}
    if health is not None:
        env["WORKFLOW_HEALTH_CHECK_TEST_HEALTH"] = json.dumps(health)
    out = subprocess.run(["bun", "-e", RUNNER], env=env, cwd=str(REPO), capture_output=True, text=True,
                         stdin=subprocess.DEVNULL, timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


@unittest.skipUnless(shutil.which("bun"), "bun is required to execute the plugin")
class HealthCheckDualMode(unittest.TestCase):
    def test_shape_is_a_plain_v2_object_with_no_v1_entry_and_no_function_exports(self):
        r = run()
        self.assertEqual((r["id"], r["hasSetup"], r["hasServer"]), ("workflow-health-check", "function", "undefined"))
        self.assertEqual(r["namedFunctionExports"], [])

    def test_clean_state_injects_nothing(self):
        r = run({"state": "clean", "tail": ""})
        self.assertEqual(r["v2System"], [{"type": "text", "text": "base"}])

    def test_no_state_injects_nothing(self):
        r = run()
        self.assertEqual(r["v2System"], [{"type": "text", "text": "base"}])

    def test_failed_notice_text(self):
        r = run({"state": "failed", "tail": "boom line"})
        notice = r["v2System"][1]["text"]
        self.assertIn("## Workflow health check FAILED", notice)
        self.assertIn("boom line", notice)
        self.assertIn("verify-workflow.sh", notice)

    def test_repaired_notice_text(self):
        r = run({"state": "repaired", "tail": "fixed it"})
        notice = r["v2System"][1]["text"]
        self.assertIn("## Workflow health check SELF-REPAIRED", notice)
        self.assertIn("recommend restarting OpenCode", notice)

    def test_setup_registers_the_context_hook_and_cleanup_disposes_it(self):
        r = run({"state": "clean", "tail": ""})
        self.assertEqual(r["registered"], ["context"])
        self.assertEqual(r["disposed"], 1)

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
