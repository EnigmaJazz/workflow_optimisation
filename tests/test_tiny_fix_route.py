"""Contract checks for the tiny-fix escalation tripwire.

No plugin enforces the limits. The dispatcher applies them from the "Tiny-fix
limits" section of WORKFLOW.md, so these tests pin that text.
"""

import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

try:
    from test_model_independence import model_family
except ImportError:  # package-style `python3 -m unittest tests.test_tiny_fix_route`
    from tests.test_model_independence import model_family

try:
    from tests.orchestrator_prompt import orchestrator_prompt
except ImportError:  # run as a script from tests/
    from orchestrator_prompt import orchestrator_prompt

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / "WORKFLOW.md"
ASSEMBLER = ROOT / "global-config" / "prompts" / "gentle-orchestrator" / "assemble-orchestrator-prompt.py"
CONFIG = ROOT / "global-config" / "opencode.json"
PROMPT_TEST = ROOT / "tests" / "test_orchestrator_prompt_source.py"


LIMITS_ANCHOR = "workflow.tiny-fix-tripwire"
EXECUTABLE_EXTENSIONS = (
    "sh bash zsh fish py pl rb js mjs cjs ts tsx jsx ps1 bat cmd exe com bin jar wasm".split()
)
LIMITS = (
    "These limits are the source of truth for the one-way tripwire.",
    "It has more than 20 authored changed lines.",
    "It touches more than 2 files.",
    "It adds or deletes a file.",
    "It writes an executable file: content with a shebang line, or one of these extensions: "
    + ", ".join(f"`.{ext}`" for ext in EXECUTABLE_EXTENSIONS) + ".",
    "No plugin enforces these limits. The dispatcher applies them.",
)
DENYLIST = {
    "verify-workflow.sh", "global-config/opencode.json", "global-config/systematic.jsonc",
    "global-config/plugins/**", "**/permissions/**", "**/auth/**", "**/crypto/**", "**/public-api/**",
}


def tiny_fix_limit_gaps(workflow):
    """Return the limits that the anchored "Tiny-fix limits" text does not state."""
    begin, end = (f"<!-- workflow:anchor {LIMITS_ANCHOR}:{edge} -->" for edge in ("begin", "end"))
    if workflow.count(begin) != 1 or workflow.count(end) != 1:
        return ["anchor missing or repeated"]
    section = workflow.split(begin)[1].split(end)[0]
    gaps = [limit for limit in LIMITS if limit not in section]
    row = next((line for line in section.splitlines() if "denylisted path" in line), "")
    if set(re.findall(r"`([^`]+)`", row)) != DENYLIST:
        gaps.append("denylist")
    return gaps


def tiny_fix_writer_contract_gaps(workflow, config):
    """Return route/model-independence gaps for each tiny-fix dispatcher."""
    agents = config.get("agent", {})
    dispatchers = (
        ("orchestrator", "gentle-orchestrator", "gentle-ai-worker"),  # Q182 U2: direct lean writer
    )
    gaps = []
    for dispatcher, agent_name, writer_name in dispatchers:
        if f"{dispatcher} dispatch" not in workflow or f"`{writer_name}`" not in workflow:
            gaps.append((dispatcher, "route mapping missing"))
            continue
        dispatcher_model = agents.get(agent_name, {}).get("model", "")
        writer_model = agents.get(writer_name, {}).get("model", "")
        if not dispatcher_model or not writer_model:
            gaps.append((dispatcher, "configured model missing"))
            continue
        dispatcher_family = model_family(dispatcher_model)
        writer_family = model_family(writer_model)
        if not dispatcher_family or not writer_family:
            gaps.append((dispatcher, "model family not proven"))
        elif dispatcher_family == writer_family:
            gaps.append((dispatcher, f"same model family: {dispatcher_model}"))
    if "ROUTER-LOG.md" not in workflow or "authorized paths" not in workflow:
        gaps.append(("ROUTER-LOG", "writer path requirement missing"))
    if "tracker `## Log` entry" not in workflow or "part of the sanctioned tracker update" not in workflow:
        gaps.append(("PM tracker", "sanctioned Log update missing"))
    return gaps


