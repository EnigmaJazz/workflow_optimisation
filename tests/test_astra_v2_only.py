"""Q184 S2 U1: astra-sol-upgrade.ts is V2-only, and its setup registers `agent.transform`.

AstraV2Aliases (folded in from test_astra_dual_mode.py in U2a) covers the alias behaviour of setup.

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
SOL = {"providerID": "openai", "id": "gpt-6.2-sol"}
ASTRA = {"providerID": "openai", "id": "gpt-6.2-astra", "variant": "xhigh"}
MISSING_ORCHESTRATOR_MESSAGE = "astra-sol-upgrade: gentle-orchestrator is missing"

ALIAS_RUNNER = """
const mod = await import(%s)
const plugin = mod.default
const config = JSON.parse(process.argv[1])           // agents defined in config (visible via the API only)
const opts = JSON.parse(process.argv[2] || "{}")
const out = { id: plugin.id, setup: typeof plugin.setup, hasServer: typeof plugin.server,
  named: Object.entries(mod).filter(([k, v]) => typeof v === "function").map(([k]) => k), errors: [] }
const origError = console.error
console.error = (...a) => out.errors.push(a.join(" "))
const builtin = [{ id: "build", permissions: [] }]
const created = new Map()
let transformCb, reloads = 0, disposed = 0, closed = 0, listCalls = 0
const editor = {
  list: () => [...builtin, ...created.values()],
  get: (id) => created.get(id) ?? builtin.find((a) => a.id === id),
  update: (id, fn) => { if (!created.has(id)) created.set(id, { id, permissions: [] }); fn(created.get(id)) },
}
const all = () => [...builtin, ...config.filter((c) => !created.has(c.id)), ...created.values()]
const notReady = opts.notReadyCalls || 0
// events: the host emits agent.updated at startup and after every reload. An event raised before
// subscribe() has no listener on the host, so the stub drops it too.
const queue = []
let wake, subscribed = false, stopped = false
const emit = () => { if (!subscribed) return; queue.push({ type: "agent.updated" }); wake?.() }
const ctx = { agent: {
  transform: async (cb) => { transformCb = cb; if (opts.emitBeforeSetup) emit(); return { dispose: async () => { disposed++ } } },
  list: async () => {
    listCalls++
    const data = JSON.parse(JSON.stringify(all()))
    if (listCalls <= notReady) return { location: {}, data: data.filter((a) => a.id !== "gentle-orchestrator") }
    return { location: {}, data }
  },
  reload: async () => { reloads++; transformCb(editor); emit() },
}, event: { subscribe: () => { subscribed = true; return ({ [Symbol.asyncIterator]() { return {
  next: () => new Promise((resolve) => { const go = () => { if (stopped) return resolve({ done: true }); if (queue.length) return resolve({ value: queue.shift(), done: false }); wake = go } ; go() }),
  return: async () => { closed++; stopped = true; wake?.(); return { done: true } },
} } }) } } }
const cleanup = await plugin.setup(ctx)
if (opts.emitAfterSetup !== false) emit()
await new Promise((r) => setTimeout(r, opts.waitMs || 150))
await cleanup()
out.reloads = reloads; out.listCalls = listCalls; out.disposed = disposed; out.closed = closed
out.created = JSON.parse(JSON.stringify(Object.fromEntries(created)))
const al = created.get("frontend-dev-premium-astra"), src = config.find((c) => c.id === "frontend-dev-premium")
if (al && src) { al.permissions.push("mutated"); out.sourceMutated = src.permissions.includes("mutated") }
console.error = origError
console.log(JSON.stringify(out))
""" % json.dumps(str(PLUGIN))


def agent(id, mode="subagent", model=None, permissions=None):
    a = {"id": id, "name": id.title(), "mode": mode, "hidden": False, "description": f"{id} agent",
         "request": {"settings": {}, "headers": {}, "body": {}}, "permissions": permissions or [{"action": "*", "resource": "*", "effect": "allow"}]}
    if model:
        a["model"] = model
    return a


def run_aliases(config_agents, options=None):
    out = subprocess.run(["bun", "-e", ALIAS_RUNNER, json.dumps(config_agents), json.dumps(options or {})],
                         cwd=str(REPO), capture_output=True, text=True,
                         stdin=subprocess.DEVNULL, timeout=60, env={**os.environ, "WORKFLOW_HEALTH_CHECK_PROBE": "1"})
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def orchestrator():
    return agent("gentle-orchestrator", "primary", {"providerID": "x", "id": "y"},
                 [{"action": "subagent", "resource": "*", "effect": "deny"}])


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



@unittest.skipUnless(shutil.which("bun"), "bun is required to execute the plugin")
class AstraV2Aliases(unittest.TestCase):
    """V2 facts (B1 probe, OpenCode 2.2.0): a plugin's agent.transform editor only holds built-in agents;
    config-defined agents are layered afterwards, so the full list comes from ctx.agent.list()
    ({location, data}); editor.update() on a new id creates an agent; ctx.agent.reload() re-runs the
    transform; a plugin cannot amend a config-defined agent's permissions."""

    def test_v2_creates_an_alias_for_an_eligible_config_defined_sol_subagent(self):
        r = run_aliases([orchestrator(), agent("frontend-dev-premium", model=SOL)])
        alias = r["created"]["frontend-dev-premium-astra"]
        self.assertTrue(alias["hidden"])
        self.assertEqual(alias["mode"], "subagent")
        self.assertEqual(alias["model"], ASTRA)
        self.assertEqual(alias["permissions"], agent("frontend-dev-premium")["permissions"])
        self.assertIn("selectable Astra upgrade", alias["description"])
        self.assertEqual(r["errors"], [])

    def test_v2_skips_primary_implementation_review_and_non_sol_agents(self):
        agents = [orchestrator(), agent("frontend-dev-premium", model=SOL), agent("boss", "primary", SOL),
                  agent("systematic-implementer", model=SOL), agent("jd-fix-agent", model=SOL),
                  agent("asi-review-risk", model=SOL), agent("review-refuter", model=SOL),
                  agent("cheap", model={"providerID": "openai", "id": "gpt-5-mini"}), agent("nomodel")]
        r = run_aliases(agents)
        self.assertEqual(sorted(r["created"]), ["frontend-dev-premium-astra"])

    def test_v2_is_idempotent_one_reload_even_though_the_alias_triggers_another_event(self):
        r = run_aliases([orchestrator(), agent("frontend-dev-premium", model=SOL)])
        self.assertEqual(r["reloads"], 1)

    def test_v1_model_spelling_is_not_read_as_sol(self):
        v1_sol = {"providerID": "openai", "modelID": "gpt-6.2-sol"}
        r = run_aliases([orchestrator(), agent("frontend-dev-premium", model=SOL), agent("researcher", model=v1_sol)])
        # Positive control: the V2 spelling of the same model still gets an alias in the same run.
        self.assertEqual(sorted(r["created"]), ["frontend-dev-premium-astra"])

    def test_v2_never_touches_the_orchestrator(self):
        r = run_aliases([orchestrator(), agent("frontend-dev-premium", model=SOL)])
        self.assertNotIn("gentle-orchestrator", r["created"])

    def test_v2_no_eligible_agents_means_no_reload(self):
        r = run_aliases([orchestrator(), agent("cheap", model={"providerID": "openai", "id": "gpt-5-mini"})])
        self.assertEqual((r["reloads"], r["created"]), (0, {}))

    def test_v2_foreign_alias_is_not_overwritten_and_is_reported(self):
        r = run_aliases([orchestrator(), agent("frontend-dev-premium", model=SOL), agent("frontend-dev-premium-astra", model={"providerID": "x", "id": "y"})])
        self.assertEqual(r["created"], {})
        self.assertTrue(any("refusing to overwrite agent frontend-dev-premium-astra" in e for e in r["errors"]), r["errors"])

    def test_v2_missing_orchestrator_is_reported_and_creates_nothing(self):
        r = run_aliases([agent("frontend-dev-premium", model=SOL)])
        self.assertEqual(r["created"], {})
        self.assertTrue(any("gentle-orchestrator is missing" in e for e in r["errors"]), r["errors"])

    def test_cleanup_disposes_the_registration_and_closes_the_event_stream(self):
        r = run_aliases([orchestrator()])
        self.assertEqual((r["disposed"], r["closed"]), (1, 1))

    def test_alias_does_not_alias_the_source_objects(self):
        r = run_aliases([orchestrator(), agent("frontend-dev-premium", model=SOL)])
        self.assertIn("sourceMutated", r)
        self.assertFalse(r["sourceMutated"])


