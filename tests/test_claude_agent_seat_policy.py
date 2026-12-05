"""Claude Agent seat policy: only the routine verifier uses the claude-agent provider.

Run: python3 -m unittest tests/test_claude_agent_seat_policy.py -v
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

SOL, LUNA = "openai/gpt-6.2-sol", "openai/gpt-6-luna"
EVIDENCE_MODEL = "opencode-go/muse-spark-1.3-contributor"
MUTATION = ("edit", "write", "bash", "sandbox_apply", "sandbox_copy_in", "sandbox_copy_out", "sandbox_discard", "sandbox_finish",
            "host_plan_write", "host_gate_verdict", "host_task_mark", "ctx_memory")


def allowed_mutations(name):
    permission = AGENTS[name].get("permission", {})
    return [tool for tool in MUTATION if permission.get(tool) not in (None, "deny")]



class SeatsRevertedFromClaudeAgent(unittest.TestCase):
    """Owner decision 2026-11-01: the Q94 Claude Agent seat trial is reverted (usage cost); Argon seats stay.

    Owner override 2026-11-20: the routine verifier alone returns to the Claude Agent provider
    (`claude-agent/haiku`); every other seat stays off it.
    """

    CLAUDE_AGENT_PERMITTED = ("gentle-ai-verify-routine",)

    def seat(self, name):
        return AGENTS[name]["model"], AGENTS[name].get("variant")

    @staticmethod
    def claude_agent_users(agents):
        return [n for n, a in agents.items() if str(a.get("model", "")).startswith("claude-agent/")]

    def test_orchestrator_uses_the_current_seat(self):
        self.assertEqual(self.seat("gentle-orchestrator"), ("opencode-go/deepseek-v4.1-flash", "high"))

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
        agents["gentle-orchestrator"]["model"] = "claude-agent/sonnet"
        self.assertNotEqual(self.claude_agent_users(agents), list(self.CLAUDE_AGENT_PERMITTED))
        self.assertIn("gentle-orchestrator", self.claude_agent_users(agents))

    def test_only_the_routine_verifier_claude_agent_fallback_chain_exists(self):
        self.assertEqual([k for k in FALLBACK["fallbackModels"] if k.startswith("claude-agent/")],
                         ["claude-agent/haiku"])