def assert_pm_trace_contract(source):
    required_phrases = (
        "verifies the in-project traces",
        "`ROUTER-LOG.md` row",
        "tracker `## Log` entry",
    )
    source = source.casefold()
    missing = [phrase.casefold() for phrase in required_phrases if phrase.casefold() not in source]
    if missing:
        raise AssertionError(f"PM trace contract is missing: {missing}")


class TinyFixTripwireContract(unittest.TestCase):
    def test_pm_trace_obligation_is_limited_to_in_project_evidence(self):
        sources = (
            (ROOT / "WORKFLOW.md").read_text(encoding="utf-8"),
            (ROOT / "global-config" / "skills" / "workflow-odd-secure" / "references" / "odd-and-review.md").read_text(encoding="utf-8"),
            (ROOT / "global-config" / "skills" / "workflow-route" / "SKILL.md").read_text(encoding="utf-8"),
            (ROOT / "global-config" / "skills" / "workflow-odd-secure" / "SKILL.md").read_text(encoding="utf-8"),
        )
        phrase = "verifies the in-project traces"
        for source in sources:
            with self.subTest(source=source[:80]):
                assert_pm_trace_contract(source)
                self.assertIn(phrase, source)
                with self.assertRaisesRegex(AssertionError, "PM trace contract"):
                    assert_pm_trace_contract(source.replace(phrase, "removed trace wording"))

        source = sources[0]
        self.assertIn(phrase, source)
        with self.assertRaisesRegex(AssertionError, "PM trace contract"):
            assert_pm_trace_contract(source.replace(phrase, "removed trace wording"))

    def test_dispatcher_specific_writer_families_and_artifact_paths(self):
        workflow = (ROOT / "WORKFLOW.md").read_text(encoding="utf-8")
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
        self.assertEqual(tiny_fix_writer_contract_gaps(workflow, config), [])

    def test_orchestrator_same_family_writer_positive_control(self):
        workflow = (ROOT / "WORKFLOW.md").read_text(encoding="utf-8")
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
        config["agent"]["gentle-ai-worker"]["model"] = config["agent"]["gentle-orchestrator"]["model"]
        gaps = tiny_fix_writer_contract_gaps(workflow, config)
        self.assertTrue(
            any(dispatcher == "orchestrator" and "same model family" in reason for dispatcher, reason in gaps),
            f"same-family orchestrator writer was not detected: {gaps}",
        )

    def test_limits_are_stated_in_the_workflow(self):
        self.assertEqual(tiny_fix_limit_gaps(WORKFLOW.read_text(encoding="utf-8")), [])

    def test_prompt_assembler_test_constant_and_embedded_prompt_match(self):
        assembled = subprocess.run([sys.executable, str(ASSEMBLER)], check=True, capture_output=True).stdout
        embedded = orchestrator_prompt(CONFIG).encode("utf-8")
        source = PROMPT_TEST.read_text(encoding="utf-8")
        expected = re.search(r'CURRENT_PROMPT_SHA256 = "([0-9a-f]{64})"', source)
        self.assertIsNotNone(expected, "prompt source test hash constant is missing")
        self.assertEqual(hashlib.sha256(assembled).hexdigest(), expected.group(1))
        self.assertEqual(embedded, assembled, "embedded prompt differs from assembler bytes")


class PositiveControl(unittest.TestCase):
    def test_each_changed_limit_is_detected(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        for limit in LIMITS:
            with self.subTest(limit=limit):
                self.assertEqual(tiny_fix_limit_gaps(workflow.replace(limit, "changed")), [limit])
        self.assertEqual(tiny_fix_limit_gaps(workflow.replace(", `**/auth/**`", "")), ["denylist"])
        self.assertEqual(tiny_fix_limit_gaps(workflow.replace(LIMITS_ANCHOR, "gone")), ["anchor missing or repeated"])


if __name__ == "__main__":
    unittest.main()
