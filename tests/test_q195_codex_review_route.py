"""Q195: the master sends its natively approved candidate to Codex itself.

Pins the workflow side of the sandbox tool `host_codex_review`: the grant (ask for
gentle-orchestrator, deny everywhere else), the verifier checks that keep it, and the
review order in the prompt, the roles, the skill and WORKFLOW.md.
"""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.orchestrator_prompt import orchestrator_prompt
from tests.test_engram_verifier import make_debug_agent

ROOT = Path(__file__).resolve().parent.parent
TOOL = "host_codex_review"
ORCHESTRATOR = "gentle-orchestrator"
CHECKER = ROOT / "verify" / "checkers" / "check-runtime-agents.cjs"
V2_ENTRY = ROOT / "verify" / "checkers" / "check-engram-v2.cjs"
FALLBACK = ROOT / "global-config" / "rate-limit-fallback.json"

# Verbatim sentences each reader needs to follow the route without the others.
ORDER = "The Tier 4 Codex diff review runs after the native review is approved, on the post-correction candidate"
# Q90-D1 U3c: the prompt states the same order in its shorter Codex bullet.
PROMPT_ORDER = "one `host_codex_review` call after the native review approves the post-correction candidate"
CLAUSES = {
    "prompt": (
        PROMPT_ORDER,
        "Follow the Tier 5 contract, step \"Send to Codex\"",
        "The receipt is not a verdict",
        "before the approved-review acknowledgement",
        "the exact commit pair that the native review approved",
        "On any `codex_review_*` refusal, stop and report the code to Tier 2; do not retry the same candidate",
        "a broker test record for the exact head tree",
        "the head tree has no broker test record",
        "do not call the tool; report to Tier 2, which dispatches the Codex review that the budget owes",
    ),
    "tier-5": (
        "`host_codex_review`",
        "The receipt is not a verdict",
        "do not retry the same candidate",
        "This call is not consent",
        "before the approved-review acknowledgement",
        "the exact commit pair that the native review approved",
        "the complete Codex receipt or the refusal code",
        "a broker test record for the exact head tree",
        "a correction needs a new stage result with its own test record",
    ),
    "tier-2": (
        "`host_codex_review`",
        "The verdict comes to the Run inbox",
        "put the spec path and the Run id in the brief",
        "scripts/dispatch-worker.sh --agent codex",
        "does not prove that no Codex worker started",
        "do not start a second review",
        "a diff review of the same base and head commits",
        "a review of a different commit pair does not count",
        "the head tree has no broker test record",
    ),
    "WORKFLOW.md": (ORDER, "before the approved-review acknowledgement", "its head tree has no broker test record, Tier 2 dispatches"),
    "skill": (ORDER, "before the approved-review acknowledgement", "no broker test record for the head tree, Tier 2 dispatches"),
}


def load_config():
    return json.loads((ROOT / "global-config" / "opencode.json").read_text(encoding="utf-8"))


def texts():
    paths = {
        "tier-5": "roles/tier-5.md",
        "tier-2": "roles/tier-2.md",
        "WORKFLOW.md": "WORKFLOW.md",
        "skill": "global-config/skills/workflow-odd-secure/SKILL.md",
    }
    found = {name: (ROOT / path).read_text(encoding="utf-8") for name, path in paths.items()}
    found["prompt"] = orchestrator_prompt()
    return {name: " ".join(text.split()) for name, text in found.items()}


