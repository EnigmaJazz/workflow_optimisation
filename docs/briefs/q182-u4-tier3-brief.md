# Q182 U4: remove the planner seats planner and planner-evidence

Repository: workflow repo. Change ID: q182-u4-remove-planner.
Worktree: /home/james/ai-workspace/worktrees/workflow_optimisation/tier3-impl-q182-u4
Branch: feat/q182-u4-remove-planner. Base commit: d0249f75ba04e3bc9358daf9b9e6214eaa32ce03.
Read CLAUDE.md in the worktree first.

## Context

Q182 makes the lean route the default. U3 removed the PM seats pm-odd and pm-systematic (commit d0249f7).
The planner seats are now dead. U4 removes them. Later units remove the advisor-* seats (U5) and the old
verifiers (U6). Do not touch those in U4.

## Unit spec (plan r4, row U4)

1. `global-config/opencode.json`: remove the agent definitions `planner` and `planner-evidence`. Remove every
   task-map entry and grant that names them. Keep the global `permission` defaults
   `host_plan_write`, `host_gate_verdict` and `host_task_mark` at "deny".
2. `verify/checkers/check-runtime-agents.cjs`:
   - remove `plannerAdvisorVisibilityFailures` (about line 606) and its call (about line 652);
   - in the block between `// planner-handoff:begin` and `// planner-handoff:end` (about lines 1926-2010),
     remove the checks of the planner and planner-evidence agents. Keep the global-deny assertion
     `PLANNER_GLOBAL_HOST_DENY_CHANGED` (about line 2007): global `host_plan_write`, `host_gate_verdict` and
     `host_task_mark` must stay "deny". You may rename the block markers if the block keeps only that check;
     then update every test that reads the markers;
   - remove other planner-only checks (for example `plannerCoordinators`). Keep every check that does not
     depend on the planner seats;
   - add `planner` and `planner-evidence` to `RETIRED_AGENT_NAMES`.
3. Check `global-config/rate-limit-fallback.json`, `global-config/systematic.jsonc` and
   `global-config/prompts/`. If they name the planner seats, remove those entries.
4. Tests:
   - delete nothing. List the test files that exist only for the planner seats (for example
     `tests/test_q90_planner.py`, `tests/test_planner_advisor_visibility.py`). Tier 2 deletes them;
   - in the other tests that name `planner` or `planner-evidence`, remove or change only the planner parts.
     Files include tests/test_advisor_checker_policy.py, test_astra_review_actors.py, test_astra_v2_only.py,
     test_orchestrator_prompt_source.py, test_pm_task_allowlists.py, test_q142_retire_mimo.py,
     test_review_pipeline_permissions.py, test_spec_advisor_seats.py, test_usage_ledger.py,
     test_verify_routine.py, and tests/test_review_pipeline_permissions.js;
   - in `tests/test_q182_no_retired_agents.py`, add the two names to the asserted absence. Keep the positive control.

Do not change:
- any `advisor-*` seat or `advisor-evidence`, `gentle-ai-verify*`, `odd-apply`, the frontend lanes;
- `global-config/plugins/`, `verify-workflow.sh`, the verify manifest (Tier 2 updates the digest pin);
- docs, WORKFLOW.md, CLAUDE.md, odd/ (U7).

If a file needs a change that this spec does not cover, do not make it. Report it.

Risk: medium (permissions config and verifier checks). Codex reviews the diff after you finish.

## Dispatch

Test command (run it from the worktree, exact form):
/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/scripts/tier3-run-tests.sh py

Known sandbox failures on this base (not yours): test_opencode_v2_db_swap, test_codegraph_ensure,
test_cli_config_mirror. Manifest-pin failures from verify/ edits are expected until Tier 2 updates the pin.

Report with `worker_done`:
- the output of `git --no-optional-locks --no-pager status --short`;
- the wrapper result (tests run, pass or fail, skips), with the failures that are not in the known list;
- the files for Tier 2 to delete;
- each `planner` or `planner-evidence` reference you left, with the reason;
- anything left open.
Write the report in ASD-STE100 Simplified Technical English.
