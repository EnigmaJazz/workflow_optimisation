"""Q184 S2 U1: astra-sol-upgrade.ts is V2-only, and its setup registers `agent.transform`.

The absence tests are RED on the base tree (the V1 `server` config hook still exists there) and GREEN on U1.
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PLUGIN = REPO / "global-config" / "plugins" / "astra-sol-upgrade.ts"

RUNNER = """
const mod = await import(%s)
const plugin = mod.default
const out = { id: plugin.id, hasSetup: typeof plugin.setup, hasServer: typeof plugin.server,
  named: Object.entries(mod).filter(([k, v]) => typeof v === "function").map(([k]) => k), transform: false }
let disposed = 0, closed = 0, wake
const ctx = {
  agent: {
    transform: async () => { out.transform = true; return { dispose: async () => { disposed++ } } },
    list: async () => ({ data: [] }),
    reload: async () => {},
  },
  event: { subscribe: () => ({ [Symbol.asyncIterator]() { return {
    next: () => new Promise((resolve) => { wake = () => resolve({ done: true }) }),
    return: async () => { closed++; wake?.(); return { done: true } },
  } } }) },
}
const cleanup = await plugin.setup(ctx)
await cleanup()
out.disposed = disposed
out.closed = closed
console.log(JSON.stringify(out))
"""
V1_MARKERS = ("async function serverV1", "function addAliasesV1", "function taskPermission", "config: async (config")


def run(path=PLUGIN):
    out = subprocess.run(["bun", "-e", RUNNER % json.dumps(str(path))], cwd=str(REPO), capture_output=True, text=True,
                         stdin=subprocess.DEVNULL, timeout=60,
                         env={**os.environ, "WORKFLOW_HEALTH_CHECK_PROBE": "1"})
    return out.returncode, (json.loads(out.stdout.strip().splitlines()[-1]) if out.returncode == 0 else out.stderr)


def v2_only(r):
    return (r["id"], r["hasSetup"], r["hasServer"]) == ("astra-sol-upgrade", "function", "undefined")


@unittest.skipUnless(shutil.which("bun"), "bun is required to execute the plugin")
class AstraV2Only(unittest.TestCase):
    def test_the_default_export_is_v2_only_and_setup_registers_agent_transform(self):
        rc, r = run()
        self.assertEqual(rc, 0, r)
        self.assertTrue(v2_only(r), r)
        # Positive control: the same runner and predicate reject the real plugin once a `server` entry is added.
        with tempfile.TemporaryDirectory() as d:
            mutant = Path(d) / "mutant.ts"
            mutant.write_text(f"import p from {json.dumps(str(PLUGIN))}\nexport default {{ ...p, server: async () => ({{}}) }}\n")
            rc, m = run(mutant)
        self.assertEqual(rc, 0, m)
        self.assertFalse(v2_only(m), m)
        self.assertEqual(r["named"], [])
        self.assertTrue(r["transform"], "setup must register agent.transform, the hook the verifier stub counts")
        self.assertEqual((r["disposed"], r["closed"]), (1, 1))

    def test_the_v1_config_hook_is_gone_from_the_source(self):
        source = PLUGIN.read_text(encoding="utf-8")
        self.assertEqual([m for m in V1_MARKERS if m in source], [])
        # Positive control: the same predicate finds every V1 marker once V1 code is put back into the real source.
        mutant = source + "\nasync function serverV1() {}\nfunction addAliasesV1() {}\nfunction taskPermission() {}\nconst h = { config: async (config) => {} }\n"
        self.assertEqual([m for m in V1_MARKERS if m in mutant], list(V1_MARKERS))
        self.assertIn("async function setupV2", source)
        self.assertIn("function planAliasesV2", source)


if __name__ == "__main__":
    unittest.main()