class CodexReviewGrantTests(unittest.TestCase):
    def test_only_the_orchestrator_may_ask(self):
        config = load_config()
        self.assertEqual(config["permission"].get(TOOL), "deny")
        self.assertEqual(config["agent"][ORCHESTRATOR]["permission"].get(TOOL), "ask")
        for name, agent in config["agent"].items():
            self.assertNotIn(TOOL, agent.get("tools", {}), name)
            if name != ORCHESTRATOR:
                self.assertIn(agent.get("permission", {}).get(TOOL, "deny"), ("deny",), name)

    def test_v1_verifier_gates_the_tool(self):
        source = CHECKER.read_text(encoding="utf-8")
        gated = source.split("const gatedHostMutations=[", 1)[1].split("]", 1)[0]
        self.assertTrue(f'"{TOOL}"' in gated, "gatedHostMutations must hold the tool")
        self.assertTrue("codexReviewGrantFailures(deployed,codexReviewRuntimeAgents)) fail(failure)" in source)
        self.assertTrue("codexReviewRuntimeAgents=[...runtimeNames].map(" in source, "V1 must check each runtime agent")

    def run_v2(self, config, runtime=None):
        """Run the V2 entry that section 9 calls; return its exit status and the Q195 failures."""
        node = shutil.which("node") or shutil.which("bun")
        if node is None:
            self.skipTest("no JavaScript runtime on PATH")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "opencode.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            args = [node, str(V2_ENTRY), str(path), str(FALLBACK), str(CHECKER)]
            if runtime is not None:
                debug = Path(tmp) / "debug"
                debug.mkdir()
                for agent in runtime:
                    (debug / f"{agent['name']}.json").write_text(json.dumps(agent), encoding="utf-8")
                args.append(str(debug))
            result = subprocess.run(args, capture_output=True, text=True, check=False)
        self.assertIn(result.returncode, (0, 1), result.stderr)
        return result.returncode, [line for line in result.stderr.splitlines() if "HOST_CODEX_REVIEW" in line]

    def good(self):
        config = load_config()
        config["mcp"]["engram"]["codemode"] = False  # derive-v2-config.py adds this key
        return config

    def test_v2_verifier_accepts_the_source_grants(self):
        config = self.good()
        runtime = [make_debug_agent(name, agent, config["permission"]) for name, agent in config["agent"].items()]
        self.assertEqual(self.run_v2(config), (0, []))
        self.assertEqual(self.run_v2(config, runtime), (0, []))

    def test_v2_verifier_detects_each_wrong_grant(self):
        orchestrator = "ORCHESTRATOR_HOST_CODEX_REVIEW_NOT_ASK"
        outside = "HOST_CODEX_REVIEW_GRANTED_OUTSIDE_ORCHESTRATOR"
        default = "HOST_CODEX_REVIEW_GLOBAL_DEFAULT_NOT_DENY"

        def agent_rule(name, **rules):
            return lambda c: c["agent"][name]["permission"].update({k.replace("ANY", "*"): v for k, v in rules.items()})

        def late_global(value):
            return lambda c: c["permission"].update({"host_codex_*": value})

        cases = {
            "orchestrator missing": (lambda c: c["agent"][ORCHESTRATOR]["permission"].pop(TOOL), orchestrator),
            "orchestrator allow": (agent_rule(ORCHESTRATOR, host_codex_review="allow"), orchestrator),
            "orchestrator late glob": (agent_rule(ORCHESTRATOR, host_codex_ANY="allow"), orchestrator),
            "other ask": (agent_rule("explore", host_codex_review="ask"), f"{outside}: config.explore="),
            "other glob": (agent_rule("explore", host_codex_ANY="allow"), f"{outside}: config.explore="),
            "global missing": (lambda c: c["permission"].pop(TOOL), default),
            "global ask": (lambda c: c["permission"].update({TOOL: "ask"}), default),
            "global late glob": (late_global("allow"), default),
        }
        for name, (mutate, expected) in cases.items():
            with self.subTest(case=name):
                config = self.good()
                mutate(config)
                status, failures = self.run_v2(config)
                self.assertEqual(status, 1)
                self.assertTrue(any(expected in line for line in failures), failures[:3])

    def test_v2_verifier_detects_a_runtime_only_grant(self):
        config = self.good()
        runtime = [make_debug_agent(name, agent, config["permission"]) for name, agent in config["agent"].items()]
        runtime.append(make_debug_agent("plugin-agent", {"permission": {TOOL: "allow"}}, config["permission"]))
        status, failures = self.run_v2(config, runtime)
        self.assertEqual(status, 1)
        self.assertEqual(len(failures), 1, failures)
        self.assertIn("runtime.plugin-agent=", failures[0])

    def test_section_9_runs_the_v2_entry(self):
        text = (ROOT / "verify" / "59-section-8-9-config-runtime.sh").read_text(encoding="utf-8")
        v2_branch = text.split('"$RUNTIME_CONFIG_FILE" >/dev/null', 1)[1].split("SECTION_9_RUNTIME_AGENT_CHECKER_NOT_RUN", 1)[0]
        self.assertIn(V2_ENTRY.name, v2_branch)


class CodexReviewRouteTextTests(unittest.TestCase):
    def test_each_reader_states_the_route(self):
        found = texts()
        for name, clauses in CLAUSES.items():
            for clause in clauses:
                with self.subTest(reader=name, clause=clause):
                    self.assertTrue(clause in found[name], f"{name} does not state: {clause}")

    def test_codex_is_not_in_the_first_verification_pass(self):
        found = texts()
        for name in ("prompt", "WORKFLOW.md", "skill"):
            with self.subTest(reader=name):
                sentence = found[name].split("The FIRST verification pass", 1)[1].split(".", 1)[0]
                self.assertNotIn("Codex", sentence)

    def test_no_reader_puts_codex_beside_the_host_suite(self):
        # The host suite runs before native review, so a clause that pairs it with Codex contradicts ORDER.
        found = texts()
        for name in ("prompt", "WORKFLOW.md", "skill"):
            for pair in ("host suite and Codex", "host suite and the Tier 4 Codex", "host suite and Tier 4 Codex",
                         "host suite, and Tier 4 Codex", "Codex diff review; native review"):
                with self.subTest(reader=name, pair=pair):
                    self.assertFalse(pair in found[name])
        order = found["prompt"].split("**Order**:", 1)[1].split(".", 1)[0]
        steps = ["Tier 2 host suite", "work-unit commit", "native review when it is due", "Codex diff review"]
        positions = [order.find(step) for step in steps]
        self.assertNotIn(-1, positions)
        self.assertEqual(positions, sorted(positions))
        # No later sentence may stop the committed route before the two reviews.
        self.assertFalse("sequence ends with native risk assessment" in found["prompt"])


if __name__ == "__main__":
    unittest.main()
