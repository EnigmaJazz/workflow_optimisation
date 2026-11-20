"""Specification advisors, the planner's own explore, and independent pre/post model seats.

The planner calls `advisor-spec-pre` on the change's first planning unit before Gate 1 and `advisor-spec-post` on the final implementation unit before Gate 2; an intermediate unit consumes the change-level advice record. Specification,
design and security advisors use distinct OpenCode Go models and gather missing facts through the shared evidence agent.

Run: python3 -m unittest tests/test_spec_advisor_seats.py -v
"""
import copy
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


EXPLORE_ORIENTATION_TERMS = ("`explore` is orientation only", "never for fact-gathering")
EXPLORE_FACT_GATHERING_PHRASES = (
    "For your own broad reading use `explore`",
    "use `explore` for fact-gathering",
    "use `explore` to gather the facts",
)
SPEC_ADVISOR_PHASE_HOST_TERMS = (
    "`advisor-spec-pre` is compulsory only on the change's FIRST planning unit",
    "`advisor-spec-post` is compulsory only on the change's FINAL implementation unit",
    "An intermediate unit consumes the existing change-level advice record",
)
UNIT_WIDE_SPEC_ADVISOR_PHRASES = (
    "compulsory for every code unit",
    "on every code unit",
    "for every code unit",
)


def explore_fact_gathering_gaps(prompt):
    gaps = [term for term in EXPLORE_ORIENTATION_TERMS if term not in prompt]
    gaps.extend(phrase for phrase in EXPLORE_FACT_GATHERING_PHRASES if phrase in prompt)
    return gaps


def spec_advisor_phase_host_gaps(prompt):
    gaps = [
        "missing phase-host clause: " + term
        for term in SPEC_ADVISOR_PHASE_HOST_TERMS
        if term not in prompt
    ]
    gaps.extend(
        "unit-wide spec-advisor mandate: " + phrase
        for phrase in UNIT_WIDE_SPEC_ADVISOR_PHRASES
        if phrase in prompt
    )
    return gaps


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
        self.assertIn("`explore` is orientation only", prompt)

    def test_planner_prompt_uses_current_advisors_and_shared_gathering_lane(self):
        prompt = AGENTS["planner"]["prompt"]
        self.assertIn("`advisor-spec-pre` is compulsory", prompt)
        self.assertIn("`advisor-spec-post` is compulsory", prompt)
        self.assertIn("OpenCode Go models", prompt)
        self.assertIn("advisor-evidence", prompt)
        self.assertNotIn("Gemini", prompt)
        self.assertNotIn("Argon", prompt)


    def test_planner_scopes_spec_advisors_to_designated_phase_hosts(self):
        prompt = AGENTS["planner"]["prompt"]
        self.assertEqual(spec_advisor_phase_host_gaps(prompt), [])
        for phrase in UNIT_WIDE_SPEC_ADVISOR_PHRASES:
            with self.subTest(phrase=phrase):
                mutated = prompt + " " + phrase + "."
                self.assertTrue(
                    any(phrase in gap for gap in spec_advisor_phase_host_gaps(mutated)),
                    "restored unit-wide spec-advisor wording must be rejected: %r"
                    % spec_advisor_phase_host_gaps(mutated),
                )

    def test_planner_explore_is_orientation_only_and_rejects_fact_gathering(self):
        prompt = AGENTS["planner"]["prompt"]
        self.assertEqual(explore_fact_gathering_gaps(prompt), [])
        for phrase in EXPLORE_FACT_GATHERING_PHRASES:
            with self.subTest(phrase=phrase):
                mutated = prompt + " " + phrase + "."
                self.assertIn(phrase, explore_fact_gathering_gaps(mutated))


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
    """Owner decision 2026-11-01: the Q94 Claude Agent seat trial is reverted (usage cost); spec advisors and Argon seats stay.

    Owner override 2026-11-20: the routine verifier alone returns to the Claude Agent provider
    (`claude-agent/haiku`); every other seat stays off it.
    """

    CLAUDE_AGENT_PERMITTED = ("gentle-ai-verify-routine",)

    def seat(self, name):
        return AGENTS[name]["model"], AGENTS[name].get("variant")

    @staticmethod
    def claude_agent_users(agents):
        return [n for n, a in agents.items() if str(a.get("model", "")).startswith("claude-agent/")]

    def test_orchestrator_planner_and_pms_use_the_current_seats(self):
        self.assertEqual(self.seat("gentle-orchestrator"), ("opencode-go/deepseek-v4.1-flash", "high"))
        self.assertEqual(self.seat("planner"), ("opencode/hy4-flash-free", "high"))
        for name in ("pm-odd", "pm-systematic"):
            self.assertEqual(self.seat(name), ("opencode-go/muse-spark-1.3-contributor", None), name)

    def test_routine_verifier_is_haiku_again(self):
        seat = AGENTS["gentle-ai-verify-routine"]
        self.assertEqual((seat["model"], seat.get("variant")), ("claude-agent/haiku", "high"))
        self.assertIn("claude-agent/haiku", seat["prompt"])
        self.assertNotIn("gpt-6-luna", seat["prompt"] + seat["description"])

    def test_only_the_routine_verifier_uses_the_claude_agent_provider_and_planner_explore_is_gone(self):
        self.assertEqual(self.claude_agent_users(AGENTS), list(self.CLAUDE_AGENT_PERMITTED))
        self.assertNotIn("planner-explore", AGENTS)

    def test_positive_control_a_second_claude_agent_seat_is_detected(self):
        agents = copy.deepcopy(AGENTS)
        agents["planner"]["model"] = "claude-agent/sonnet"
        self.assertNotEqual(self.claude_agent_users(agents), list(self.CLAUDE_AGENT_PERMITTED))
        self.assertIn("planner", self.claude_agent_users(agents))

    def test_only_the_routine_verifier_claude_agent_fallback_chain_exists(self):
        self.assertEqual([k for k in FALLBACK["fallbackModels"] if k.startswith("claude-agent/")],
                         ["claude-agent/haiku"])


