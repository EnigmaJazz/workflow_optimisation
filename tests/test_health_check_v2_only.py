"""Q184 S2 U1: workflow-health-check.ts is V2-only, and the entry it hashes is the main checkout verifier.

The absence tests are RED on the base tree (the V1 `server` entry still exists there) and GREEN on U1.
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


def is_main_entry(path) -> bool:
    path = Path(path)
    return path.name == "verify-workflow.sh" and path.parent.name == "workflow_optimisation-main"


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
        self.assertTrue(is_main_entry("/home/james/ai-workspace/workflow_optimisation-main/verify-workflow.sh"))
        self.assertTrue(is_main_entry(entry), entry)

    def test_the_pin_is_the_pin_verifier_manifest_binds_in_this_branch(self):
        source = PLUGIN.read_text(encoding="utf-8")
        pin = re.search(r'(?m)^const VERIFY_SCRIPT_SHA256 = "([0-9a-f]{64})";', source).group(1)
        branch_entry = REPO / "verify-workflow.sh"
        self.assertEqual(pin, hashlib.sha256(branch_entry.read_bytes()).hexdigest())
        import sys
        sys.path.insert(0, str(REPO / "scripts"))
        import verifier_manifest
        self.assertEqual(pin, verifier_manifest.digest(branch_entry))


if __name__ == "__main__":
    unittest.main()
