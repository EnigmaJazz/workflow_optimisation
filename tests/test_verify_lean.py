"""Q180/Q182: the lean-route verifier seat (``gentle-ai-verify-lean``).

``gentle-ai-verify-lean`` runs read-only candidate checks on ``glm-5.3-flash``,
and may dispatch ``explore`` so detailed code reading is delegated rather than
done inline. Mutation proofs for a claimed fix happen in a disposable copy,
never in the candidate under verification.

Only the orchestrator may reach it. ``frontend-dev-premium`` carries a
``"*": "ask"`` wildcard, so without an explicit deny it could reach the seat
outside the permitted dispatcher.

Run: python3 -m unittest tests/test_verify_lean.py -v
"""

import copy
import fnmatch
import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG = json.loads((REPO / "global-config" / "opencode.json").read_text(encoding="utf-8"))
AGENTS = CONFIG["agent"]
LEAN = "gentle-ai-verify-lean"
EXPLORE = "gentle-ai-explore"
WORKER = "gentle-ai-worker"
LEAN_TASK_MAP = {"*": "deny", "explore": "allow", "stage-review": "deny"}
EXPECTED_DISPATCHERS = {"gentle-orchestrator"}
ADAPTER_MARKER = "## USER-OWNED MAGIC CONTEXT ADAPTER — HIGHER PRECEDENCE"
SEARCH_MARKER = "<!-- user:subagent-search-contract -->"
EXPECTED_LEAN_TOOLS = {
    "bash": False,
    "edit": False,
    "read": True,
    "task": True,
    "write": False,
    "sandbox_read": True,
    "sandbox_list": True,
    "sandbox_grep": True,
    "sandbox_diff": True,
    "sandbox_bash": True,
    "sandbox_edit": False,
    "sandbox_write": False,
    "sandbox_apply_patch": False,
    "sandbox_apply": False,
    "sandbox_copy_in": False,
    "sandbox_copy_out": False,
    "sandbox_discard": False,
    "sandbox_finish": False,
    "grep": False,
}
EXPECTED_LEAN_PERMISSION = {
    "edit": "deny",
    "write": "deny",
    "sandbox_read": "allow",
    "sandbox_list": "allow",
    "sandbox_grep": "allow",
    "sandbox_diff": "allow",
    "sandbox_bash": "allow",
    "sandbox_edit": "deny",
    "sandbox_write": "deny",
    "sandbox_apply_patch": "deny",
    "sandbox_apply": "deny",
    "sandbox_copy_in": "deny",
    "sandbox_copy_out": "deny",
    "sandbox_discard": "deny",
    "sandbox_finish": "deny",
    "bash": "deny",
    "ctx_memory": "allow",
    "grep": "deny",
    "task": LEAN_TASK_MAP,
}

PROMPT_NEEDLES = (
    "full test suite",
    "the verifier manifest check (`python3 scripts/verifier_manifest.py check`)",
    "`git diff --numstat`",
    "The candidate is strictly read-only",
    "disposable",
    "must never be applied",
    "discard the copy",
    "removed protections",
    "O_NONBLOCK",
    "Call `explore`",
    "never claim an unperformed check",
    "<!-- user:subagent-search-contract -->",
)


def dispatch_capable(agent):
    """A seat can dispatch at all unless its ``task`` tool is explicitly false."""
    return (agent.get("tools") or {}).get("task") is not False


def resolved_effect(agent, target=LEAN):
    """The rule a dispatch to ``target`` resolves to, the way the runtime resolves it.

    A scalar ``permission.task`` applies to every target. A mapping is an ordered rule list:
    every key is a glob, and the LAST matching rule wins (which is why ``*-astra`` must come
    last). An agent with no ``permission.task`` inherits the permissive default.
    """
    task = (agent.get("permission") or {}).get("task")
    if isinstance(task, str):
        return task
    if not isinstance(task, dict):
        return "allow"
    effect = "allow"
    for pattern, rule in task.items():
        if fnmatch.fnmatchcase(target, pattern):
            effect = rule
    return effect


