"""Durable checks for the writer-dispatcher task allowlists (Q182 U6).

Parses the tracked ``global-config/opencode.json`` and asserts that only the
allowlisted dispatcher (``gentle-orchestrator``) can reach the writers via
``permission.task``, while non-dispatchers such as ``frontend-dev`` and
``frontend-dev-premium`` deny all writers, and ``gentle-orchestrator`` grants
its required writers directly including ``gentle-ai-worker-local``.

Run: python3 -m unittest tests/test_pm_task_allowlists.py -v
"""

import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG_PATH = REPO / "global-config" / "opencode.json"

ALLOW = "allow"

# Q182 U6: only gentle-orchestrator dispatches writers (including frontend writers).
PM_ONLY_WRITERS = ("gentle-ai-worker",)
FRONTEND_WRITERS = ("frontend-apply", "frontend-apply-local")
WRITER_DISPATCHERS = ("gentle-orchestrator",)
FRONTEND_LANE = ()
PM_ONLY_DENIED_NON_PMS = ("frontend-dev-premium",)
# A5: the orchestrator dispatches the writers directly, with no PM hop.
ORCHESTRATOR_REQUIRED_WRITER_ALLOW = ("gentle-ai-worker", "frontend-apply", "frontend-apply-local")
LOCAL_WRITER = "gentle-ai-worker-local"
LOCAL_WRITER_DISPATCHERS = ("gentle-orchestrator",)


def load_config(path=CONFIG_PATH):
    """Load and return the parsed config object from PATH."""
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def pm_only_writer_denials(data, dispatchers=PM_ONLY_DENIED_NON_PMS):
    """Return (dispatcher, writer, reason) for each writer the dispatcher does not deny.

    V2 rule order applies: the last matching rule (exact key, ``*`` or glob)
    decides. A deny that a later ``*`` ``allow``/``ask`` follows is a leak.
    """
    failures = []
    for name in dispatchers:
        agent = data.get("agent", {}).get(name)
        if not isinstance(agent, dict):
            failures.append((name, "*", "agent key is absent or not an object"))
            continue
        permission = agent.get("permission")
        task = permission.get("task") if isinstance(permission, dict) else None
        if not isinstance(task, dict):
            failures.append((name, "*", "permission.task block is absent or not an object"))
            continue
        for writer in PM_ONLY_WRITERS + FRONTEND_WRITERS:
            rule = last_task_rule(task, writer)
            if rule is None or rule[1] not in (ALLOW, "ask"):
                continue
            if rule[0] == writer:
                failures.append((name, writer, f"explicit {rule[1]!r} must be denied"))
            else:
                failures.append((name, writer, f"wildcard {rule[0]!r} {rule[1]!r} leaks the writer"))
    return failures


def _glob_matches(value, pattern):
    """Return True when the task-map glob PATTERN matches VALUE (``*`` only)."""
    return re.fullmatch(".*".join(re.escape(part) for part in pattern.split("*")), value) is not None


def writer_allowed_dispatchers(writer):
    """Return the agents that may grant WRITER under the allowlist."""
    return WRITER_DISPATCHERS


def last_task_rule(task, target):
    """Return the (key, value) of the last rule matching TARGET, or None.

    V2 permission rules: the last matching rule wins, ``*`` and globs included,
    and JSON key order is rule order.
    """
    rule = None
    for key, value in task.items():
        if key == target or ("*" in key and _glob_matches(target, key)):
            rule = (key, value)
    return rule


def writer_dispatch_leaks(data):
    """Return (agent, writer, reason) for every writer grant outside the allowlist.

    The effective rule for each writer is the last matching rule; ``allow`` or
    ``ask`` on it leaks, whether it is the exact key, ``*`` or a glob.
    """
    leaks = []
    for name, agent in data.get("agent", {}).items():
        permission = agent.get("permission") if isinstance(agent, dict) else None
        task = permission.get("task") if isinstance(permission, dict) else None
        if not isinstance(task, dict):
            continue
        for writer in PM_ONLY_WRITERS + FRONTEND_WRITERS:
            if name in writer_allowed_dispatchers(writer):
                continue
            rule = last_task_rule(task, writer)
            if rule is None or rule[1] not in (ALLOW, "ask"):
                continue
            kind = "explicit" if rule[0] == writer else "wildcard" if rule[0] == "*" else "glob"
            leaks.append((name, writer, f"{kind} {rule[0]!r} {rule[1]!r}"))
    return leaks