INVENTORY_NEEDLES = {
    "advisor-spec-pre": (
        "occurrence inventory",
        "check coverage per rule",
        "ONE `advisor-evidence` request",
        "report every unchanged occurrence of a changed rule as unmet",
        "if the inventory is missing or incomplete",
        "make ONE `advisor-evidence` request that searches all occurrences",
        "within at most 2 requests per advice request",
    ),
    "planner": (
        "supply the occurrence inventory",
        "each occurrence path and line across the relevant surfaces",
    ),
}
SPEC_INVENTORY_NEEDLES = (
    "the brief must also carry the occurrence inventory",
    "each occurrence `path:line` across the relevant surfaces",
    "check coverage per rule",
)


def inventory_gaps(text, needles):
    return [needle for needle in needles if needle not in text]


class OccurrenceInventory(unittest.TestCase):
    """Q157 T6b: the changed-rule occurrence inventory reaches every advising surface."""

    def test_advisor_spec_pre_checks_coverage_and_requests_once(self):
        prompt = AGENTS["advisor-spec-pre"]["prompt"]
        self.assertEqual(inventory_gaps(prompt, INVENTORY_NEEDLES["advisor-spec-pre"]), [])
        for preserved in ("advisor-evidence", "at most 2", "Advice is evidence, never approval"):
            self.assertIn(preserved, prompt)

    def test_planner_prompt_supplies_the_inventory(self):
        self.assertEqual(
            inventory_gaps(AGENTS["planner"]["prompt"], INVENTORY_NEEDLES["planner"]), []
        )

    def test_pm_handoff_spec_and_mirror_require_the_inventory_in_the_brief(self):
        for relative in (
            "docs/specs/pm-handoff.md",
            "global-config/skills/pm-handoff/SKILL.md",
        ):
            with self.subTest(path=relative):
                text = (REPO / relative).read_text(encoding="utf-8")
                self.assertEqual(inventory_gaps(text, SPEC_INVENTORY_NEEDLES), [])

    def test_removing_an_inventory_needle_is_detected(self):
        for name, needles in INVENTORY_NEEDLES.items():
            prompt = AGENTS[name]["prompt"]
            for needle in needles:
                with self.subTest(agent=name, needle=needle):
                    self.assertEqual(prompt.count(needle), 1)
                    mutated = prompt.replace(needle, "removed clause", 1)
                    self.assertIn(needle, inventory_gaps(mutated, needles))


if __name__ == "__main__":
    unittest.main()
