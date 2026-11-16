"""Specification advisors, the planner's own explore, and independent pre/post model seats.

The planner calls `advisor-spec-pre` before Gate 1 and `advisor-spec-post` before Gate 2 on every code unit. Specification,
design and security advisors use distinct OpenCode Go models and gather missing facts through the shared evidence agent.

Run: python3 -m unittest tests/test_spec_advisor_seats.py -v
"""
import json
import unittest
from pathlib import Path

try:
    from tests.test_model_independence import model_family
except ImportError:  # run as a script from tests/
    from test_model_independence import model_family

REPO = Path(__file__).resolve().parent.parent
CONFIG = json.loads((REPO / "global-config" / "opencode.json").read_text(encoding="utf-8"))
FALLBACK = json.loads((REPO / "global-config" / "rate-limit-fallback.json").read_text(encoding="utf-8"))
AGENTS = CONFIG["agent"]

SOL, LUNA = "openai/gpt-6.1-sol", "openai/gpt-6-luna"
EVIDENCE_MODEL = "opencode-go/muse-spark-1.3-contributor"
MUTATION = ("edit", "write", "bash", "sandbox_apply", "sandbox_copy_in", "sandbox_copy_out", "sandbox_discard", "sandbox_finish",
            "host_plan_write", "host_gate_verdict", "host_task_mark", "ctx_memory")


def allowed_mutations(name):
    permission = AGENTS[name].get("permission", {})
    return [tool for tool in MUTATION if permission.get(tool) not in (None, "deny")]


class SpecAdvisors(unittest.TestCase):
    def test_specification_advisors_use_distinct_go_models_and_shared_evidence(self):
        expected = {"advisor-spec-pre": "opencode-go/qwen3.7-plus",
                    "advisor-spec-post": "opencode-go/longcat-2.0"}
        for name, model in expected.items():
            with self.subTest(name=name):
                seat = AGENTS[name]
                self.assertEqual((seat["model"], seat.get("variant"), seat["mode"], seat["hidden"]), (model, None, "subagent", False))
                self.assertEqual(seat["permission"]["task"], {"*": "deny", "advisor-evidence": "allow"})
                self.assertIs(seat["tools"]["task"], True)
                self.assertEqual(allowed_mutations(name), [])
                for tool in ("read", "sandbox_bash", "sandbox_read", "sandbox_grep"):
                    self.assertEqual(seat["permission"].get(tool), "deny", (name, tool))

    def test_shared_evidence_agent_uses_qwen_flash(self):
        self.assertEqual(AGENTS["advisor-evidence"]["model"], EVIDENCE_MODEL)

    def test_the_old_sol_evidence_agent_is_gone(self):
        self.assertNotIn("advisor-spec-evidence", AGENTS)

    def test_prompts_state_the_specification_and_edge_case_role(self):
        for name, timing in (("advisor-spec-pre", "before implementation"), ("advisor-spec-post", "after implementation")):
            prompt = AGENTS[name]["prompt"]
            self.assertIn("specification", prompt)
            self.assertIn("edge case", prompt)
            self.assertIn(timing, prompt)
            self.assertIn("advisor-evidence", prompt)
            self.assertIn("at most 2", prompt)
            self.assertIn("Advice is evidence, never approval", prompt)

    def test_a_spec_advisor_is_never_substituted_when_unavailable(self):
        self.assertIn("advisor-spec-pre", FALLBACK["noFallbackAgents"])
        self.assertIn("advisor-spec-post", FALLBACK["noFallbackAgents"])

    def test_high_risk_verifier_stays_on_sol_and_off_grok(self):
        # Grok on the verifier used 10% of the weekly allowance in one run (2026-11-01).
        self.assertEqual(AGENTS["gentle-ai-verify"]["model"], "openai/gpt-6.1-sol")
        grok = sorted(n for n, a in AGENTS.items() if "grok" in str(a.get("model", "")))
        self.assertEqual(grok, ["asi-review-refuter", "review-refuter"])

    def test_positive_control_a_mutating_grant_is_detected(self):
        AGENTS["advisor-spec-pre"]["permission"]["bash"] = "allow"
        try:
            self.assertEqual(allowed_mutations("advisor-spec-pre"), ["bash"])
        finally:
            AGENTS["advisor-spec-pre"]["permission"]["bash"] = "deny"


class MemoryPolicy(unittest.TestCase):
    def test_new_agents_are_classified_memory_isolated_by_the_verifier(self):
        checker = (REPO / "verify" / "checkers" / "check-runtime-agents.cjs").read_text(encoding="utf-8")
        block = checker.split("const isolatedMemoryAgents=new Set([", 1)[1].split("])", 1)[0]
        for name in ("advisor-spec-pre", "advisor-spec-post"):
            self.assertIn(f'"{name}"', block, name)
            self.assertEqual(AGENTS[name]["permission"]["ctx_memory"], "deny", name)


