"""The orchestrator prompt says when to read Engram, not only that it may."""
import pathlib
import unittest
try:
    from tests.orchestrator_prompt import orchestrator_prompt
except ImportError:  # run as a script from tests/
    from orchestrator_prompt import orchestrator_prompt

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROMPT = orchestrator_prompt()

TRIGGERS = (
    "- When to read Engram:",
    "(1) at the start of each dispatched unit, search for its queue ID",
    "(2) when the brief refers to earlier work or a decision that Magic Context does not hold",
    "(3) before you report a blocker or retry a failed approach, search for the error or its cause",
    "Call `engram_mem_current_project` first and pass the `project` it returns",
    "Never guess a project name",
    "do not search all projects",
)


def missing(prompt):
    return [t for t in TRIGGERS if t not in prompt]


class EngramReadTriggers(unittest.TestCase):
    def test_deployed_orchestrator_prompt_names_every_trigger(self):
        self.assertEqual(missing(PROMPT), [])

    def test_positive_control_detects_a_removed_trigger(self):
        for trigger in TRIGGERS:
            with self.subTest(trigger=trigger):
                self.assertEqual(missing(PROMPT.replace(trigger, "", 1)), [trigger])


if __name__ == "__main__":
    unittest.main()
