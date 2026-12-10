"""Native review actors never receive a hidden Astra alias, even when they run on Sol.

The alias plugin derives ``<name>-astra`` for every non-primary Sol agent that is not an
implementation route. The six native review actors (four lenses, refuter, validator, in both
the ``review-`` and ``asi-review-`` spellings) are read-only relay lanes with guard tests that
enumerate them, so an Astra upgrade of one is never wanted. The plugin and the verifier must
agree on the exclusion. The plugin is V2-only (Q184 S2), so this drives its `setup` entry.
"""

import json
import shutil
import subprocess
import unittest
from pathlib import Path
try:
    from tests.verifier_source import verifier_text
except ImportError:  # run as a script from tests/
    from verifier_source import verifier_text

REPO = Path(__file__).resolve().parent.parent
PLUGIN = REPO / "global-config" / "plugins" / "astra-sol-upgrade.ts"
VERIFIER = REPO / "verify-workflow.sh"
ACTORS = [f"{prefix}review-{role}" for prefix in ("", "asi-")
          for role in ("risk", "resilience", "readability", "reliability", "refuter", "validator")]

RUNNER = """
const mod = await import(%s)
const plugin = mod.default
const names = JSON.parse(process.argv[1])
const config = [{ id: "gentle-orchestrator", mode: "primary", model: { providerID: "x", id: "y" }, permissions: [] },
  { id: "frontend-dev-premium", mode: "subagent", model: { providerID: "openai", id: "gpt-6.2-sol" }, permissions: [] }]
for (const n of names) config.push({ id: n, mode: "subagent", model: { providerID: "openai", id: "gpt-6.2-sol" }, permissions: [] })
const builtin = [{ id: "build", permissions: [] }]
const created = new Map()
let transformCb, stopped = false, wake
const editor = { update: (id, fn) => { if (!created.has(id)) created.set(id, { id, permissions: [] }); fn(created.get(id)) } }
const all = () => [...builtin, ...config.filter((c) => !created.has(c.id)), ...created.values()]
const queue = []
const emit = () => { queue.push({ type: "agent.updated" }); wake?.() }
const ctx = { agent: {
    transform: async (cb) => { transformCb = cb; return { dispose: async () => {} } },
    list: async () => ({ data: JSON.parse(JSON.stringify(all())) }),
    reload: async () => { transformCb(editor); emit() },
  }, event: { subscribe: () => ({ [Symbol.asyncIterator]() { return {
    next: () => new Promise((resolve) => { const go = () => { if (stopped) return resolve({ done: true }); if (queue.length) return resolve({ value: queue.shift(), done: false }); wake = go }; go() }),
    return: async () => { stopped = true; wake?.(); return { done: true } },
  } } }) } }
const cleanup = await plugin.setup(ctx)
emit()
await new Promise((resolve) => setTimeout(resolve, 150))
await cleanup()
console.log(JSON.stringify([...created.keys()].filter((key) => key.endsWith("-astra")).sort()))
""" % json.dumps(str(PLUGIN))


@unittest.skipUnless(shutil.which("bun"), "bun is required to execute the plugin")
class AstraReviewActors(unittest.TestCase):
    def aliases(self, names):
        out = subprocess.run(["bun", "-e", RUNNER, json.dumps(names)], capture_output=True,
                             text=True, check=True, cwd=str(REPO)).stdout
        return json.loads(out.strip().splitlines()[-1])

    def test_positive_control_a_sol_subagent_still_gets_an_alias(self):
        self.assertEqual(self.aliases([]), ["frontend-dev-premium-astra"])

    def test_no_review_actor_on_sol_gets_an_alias(self):
        self.assertEqual(self.aliases(ACTORS), ["frontend-dev-premium-astra"])

    def test_verifier_uses_the_same_exclusion(self):
        pattern = r"(asi-)?review-(risk|resilience|readability|reliability|refuter|validator)"
        self.assertIn(pattern, PLUGIN.read_text(encoding="utf-8"))
        self.assertIn(pattern, verifier_text())


if __name__ == "__main__":
    unittest.main()
