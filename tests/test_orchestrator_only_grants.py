"""Pin the grants of the host tools that only the orchestrator has.

`host_git_read` and `host_service_logs` return repository content and service logs.
The `host_chain_*` tools change staging chain records in the broker (Q108), and
`host_stage_rework` returns a READY stage of the orchestrator for rework (Q201).
Each is `allow` for gentle-orchestrator, `deny` globally, and has no grant in any other agent.
"""

import json
import unittest
from fnmatch import fnmatchcase
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = (
    "host_git_read",
    "host_service_logs",
    "host_chain_create",
    "host_chain_attach",
    "host_chain_status",
    "host_stage_rework",
)
ORCHESTRATOR = "gentle-orchestrator"


def load_config():
    return json.loads((ROOT / "global-config" / "opencode.json").read_text(encoding="utf-8"))


def effective(config, name, tool):
    """The last matching rule wins; agent rules come after the global rules."""
    decision = None
    for rules in (config["permission"], config["agent"][name].get("permission", {})):
        for pattern, value in rules.items():
            if fnmatchcase(tool, pattern):
                decision = value
    return decision


def grants(config, tool):
    """Each agent whose effective decision is not `deny`, with that decision."""
    decisions = {name: effective(config, name, tool) for name in config["agent"]}
    return {name: value for name, value in decisions.items() if value != "deny"}


class OrchestratorOnlyGrantTests(unittest.TestCase):
    def test_explicit_decisions(self):
        config = load_config()
        for tool in TOOLS:
            with self.subTest(tool=tool):
                self.assertEqual(config["permission"].get(tool), "deny")
                self.assertEqual(config["agent"][ORCHESTRATOR]["permission"].get(tool), "allow")

    def test_only_the_orchestrator_is_effectively_allowed(self):
        for tool in TOOLS:
            with self.subTest(tool=tool):
                self.assertEqual(grants(load_config(), tool), {ORCHESTRATOR: "allow"})

    def test_a_later_wildcard_changes_the_effective_decision(self):
        for tool in TOOLS:
            for name, value in ((ORCHESTRATOR, "ask"), (ORCHESTRATOR, "deny"), ("explore", "ask"), ("explore", "allow")):
                with self.subTest(tool=tool, agent=name, value=value):
                    config = load_config()
                    config["agent"][name]["permission"][f"{tool[:-2]}*"] = value
                    self.assertNotEqual(grants(config, tool), {ORCHESTRATOR: "allow"})


if __name__ == "__main__":
    unittest.main()