class PlannerWiring(unittest.TestCase):
    def test_planner_dispatches_the_spec_advisors_and_the_shared_explore(self):
        task = AGENTS["planner"]["permission"]["task"]
        for name in ("advisor-spec-pre", "advisor-spec-post", "explore", "planner-evidence"):
            self.assertEqual(task.get(name), "allow", name)
        self.assertNotIn("planner-explore", task)

    def test_planner_prompt_makes_both_spec_advisors_compulsory(self):
        prompt = AGENTS["planner"]["prompt"]
        self.assertIn("`advisor-spec-pre` is compulsory", prompt)
        self.assertIn("before Gate 1", prompt)
        self.assertIn("`advisor-spec-post` is compulsory", prompt)
        self.assertIn("before Gate 2", prompt)
        self.assertIn("Gate 2 runs once on the cumulative candidate after the final fix cycle", prompt)
        self.assertIn("`FIX_CYCLE_CAP = 2`", prompt)
        self.assertIn("For your own broad reading use `explore`", prompt)

    def test_planner_prompt_uses_current_advisors_and_shared_gathering_lane(self):
        prompt = AGENTS["planner"]["prompt"]
        self.assertIn("`advisor-spec-pre` is compulsory", prompt)
        self.assertIn("`advisor-spec-post` is compulsory", prompt)
        self.assertIn("OpenCode Go models", prompt)
        self.assertIn("advisor-evidence", prompt)
        self.assertNotIn("Gemini", prompt)
        self.assertNotIn("Argon", prompt)


class OpenCodeGoPreSeats(unittest.TestCase):
    def test_design_and_security_pre_use_their_seats_and_shared_evidence(self):
        seats = {"advisor-design-pre": "opencode-go/qwen3.8-flash",
                 "advisor-security-pre": "opencode-go/ling-3.1-flash"}
        for name, model in seats.items():
            with self.subTest(name=name):
                seat = AGENTS[name]
                self.assertEqual(seat["model"], model)
                self.assertNotIn("variant", seat)
                self.assertEqual(seat["permission"]["task"], {"*": "deny", "advisor-evidence": "allow"})
                self.assertIs(seat["tools"]["task"], True)
                self.assertEqual(allowed_mutations(name), [])
                for tool in ("read", "sandbox_bash", "sandbox_read", "sandbox_grep"):
                    self.assertEqual(seat["permission"].get(tool), "deny", (name, tool))
                self.assertIn("advisor-evidence", seat["prompt"])
                self.assertIn("at most 2", seat["prompt"])

    def test_scope_lines_survive_the_move(self):
        self.assertIn("Design scope", AGENTS["advisor-design-pre"]["prompt"])
        self.assertIn("Security scope", AGENTS["advisor-security-pre"]["prompt"])

    def test_every_advisor_pre_post_pair_uses_distinct_models(self):
        expected = {
            "spec": ("opencode-go/qwen3.7-plus", "opencode-go/longcat-2.0"),
            "design": ("opencode-go/qwen3.8-flash", "opencode-go/qwen3.7-plus"),
            "security": ("opencode-go/ling-3.1-flash", "opencode-go/qwen3.7-plus"),
            "integration": ("opencode-go/longcat-2.0", "opencode-go/glm-5.3-flash"),
            "testing": ("opencode-go/glm-5.3-flash", "opencode-go/qwen3.8-flash"),
            "maintainability": ("opencode-go/glm-5.3-flash", "opencode-go/ling-3.1-flash"),
        }
        for lens, (pre, post) in expected.items():
            with self.subTest(lens=lens):
                self.assertEqual(AGENTS[f"advisor-{lens}-pre"]["model"], pre)
                self.assertEqual(AGENTS[f"advisor-{lens}-post"]["model"], post)
                self.assertNotEqual(pre, post)

    def test_the_spec_advisor_and_the_argon_seats_are_different_families(self):
        planner = model_family(AGENTS["planner"]["model"])
        spec_pre = model_family(AGENTS["advisor-spec-pre"]["model"])
        spec_post = model_family(AGENTS["advisor-spec-post"]["model"])
        evidence = model_family(AGENTS["advisor-evidence"]["model"])
        for family in (planner, spec_pre, spec_post, evidence):
            self.assertIsNotNone(family, "advisor independence is not proven for an unrecognized family")
        self.assertNotEqual(spec_pre, planner)
        self.assertNotEqual(spec_post, planner)
        self.assertNotEqual(spec_post, spec_pre)
        self.assertNotEqual(evidence, spec_pre)

class SeatsRevertedFromClaudeAgent(unittest.TestCase):
    """Owner decision 2026-11-01: the Q94 Claude Agent seat trial is reverted (usage cost); spec advisors and Argon seats stay."""

    def seat(self, name):
        return AGENTS[name]["model"], AGENTS[name].get("variant")

    def test_orchestrator_planner_and_pms_use_the_current_seats(self):
        self.assertEqual(self.seat("gentle-orchestrator"), ("opencode-go/deepseek-v4.1-flash", "high"))
        self.assertEqual(self.seat("planner"), ("opencode-go/glm-5.3-flash", None))
        for name in ("pm-odd", "pm-systematic"):
            self.assertEqual(self.seat(name), ("opencode-go/muse-spark-1.3-contributor", None), name)

    def test_routine_verifier_is_haiku_again(self):
        seat = AGENTS["gentle-ai-verify-routine"]
        self.assertEqual((seat["model"], seat.get("variant")), ("opencode-go/claude-haiku-5-5", "high"))
        self.assertIn("claude-haiku-5-5", seat["prompt"])
        self.assertNotIn("gpt-6-luna", seat["prompt"] + seat["description"])

    def test_no_seat_uses_the_claude_agent_provider_and_planner_explore_is_gone(self):
        users = [n for n, a in AGENTS.items() if str(a.get("model", "")).startswith("claude-agent/")]
        self.assertEqual(users, [])
        self.assertNotIn("planner-explore", AGENTS)

    def test_claude_agent_fallback_chains_are_removed(self):
        self.assertEqual([k for k in FALLBACK["fallbackModels"] if k.startswith("claude-agent/")], [])


if __name__ == "__main__":
    unittest.main()
