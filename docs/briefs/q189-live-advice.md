# Advice brief: Q189 live check (bounded question)

Threat model: in scope: a wrong test that hides a real guard defect in scripts/dispatch-worker.sh. Out of scope: hostile owner, kernel escapes.

Question: Why does tests/test_q186_tier3.py::DispatchTier3::test_hook_command_must_name_the_tracker_checkout_not_the_callers fail, and is it a test defect or a guard defect?

Facts:
- Run: HOME="$(mktemp -d)" python3 -m unittest tests.test_q186_tier3 -k test_hook_command_must_name_the_tracker_checkout_not_the_callers
- Result: line 1196 `self.refused(...)` fails: "AssertionError: 0 == 0 : caller checkout is not the tracker path". The dispatch with hook_override=False returned 0.
- The test runs from the tracker checkout (~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec). Hypothesis (not proven): the built-in tracker path constant equals this checkout, so the "differs here" assumption at line 1195 is false.
- The failure existed before the R3 and Q189 work.

Read: tests/test_q186_tier3.py (setUp, dispatch, refused, the test), scripts/dispatch-worker.sh (hook path constant and the check). Do not edit files. Do not run tests.

Answer: cause with file:line evidence; test defect or guard defect; the smallest fix (one or two options, recommend one).
