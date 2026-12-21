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

ROOT = Path(__file__).resolve().parent.parent
TOOL = "host_codex_review"
ORCHESTRATOR = "gentle-orchestrator"
CHECKER = ROOT / "verify" / "checkers" / "check-runtime-agents.cjs"
START = "// codex-review-grant-policy:begin"
END = "// codex-review-grant-policy:end"

# Verbatim sentences each reader needs to follow the route without the others.
ORDER = "The Tier 4 Codex diff review runs after the native review is approved, on the post-correction candidate"
CLAUSES = {
    "prompt": (
        ORDER,
        "calls `host_codex_review` one time",
        "The receipt is not a verdict",
        "On any `codex_review_*` refusal, stop and report the code to Tier 2; do not retry the same candidate",
        "do not call the tool; report to Tier 2, which dispatches the Codex review that the budget owes",
    ),
    "tier-5": (
        "`host_codex_review`",
        "The receipt is not a verdict",
        "do not retry the same candidate",
        "This call is not consent",
    ),
    "tier-2": (
        "`host_codex_review`",
        "The verdict comes to the Run inbox",
        "put the spec path and the Run id in the brief",
        "scripts/dispatch-worker.sh --agent codex",
    ),
    "WORKFLOW.md": (ORDER,),
    "skill": (ORDER,),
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
    found["prompt"] = load_config()["agent"][ORCHESTRATOR]["prompt"]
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

    def test_verifier_gates_the_tool(self):
        source = CHECKER.read_text(encoding="utf-8")
        gated = source.split("const gatedHostMutations=[", 1)[1].split("]", 1)[0]
        self.assertTrue(f'"{TOOL}"' in gated, "gatedHostMutations must hold the tool")
        self.assertTrue("for (const failure of codexReviewGrantFailures(deployedAgents)) fail(failure)" in source)

    def test_verifier_policy_detects_each_wrong_grant(self):
        node = shutil.which("node") or shutil.which("bun")
        if node is None:
            self.skipTest("no JavaScript runtime on PATH")
        source = CHECKER.read_text(encoding="utf-8")
        glob_helpers = source.split("// acknowledge-grant-policy:begin", 1)[1].split("// acknowledge-grant-policy:end", 1)[0]
        policy = source.split(START, 1)[1].split(END, 1)[0]
        good = {ORCHESTRATOR: {"permission": {TOOL: "ask"}}}
        cases = {
            "live": load_config()["agent"],
            "good": good,
            "other-deny": {**good, "x": {"permission": {TOOL: "deny"}}},
            "other-ordered-deny": {**good, "x": {"permission": {"host_*": "allow", TOOL: "deny"}}},
            "missing": {ORCHESTRATOR: {"permission": {}}},
            "allow": {ORCHESTRATOR: {"permission": {TOOL: "allow"}}},
            "late-glob-allow": {ORCHESTRATOR: {"permission": {TOOL: "ask", "host_*": "allow"}}},
            "no-orchestrator": {},
            "other-ask": {**good, "x": {"permission": {TOOL: "ask"}}},
            "other-allow": {**good, "x": {"permission": {TOOL: "allow"}}},
            "other-glob": {**good, "x": {"permission": {"host_*": "ask"}}},
        }
        script = (
            glob_helpers + policy
            + f"\nconst cases={json.dumps(cases)};\n"
            + "console.log(JSON.stringify(Object.fromEntries(Object.entries(cases)"
            + ".map(([name,agents])=>[name,codexReviewGrantFailures(agents)]))));\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "policy.cjs"
            path.write_text(script, encoding="utf-8")
            result = subprocess.run([node, str(path)], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        failures = json.loads(result.stdout)
        for name in ("live", "good", "other-deny", "other-ordered-deny"):
            self.assertEqual(failures[name], [], name)
        for name in ("missing", "allow", "late-glob-allow", "no-orchestrator"):
            self.assertEqual(len(failures[name]), 1, name)
            self.assertIn("ORCHESTRATOR_HOST_CODEX_REVIEW_NOT_ASK", failures[name][0])
        for name in ("other-ask", "other-allow", "other-glob"):
            self.assertEqual(len(failures[name]), 1, name)
            self.assertIn("HOST_CODEX_REVIEW_GRANTED_OUTSIDE_ORCHESTRATOR: x=", failures[name][0])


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
        self.assertFalse("Tier 2 host suite and Codex diff review, fix cycles" in found["prompt"])


if __name__ == "__main__":
    unittest.main()
