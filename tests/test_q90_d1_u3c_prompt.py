"""Q90-D1 U3c: the last trims, and the three Codex findings on U3.

Run: python3 -m unittest tests.test_q90_d1_u3c_prompt
"""

import unittest
from pathlib import Path

try:
    from tests.orchestrator_prompt import orchestrator_prompt
except ImportError:  # run as a script from tests/
    from orchestrator_prompt import orchestrator_prompt

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "global-config" / "prompts" / "gentle-orchestrator" / "base.md"
OLD_LINES = ROOT / "tests" / "fixtures" / "q90-d1-u3c-old-lines.txt"
REFERENCE = ROOT / "global-config" / "skills" / "workflow-odd-secure" / "references" / "odd-and-review.md"

C1 = 'in that order, without the user asking for a workflow, a plan or task tracking.'
C2 = '- The active persona and output style control direct conversation with the user only, within the limits of Owner Reporting.'
C4_OPEN = 'The `gentle-orchestrator` is a strictly read-only technical lead.'
C4_BULLET = '- There is no direct-inline implementation route. Tests, builds, installs, formatters, Git mutation, tracker and router-log writes, and project commands are executor work, except the fixed host tools below.'
C5 = 'Writer dispatch is direct: no coordinator seat sits between the orchestrator and the writer, whatever the user asks. A tiny fix uses the same writer route, and a read-only request starts no writer.'
C6 = 'to that same writer role in a fresh Task session on the installed base, because'
C7 = 'The lean route has no advice phase and no planning seat. Never dispatch an advice or planning seat for a unit.'
C8 = '- **Codex diff review (Q195).** Follow the Tier 5 contract, step "Send to Codex": one `host_codex_review` call after the native review approves the post-correction candidate, when the budget of the unit owes it.'
C9 = 'A design lane returns its result to the orchestrator and dispatches no writer. The orchestrator dispatches `frontend-apply` (or `frontend-apply-local`) directly as the one writer of the unit, then `gentle-ai-verify-lean`.'
DRAFT = '- Draft plan documents only through the ask-gated `host_plan_write`; never code or configuration.'
TESTRUN = '- `host_test_run` is not implemented in the current surface and remains inert until the host tool ships; it never grants authority today and does not relax the delegation rules in this prompt. When it ships, it runs only narrowly defined, pre-registered tests, never arbitrary caller argv, pipes, redirects or shell. A failed or unavailable test run is evidence, never permission to widen authority.'
ORCA = '- When a turn starts from an Orca dispatch, report to the coordinator only through `host_orca_report`, with the terminal, `taskId` and `dispatchId` from the dispatch preamble. Use `ask` for a question that it must answer (`body`), `heartbeat` during long work (`subject`, `phase`), and `worker_done` exactly once, before the turn ends, when the work is finished, blocked or failed (`subject`, `body`, `outcome`: `succeeded`, `failed` if blocked). Always send `worker_done`: the coordinator does not see chat. A `body` is one line. The first sentence gives the result, not what you read or did. Put one fact in each sentence, 25 words maximum, with no semicolon. Do not join facts with a comma or "and": write "Tests pass. The commit is abc1234." Give only the identifiers that the brief asks for. Never invent or guess the identifiers. Without an Orca dispatch preamble, do not call `host_orca_report`.'
C13 = 'The Magic Context mirror is SUSPENDED until its deterministic host tool exists. Do not write it, read it back or check its hash. The repository tracker is the record. A missing mirror never blocks a task.'
ONE_TIME = (C1, C2, C4_OPEN, C4_BULLET, C5, C6, C7, C8, C9, DRAFT, TESTRUN, ORCA)
GONE = (
    'Tier 2 runs the host test suite. Native review follows where the route requires it, then Codex reviews the diff.',
    'Run a provider-issued lifecycle command only through the exact provider-returned fixed tool',
    "Organic Driven Development (ODD) is this orchestrator's predefined workflow for every request.",
    'define reply voice and conversation language.',
    'Keep synthesis short by default: decision, outcome, next action.',
    'Read-only is an authority boundary, not a reasoning-depth boundary.\n\n- It may classify',
    'every project mutation and every execution',
    'send every fix cycle to that same writer',
    'starting a fresh Task session of that same writer role',
    'the orchestrator plans, Tier 2 and Codex check the plan, one writer implements',
    'gives the inputs, the order and the refusal rules.',
    'A design lane returns its design result',
    'The orchestrator passes the useful facts in sub-agent briefs.',
    'through the allow-gated `host_test_run` fixed tool',
    'even when the owner is also told in chat',
)
REMOVED_HEADINGS = (
    "### Organic Driven Development Is The Default Workflow (MANDATORY)",
    "### Identity Contract",
)


