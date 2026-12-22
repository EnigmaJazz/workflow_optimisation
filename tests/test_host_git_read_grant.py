"""Pin the grant of the read-only sandbox tool `host_git_read`.

The tool returns repository content (diff, log, show), so only the orchestrator has it:
`allow` for gentle-orchestrator, `deny` globally, and no grant in any other agent.
"""

import json
import unittest
from fnmatch import fnmatchcase
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = "host_git_read"
ORCHESTRATOR = "gentle-orchestrator"


def load_config():
    return json.loads((ROOT / "global-config" / "opencode.json").read_text(encoding="utf-8"))


def effective(config, name):
    """The last matching rule wins; agent rules come after the global rules."""
    decision = None
    for rules in (config["permission"], config["agent"][name].get("permission", {})):
        for pattern, value in rules.items():
            if fnmatchcase(TOOL, pattern):
                decision = value
    return decision


def grants(config):
    """Each agent whose effective decision is not `deny`, with that decision."""
    decisions = {name: effective(config, name) for name in config["agent"]}
    return {name: value for name, value in decisions.items() if value != "deny"}


class HostGitReadGrantTests(unittest.TestCase):
    def test_explicit_decisions(self):
        config = load_config()
        self.assertEqual(config["permission"].get(TOOL), "deny")
        self.assertEqual(config["agent"][ORCHESTRATOR]["permission"].get(TOOL), "allow")

    def test_only_the_orchestrator_is_effectively_allowed(self):
        self.assertEqual(grants(load_config()), {ORCHESTRATOR: "allow"})

    def test_a_later_wildcard_changes_the_effective_decision(self):
        for name, value in ((ORCHESTRATOR, "ask"), (ORCHESTRATOR, "deny"), ("explore", "ask"), ("explore", "allow")):
            with self.subTest(agent=name, value=value):
                config = load_config()
                config["agent"][name]["permission"]["host_git_*"] = value
                self.assertNotEqual(grants(config), {ORCHESTRATOR: "allow"})


if __name__ == "__main__":
    unittest.main()