def orchestrator_writer_gaps(data):
    """Return (orchestrator, writer, observed) for each writer it cannot dispatch."""
    task = data.get("agent", {}).get("gentle-orchestrator", {}).get("permission", {}).get("task")
    if not isinstance(task, dict):
        return [("gentle-orchestrator", "*", "permission.task block is absent or not an object")]
    return [
        ("gentle-orchestrator", writer, (last_task_rule(task, writer) or (None, None))[1])
        for writer in ORCHESTRATOR_REQUIRED_WRITER_ALLOW
        if (last_task_rule(task, writer) or (None, None))[1] != ALLOW
    ]


def local_writer_missing_allows(data, dispatchers=LOCAL_WRITER_DISPATCHERS):
    """Return (dispatcher, local_writer, reason) when the local writer is not allowed."""
    gaps = []
    for name in dispatchers:
        agent = data.get("agent", {}).get(name)
        permission = agent.get("permission") if isinstance(agent, dict) else None
        task = permission.get("task") if isinstance(permission, dict) else None
        if not isinstance(task, dict) or task.get(LOCAL_WRITER) != ALLOW:
            gaps.append((name, LOCAL_WRITER, "local writer must remain allowed"))
    return gaps


class RealConfig(unittest.TestCase):
    def setUp(self):
        self.assertTrue(CONFIG_PATH.is_file(), f"{CONFIG_PATH} missing")
        self.data = load_config()

    def test_config_is_valid_json_object(self):
        self.assertIsInstance(self.data, dict, "config must parse to a JSON object")

    def test_non_dispatchers_deny_pm_only_writers(self):
        failures = pm_only_writer_denials(self.data)
        self.assertEqual(failures, [], f"non-dispatchers must deny the writers: {failures}")

    def test_no_writer_grant_outside_the_dispatcher_allowlist(self):
        leaks = writer_dispatch_leaks(self.data)
        self.assertEqual(leaks, [], f"writer grant outside the allowlist: {leaks}")

    def test_orchestrator_dispatches_the_writers_directly(self):
        gaps = orchestrator_writer_gaps(self.data)
        self.assertEqual(gaps, [], f"orchestrator writer grants missing: {gaps}")

    def test_local_writer_stays_allowed_for_sanctioned_dispatchers(self):
        gaps = local_writer_missing_allows(self.data)
        self.assertEqual(gaps, [], f"local writer regression: {gaps}")