class LastTrims(unittest.TestCase):
    def test_each_new_text_is_there_one_time(self):
        prompt = orchestrator_prompt()
        self.assertEqual([(t, prompt.count(t)) for t in ONE_TIME if prompt.count(t) != 1], [])

    def test_each_old_text_is_gone(self):
        prompt = orchestrator_prompt()
        old = OLD_LINES.read_text(encoding="utf-8")
        for needle in GONE:
            with self.subTest(needle=needle):
                self.assertNotIn(needle, prompt)
                self.assertIn(needle, old)  # positive control

    def test_the_removed_headings_are_gone(self):
        lines = orchestrator_prompt().split("\n")
        base = BASE.read_text(encoding="utf-8").split("\n")
        for heading in REMOVED_HEADINGS:
            with self.subTest(heading=heading):
                self.assertNotIn(heading, lines)
                self.assertIn(heading, base)  # positive control

    def test_the_skill_reference_states_the_suspended_mirror_below_its_title(self):
        lines = REFERENCE.read_text(encoding="utf-8").split("\n")
        self.assertEqual(lines[:4], [lines[0], "", C13, ""])
        self.assertEqual(lines.count(C13), 1)

    def test_the_delegation_pins_moved_and_the_checker_holds_them(self):
        checker = (ROOT / "verify" / "checkers" / "check-runtime-agents.cjs").read_text(encoding="utf-8")
        for needle in ("project commands are executor work, except the fixed host tools below",
                       "Every file, artifact or code mutation and every project execution is delegated"):
            with self.subTest(needle=needle):
                self.assertIn('!orchPrompt.includes("%s")' % needle, checker)
                self.assertEqual(orchestrator_prompt().count(needle), 1)


D1 = ("- Provider-issued CLI-shaped lifecycle commands do not grant shell authority. Run one only through the "
      "exact fixed tool that the provider returns or the specifically authorized delegated executor, never "
      "through a different tool or a shell substitute; otherwise STOP as blocked.")
D2 = ("The exception is the one scoped native correction that the provider authorizes: apply it, then continue "
      "only through the operations that the provider returns, with the targeted validator. It does not start a "
      "new review by itself.")
D3_NEW = "Do not mark an ODD task complete if the commit is unavailable"
D3_OLD = "commit or verified mirror is unavailable"
NATIVE_SKILL = ROOT / "global-config" / "skills" / "orchestrator-native-review" / "SKILL.md"


class CodexFindings(unittest.TestCase):
    def test_d1_the_exact_fixed_tool_rule_is_in_the_prompt_and_the_checker(self):
        self.assertEqual(orchestrator_prompt().split("\n").count(D1), 1)
        checker = (ROOT / "verify" / "checkers" / "check-runtime-agents.cjs").read_text(encoding="utf-8")
        self.assertIn('!orchPrompt.includes("%s")' % D1[2:], checker)

    def test_d2_the_normalization_rule_ends_with_the_native_correction_exception(self):
        rules = [l for l in NATIVE_SKILL.read_text(encoding="utf-8").split("\n")
                 if l.startswith("- **Normalization ordering rule**")]
        self.assertEqual(len(rules), 1)
        self.assertTrue(rules[0].endswith("never formatter-only tolerance. " + D2), rules[0][-200:])

    def test_d3_the_reference_does_not_block_on_the_suspended_mirror(self):
        text = REFERENCE.read_text(encoding="utf-8")
        self.assertEqual(text.count(D3_NEW + "; preserve the pending task"), 1)
        self.assertNotIn(D3_OLD, text)
        self.assertIn(D3_OLD, "Do not mark an ODD task complete if " + D3_OLD)
        self.assertEqual(text.count("A missing mirror never blocks a task."), 1)
        # The note is the only text about the mirror: no other line orders a mirror step.
        self.assertEqual([l for l in text.split("\n") if "mirror" in l.lower()], [C13])


if __name__ == "__main__":
    unittest.main()
