"""Google model policy: no agents outside the R1 risk-lens seats may use a Google model.

Owner override (2026-11-20): the R1 risk-lens seats (`review-risk`, `asi-review-risk`) may use a
Google model. Every other agent stays off Google.
"""
import copy
import json
import shutil
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG_PATH = REPO / "global-config" / "opencode.json"
CHECKER_PATH = REPO / "verify" / "checkers" / "check-runtime-agents.cjs"
GOOGLE_PERMITTED_SEATS = frozenset({"review-risk"})  # Q178 O3: asi-review-risk moved to opencode-go/minimax-m4


def extract_function(source: str, signature: str) -> str:
    start = source.index(signature)
    brace = source.index("{", start)
    depth = 0
    for index in range(brace, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[start : index + 1]
    raise AssertionError(f"Unclosed function: {signature}")


def advisor_model_violations(agents: dict) -> list[str]:
    """Return forbidden Google-model assignments outside the R1 risk-lens seats."""
    violations = []
    for name, agent in agents.items():
        model = agent.get("model") if isinstance(agent, dict) else None
        if name in GOOGLE_PERMITTED_SEATS:
            continue
        if isinstance(model, str) and model.startswith("google/"):
            violations.append(f"{name} uses Google model {model}")
    return violations


class AdvisorModelPolicy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        cls.agents = cls.config["agent"]

    def test_real_agent_inventory_satisfies_model_policy(self):
        self.assertEqual(advisor_model_violations(self.agents), [])

    def test_google_model_positive_control_names_agent(self):
        self.assertEqual(
            advisor_model_violations({"example-agent": {"model": "google/gemini-4-argon"}}),
            ["example-agent uses Google model google/gemini-4-argon"],
        )

    def test_google_model_is_permitted_only_on_the_risk_lens_seats(self):
        self.assertEqual(self.agents["review-risk"]["model"].split("/")[0], "google")
        self.assertEqual(self.agents["asi-review-risk"]["model"], "opencode-go/minimax-m4")
        self.assertEqual(
            advisor_model_violations({"review-risk": {"model": "google/gemini-4-neon"}}), [])
        self.assertEqual(
            advisor_model_violations({"asi-review-risk": {"model": "google/gemini-4-neon"}}),
            ["asi-review-risk uses Google model google/gemini-4-neon"],
        )
        self.assertEqual(
            advisor_model_violations({
                "review-risk": {"model": "google/gemini-4-neon"},
                "gentle-orchestrator": {"model": "google/gemini-4-neon"},
                "review-resilience": {"model": "google/gemini-4-neon"},
            }),
            ["gentle-orchestrator uses Google model google/gemini-4-neon",
             "review-resilience uses Google model google/gemini-4-neon"],
        )

    def test_checker_google_agent_model_policy_matches_config_and_rejects_non_risk_seat(self):
        runtime = shutil.which("node") or shutil.which("bun")
        if runtime is None:
            self.skipTest("no JavaScript runtime found (node or bun)")
        source = CHECKER_PATH.read_text(encoding="utf-8")
        fn_source = extract_function(source, "function googleAgentModelFailures(")
        program = (
            fn_source
            + "\nconst input=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            + "process.stdout.write(JSON.stringify(googleAgentModelFailures(input)))"
        )

        def run_checker(agents):
            proc = subprocess.run(
                [runtime, "-e", program],
                input=json.dumps(agents),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return json.loads(proc.stdout)

        self.assertEqual(run_checker(self.agents), [])
        mutated = copy.deepcopy(self.agents)
        mutated["review-resilience"]["model"] = "google/gemini-4-neon"
        failures = run_checker(mutated)
        self.assertEqual(
            failures,
            ['GOOGLE_AGENT_MODEL_FORBIDDEN: review-resilience="google/gemini-4-neon"'],
        )
        self.assertFalse(
            any("review-risk=" in f or "asi-review-risk=" in f for f in failures),
            failures,
        )

    def test_removed_gemini_identifiers_are_absent_from_inventory_files(self):
        for relative in (
            "global-config/opencode.json",
            "global-config/rate-limit-fallback.json",
            "verify/checkers/check-runtime-agents.cjs",
            "verify/30-recover-config.sh",
            "WORKFLOW.md",
        ):
            with self.subTest(path=relative):
                self.assertNotIn("advisor-gemini-", (REPO / relative).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