class PositiveControl(unittest.TestCase):
    """Prove the validator can fail; without this a green run proves nothing."""

    @staticmethod
    def _deny_map():
        return {
            "agent": {
                "frontend-dev-premium": {
                    "permission": {
                        "task": {
                            "*": "ask",
                            "gentle-ai-worker": "deny",
                            "frontend-apply": "deny",
                            "frontend-apply-local": "deny",
                        }
                    }
                },
                "synthetic-non-dispatcher": {
                    "permission": {
                        "task": {
                            "*": "deny",
                            "gentle-ai-worker": "deny",
                            "frontend-apply": "deny",
                            "frontend-apply-local": "deny",
                        }
                    }
                },
            }
        }

    def test_deny_removed_wildcard_leak_is_reported(self):
        data = self._deny_map()
        dispatchers = ("frontend-dev-premium", "synthetic-non-dispatcher")
        self.assertEqual(pm_only_writer_denials(data, dispatchers), [])
        del data["agent"]["frontend-dev-premium"]["permission"]["task"]["gentle-ai-worker"]
        failures = pm_only_writer_denials(data, dispatchers)
        self.assertEqual(
            [(name, writer) for name, writer, _ in failures],
            [("frontend-dev-premium", "gentle-ai-worker")],
        )
        self.assertIn("wildcard", failures[0][2])

    def test_planted_wildcard_on_non_allowlisted_agent_leaks(self):
        # A1 glob-leak positive control: "*" allow on a non-allowlisted agent.
        data = self._deny_map()
        self.assertEqual(writer_dispatch_leaks(data), [])
        data["agent"]["synthetic-non-dispatcher"]["permission"]["task"] = {"*": ALLOW}
        leaks = writer_dispatch_leaks(data)
        self.assertEqual(
            sorted((name, writer) for name, writer, _ in leaks),
            sorted(("synthetic-non-dispatcher", writer) for writer in PM_ONLY_WRITERS + FRONTEND_WRITERS),
        )

    def test_planted_partial_glob_on_non_allowlisted_agent_leaks(self):
        # A1 glob-leak positive control: "gentle-*" allow, even next to an exact deny.
        data = self._deny_map()
        data["agent"]["synthetic-non-dispatcher"]["permission"]["task"]["gentle-*"] = ALLOW
        leaks = writer_dispatch_leaks(data)
        self.assertEqual([(name, writer) for name, writer, _ in leaks], [("synthetic-non-dispatcher", "gentle-ai-worker")])
        self.assertIn("glob", leaks[0][2])

    def test_frontend_lane_may_not_grant_any_writer(self):
        data = {"agent": {"frontend-dev": {"permission": {"task": {"*": "deny", "vision": ALLOW}}}}}
        self.assertEqual(writer_dispatch_leaks(data), [])
        for writer in ("frontend-apply", "gentle-ai-worker"):
            with self.subTest(writer=writer):
                mutated = {"agent": {"frontend-dev": {"permission": {"task": {"*": "deny", writer: ALLOW}}}}}
                self.assertEqual(
                    [(name, item) for name, item, _ in writer_dispatch_leaks(mutated)],
                    [("frontend-dev", writer)],
                )

    def test_wildcard_after_the_writer_deny_leaks(self):
        # V2 last match wins: the current order passes, a late "*" ask or allow fails.
        data = self._deny_map()
        self.assertEqual(writer_dispatch_leaks(data), [])
        expected = [
            ("frontend-dev-premium", "gentle-ai-worker"),
            ("frontend-dev-premium", "frontend-apply"),
            ("frontend-dev-premium", "frontend-apply-local"),
        ]
        for value in ("ask", ALLOW):
            with self.subTest(value=value):
                reordered = self._deny_map()
                task = reordered["agent"]["frontend-dev-premium"]["permission"]["task"]
                del task["*"]
                task["*"] = value
                self.assertEqual(
                    [(name, writer) for name, writer, _ in writer_dispatch_leaks(reordered)],
                    expected,
                )
                self.assertEqual(
                    [(name, writer) for name, writer, _ in pm_only_writer_denials(reordered, ("frontend-dev-premium",))],
                    expected,
                )

    def test_orchestrator_writer_downgrade_is_reported(self):
        data = {"agent": {"gentle-orchestrator": {"permission": {"task": {
            writer: ALLOW for writer in ORCHESTRATOR_REQUIRED_WRITER_ALLOW}}}}}
        self.assertEqual(orchestrator_writer_gaps(data), [])
        data["agent"]["gentle-orchestrator"]["permission"]["task"]["gentle-ai-worker"] = "deny"
        self.assertEqual(orchestrator_writer_gaps(data), [("gentle-orchestrator", "gentle-ai-worker", "deny")])

    def test_non_pm_explicit_allow_is_reported(self):
        data = self._deny_map()
        data["agent"]["synthetic-non-dispatcher"]["permission"]["task"]["gentle-ai-worker"] = ALLOW
        failures = pm_only_writer_denials(data, ("synthetic-non-dispatcher",))
        self.assertEqual(
            [(name, writer) for name, writer, _ in failures],
            [("synthetic-non-dispatcher", "gentle-ai-worker")],
        )
        self.assertIn("explicit 'allow'", failures[0][2])

    def test_local_writer_downgrade_is_reported(self):
        data = {
            "agent": {
                name: {"permission": {"task": {LOCAL_WRITER: "deny"}}}
                for name in LOCAL_WRITER_DISPATCHERS
            }
        }
        gaps = local_writer_missing_allows(data)
        self.assertEqual(
            [(name, writer) for name, writer, _ in gaps],
            [(name, LOCAL_WRITER) for name in LOCAL_WRITER_DISPATCHERS],
        )


if __name__ == "__main__":
    unittest.main()
