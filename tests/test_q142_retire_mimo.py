"""Regression checks for retiring mimo-v2.6-flash from runtime configuration."""

import json
import re
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parent.parent
RETIRED_MODEL = "mimo-v2.6-flash"
CONFIG_FILES = (
    REPO / "global-config" / "opencode.json",
    REPO / "global-config" / "systematic.jsonc",
    REPO / "global-config" / "rate-limit-fallback.json",
)


def _scan(text):
    """Return each exact occurrence of the retired model identifier."""
    return [match.start() for match in re.finditer(re.escape(RETIRED_MODEL), text)]


def _strip_jsonc_comments(text):
    """Remove JSONC comments while preserving quoted strings."""
    output = []
    index = 0
    in_string = False
    escaped = False
    while index < len(text):
        char = text[index]
        if in_string:
            output.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
        elif char == '"':
            in_string = True
            output.append(char)
            index += 1
        elif text.startswith("//", index):
            newline = text.find("\n", index)
            if newline < 0:
                break
            output.append("\n")
            index = newline + 1
        elif text.startswith("/*", index):
            end = text.find("*/", index + 2)
            if end < 0:
                raise ValueError("unterminated JSONC block comment")
            output.extend("\n" for char in text[index:end + 2] if char == "\n")
            index = end + 2
        else:
            output.append(char)
            index += 1
    return "".join(output)


def _load_jsonc(path):
    text = _strip_jsonc_comments(path.read_text(encoding="utf-8"))
    return json.loads(re.sub(r",\s*([}\]])", r"\1", text))


class RetireMimoTests(unittest.TestCase):
    def test_retired_identifier_is_absent_and_scanner_has_positive_control(self):
        synthetic = '{"model": "opencode-go/mimo-v2.6-flash"}'
        self.assertTrue(_scan(synthetic), "scanner failed its synthetic positive control")
        for path in CONFIG_FILES:
            with self.subTest(path=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertEqual(_scan(text), [], f"retired model still occurs in {path}")

    def test_every_fallback_chain_is_a_nonempty_list(self):
        fallback = json.loads(CONFIG_FILES[2].read_text(encoding="utf-8"))
        for group_name in ("fallbackModels", "agentFallbackModels", "providerFallbacks"):
            for chain_name, chain in fallback[group_name].items():
                with self.subTest(group=group_name, chain=chain_name):
                    self.assertIsInstance(chain, list)
                    self.assertTrue(chain, f"empty fallback chain: {group_name}.{chain_name}")
        self.assertTrue(fallback["fallbackModel"], "empty global fallbackModel chain")

    def test_advisor_and_planner_models_match_the_approved_seats(self):
        agents = json.loads(CONFIG_FILES[0].read_text(encoding="utf-8"))["agent"]
        systematic = _load_jsonc(CONFIG_FILES[1])["agents"]

        pre = agents["advisor-integration-pre"]
        self.assertEqual(pre["model"], "opencode-go/longcat-2.0")
        self.assertNotIn("variant", pre)

        reviewer = systematic["project-standards-reviewer"]
        self.assertEqual(reviewer["model"], "opencode-go/muse-spark-1.3-contributor")

        planner = agents["planner"]
        self.assertEqual(planner["model"], "opencode/hy4-flash-free")
        self.assertEqual(planner.get("variant"), "high")


if __name__ == "__main__":
    unittest.main()