class SeatShape(unittest.TestCase):
    def test_seat_is_glm_flash_high_and_listed(self):
        seat = AGENTS[LEAN]
        self.assertEqual(seat["model"], "opencode-go/glm-5.3-flash")
        self.assertEqual(seat.get("variant"), "high")
        self.assertIs(seat["hidden"], False)
        self.assertEqual(seat["mode"], "subagent")

    def test_surface_is_read_only_with_sandbox_bash_and_explore_task_grant(self):
        self.assertEqual(AGENTS[LEAN]["tools"], EXPECTED_LEAN_TOOLS)
        self.assertEqual(AGENTS[LEAN]["permission"], EXPECTED_LEAN_PERMISSION)


class DispatcherCeiling(unittest.TestCase):
    def test_only_the_two_coordinators_resolve_to_allow(self):
        allowed = {
            name
            for name, agent in AGENTS.items()
            if dispatch_capable(agent) and resolved_effect(agent) == "allow"
        }
        self.assertEqual(allowed, EXPECTED_DISPATCHERS)

    def test_every_other_dispatch_capable_seat_resolves_to_deny(self):
        not_denied = {
            name: resolved_effect(agent)
            for name, agent in AGENTS.items()
            if name not in EXPECTED_DISPATCHERS
            and dispatch_capable(agent)
            and resolved_effect(agent) != "deny"
        }
        self.assertEqual(not_denied, {})

    def test_resolver_controls_last_glob_wins_and_scalars_apply(self):
        self.assertEqual(resolved_effect({"permission": {"task": "ask"}}), "ask")
        self.assertEqual(resolved_effect({"permission": {"task": {LEAN: "deny", "gentle-ai-*": "allow"}}}), "allow")
        self.assertEqual(resolved_effect({"permission": {"task": {"*": "allow", LEAN: "deny"}}}), "deny")
        self.assertEqual(resolved_effect({"permission": {"task": {"*": "ask"}}}), "ask")

    def test_frontend_dev_premium_is_explicitly_denied_despite_its_ask_wildcard(self):
        premium = AGENTS["frontend-dev-premium"]
        self.assertEqual(premium["permission"]["task"]["*"], "ask")
        self.assertEqual(resolved_effect(premium), "deny")

    def test_removing_that_explicit_deny_reopens_the_hole(self):
        mutated = copy.deepcopy(AGENTS)
        del mutated["frontend-dev-premium"]["permission"]["task"][LEAN]
        self.assertEqual(resolved_effect(mutated["frontend-dev-premium"]), "ask")
        self.assertNotEqual(
            resolved_effect(mutated["frontend-dev-premium"]),
            "deny",
            "the explicit deny must be what holds frontend-dev-premium out",
        )


class Consistency(unittest.TestCase):
    def test_memory_policy_and_sandbox_bash_agree_with_the_tool_surface(self):
        seat = AGENTS[LEAN]
        self.assertEqual(seat["permission"]["ctx_memory"], "allow")
        self.assertIs(seat["tools"]["sandbox_bash"], True)
        self.assertEqual(seat["permission"]["sandbox_bash"], "allow")


class PromptDuties(unittest.TestCase):
    def test_prompt_states_every_duty(self):
        prompt = AGENTS[LEAN]["prompt"]
        for needle in PROMPT_NEEDLES:
            with self.subTest(needle=needle):
                self.assertIn(needle, prompt)

    def test_prompt_carries_the_shared_verifier_trailer_verbatim(self):
        lean_prompt = AGENTS[LEAN]["prompt"]
        explore_prompt = AGENTS[EXPLORE]["prompt"]
        worker_prompt = AGENTS[WORKER]["prompt"]
        search_trailer = explore_prompt[explore_prompt.index(SEARCH_MARKER):]
        self.assertTrue(
            lean_prompt.endswith(search_trailer),
            "the search-contract trailer must be copied verbatim from gentle-ai-explore",
        )
        lean_adapter = lean_prompt[lean_prompt.index(ADAPTER_MARKER):lean_prompt.index(SEARCH_MARKER)]
        worker_adapter = worker_prompt[worker_prompt.index(ADAPTER_MARKER):worker_prompt.index(SEARCH_MARKER)]
        explore_adapter = explore_prompt[explore_prompt.index(ADAPTER_MARKER):explore_prompt.index(SEARCH_MARKER)]
        self.assertEqual(
            lean_adapter,
            worker_adapter,
            "the non-reader Magic Context adapter must match gentle-ai-worker verbatim",
        )
        self.assertNotEqual(
            lean_adapter,
            explore_adapter,
            "non-reader gentle-ai-verify-lean must differ from reader gentle-ai-explore adapter",
        )


if __name__ == "__main__":
    unittest.main()
