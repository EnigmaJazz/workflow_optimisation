"""Q181 (D41): every plan and review consumer carries the `Threat model:` rule.

Run: python3 -m unittest tests/test_q181_threat_model.py -v
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSEMBLER = ROOT / "global-config" / "prompts" / "gentle-orchestrator" / "assemble-orchestrator-prompt.py"
FILES = (
    "global-config/AGENTS.md",
    "WORKFLOW.md",
    "global-config/skills/workflow-route/SKILL.md",
    "global-config/skills/workflow-odd-secure/SKILL.md",
)
MARKERS = ("`Threat model:`", "OUT_OF_SCOPE", "D41")
REVIEW_GATE = "No review round (Codex or native) starts on a unit without a resolved threat model."
NATIVE_RULE = "confirmed in the plan or tracker before native START, and provider prompts and verdicts stay unedited"


def missing_markers(text):
    phrases = MARKERS + (REVIEW_GATE, NATIVE_RULE)
    return [phrase for phrase in phrases if phrase not in text]


def surfaces():
    found = {name: (ROOT / name).read_text(encoding="utf-8") for name in FILES}
    assembled = subprocess.run([sys.executable, str(ASSEMBLER)], capture_output=True, text=True, check=True)
    found["assembled orchestrator prompt"] = assembled.stdout
    return found


class ThreatModelRuleTests(unittest.TestCase):
    def test_every_surface_carries_the_d41_markers(self):
        for name, text in surfaces().items():
            with self.subTest(surface=name):
                self.assertEqual(missing_markers(text), [])

    def test_positive_control_a_surface_without_the_rule_is_detected(self):
        text = surfaces()["WORKFLOW.md"]
        self.assertIn("`Threat model:`", missing_markers(text.replace("`Threat model:`", "`Risk:`")))

    def test_negative_control_reversed_gates_keep_markers_but_are_detected(self):
        found = surfaces()
        reversed_gate = found["WORKFLOW.md"].replace("No review round (Codex or native) starts", "A review round (Codex or native) starts")
        self.assertEqual([m for m in MARKERS if m not in reversed_gate], [])
        self.assertIn(REVIEW_GATE, missing_markers(reversed_gate))
        for old, new in (
            ("provider prompts and verdicts stay unedited", "provider prompts may be edited"),
            ("confirmed in the plan or tracker before native START, and ", ""),
        ):
            edited = found["WORKFLOW.md"].replace(old, new)
            with self.subTest(native_mutation=old):
                self.assertEqual([m for m in MARKERS if m not in edited], [])
                self.assertIn(NATIVE_RULE, missing_markers(edited))


if __name__ == "__main__":
    unittest.main()