REVIEWER_BASES = ("adversarial-document-reviewer", "adversarial-reviewer", "security-reviewer", "security-lens-reviewer")


@unittest.skipUnless(shutil.which("bun"), "bun is required to execute the plugin")
class AstraV2AliasStartup(unittest.TestCase):
    """A startup event raised before subscribe, or no event at all, must not lose plugin-owned aliases."""

    def test_early_agent_updated_during_transform_is_not_lost(self):
        r = run_aliases([orchestrator(), agent("frontend-dev-premium", model=SOL)],
                        {"emitBeforeSetup": True, "emitAfterSetup": False})
        self.assertIn("frontend-dev-premium-astra", r["created"], r)
        self.assertEqual((r["reloads"], r["disposed"], r["closed"]), (1, 1, 1), r)

    def test_plugin_owned_reviewers_from_list_get_aliases_without_any_event(self):
        agents = [orchestrator()] + [agent(n, model=SOL) for n in REVIEWER_BASES]
        r = run_aliases(agents, {"emitAfterSetup": False})
        self.assertEqual(sorted(r["created"]), sorted(f"{n}-astra" for n in REVIEWER_BASES), r)
        self.assertEqual(r["errors"], [], r)
        self.assertEqual((r["disposed"], r["closed"]), (1, 1), r)

    def test_initial_pass_creates_alias_and_is_idempotent_without_a_setup_event(self):
        r = run_aliases([orchestrator(), agent("frontend-dev-premium", model=SOL)],
                        {"emitAfterSetup": False})
        self.assertEqual(sorted(r["created"]), ["frontend-dev-premium-astra"], r)
        self.assertEqual(r["reloads"], 1, r)  # the reload's own event must not trigger a second reload

    def test_initial_pass_with_no_eligible_agent_does_not_reload(self):
        agents = [orchestrator(), agent("cheap", model={"providerID": "openai", "id": "gpt-5-mini"}),
                  agent("systematic-implementer", model=SOL), agent("asi-review-risk", model=SOL)]
        r = run_aliases(agents, {"emitAfterSetup": False})
        self.assertEqual((r["reloads"], r["created"]), (0, {}), r)

    def test_readiness_retry_is_bounded_and_recovers_when_list_becomes_ready(self):
        r = run_aliases([orchestrator(), agent("frontend-dev-premium", model=SOL)],
                        {"emitAfterSetup": False, "notReadyCalls": 2})
        self.assertIn("frontend-dev-premium-astra", r["created"], r)
        self.assertGreaterEqual(r["listCalls"], 3, r)
        self.assertLessEqual(r["listCalls"], 11, r)  # one pass plus at most ten bounded retries

    def test_readiness_retry_stops_when_list_never_becomes_ready(self):
        r = run_aliases([agent("frontend-dev-premium", model=SOL)],
                        {"emitAfterSetup": False, "notReadyCalls": 100, "waitMs": 700})
        self.assertEqual(r["created"], {}, r)
        self.assertLessEqual(r["listCalls"], 11, r)
        self.assertTrue(any(MISSING_ORCHESTRATOR_MESSAGE in e for e in r["errors"]), r["errors"])
        self.assertEqual((r["disposed"], r["closed"]), (1, 1), r)


if __name__ == "__main__":
    unittest.main()
