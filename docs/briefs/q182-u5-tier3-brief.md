# Q182 U5: remove the advisor seats (advisor-*-pre, advisor-*-post, advisor-evidence)

Repository: workflow repo. Change ID: q182-u5-remove-advisors.
Worktree: /home/james/ai-workspace/worktrees/workflow_optimisation/tier3-impl-q182-u5
Branch: feat/q182-u5-remove-advisors. Base commit: f163507dc3d40d315250b85169bbe67406391c1b.
Read CLAUDE.md in the worktree first.

## Context

Q182 makes the lean route the default. U3 removed the PM seats and U4 removed the planner seats (commit
f163507). The OpenCode advisor seats are now dead. U5 removes them. U6 later removes gentle-ai-verify,
gentle-ai-verify-routine, their -astra alias and odd-apply. Do not touch those in U5.

## Unit spec (plan r4, row U5)

Seats to remove (13): advisor-design-pre, advisor-design-post, advisor-integration-pre,
advisor-integration-post, advisor-maintainability-pre, advisor-maintainability-post, advisor-security-pre,
advisor-security-post, advisor-spec-pre, advisor-spec-post, advisor-testing-pre, advisor-testing-post,
advisor-evidence.

1. `global-config/opencode.json`: remove the 13 agent definitions. Remove every task-map entry, grant and deny
   that names them (task denies included).
2. `global-config/rate-limit-fallback.json`: remove fallback entries for the advisor seats. If a fallback
   source model becomes unused by every remaining agent, remove that source too (the checker refuses an
   inactive source, `FALLBACK_EXACT_SOURCE_INACTIVE`).
3. `verify/checkers/check-runtime-agents.cjs`:
   - remove `advisorModelPolicyFailures` (about line 1695), its fallback config, its call and its probes
     (about lines 1846-1890);
   - remove other advisor-only checks. Keep every check that does not depend on the advisor seats;
   - keep a check that no active agent holds a task grant to a name that starts with `advisor-`, if one
     exists in a generic form; otherwise the retired-name sweep covers it;
   - add the 13 names to `RETIRED_AGENT_NAMES`.
4. Tests:
   - delete nothing. List the test files that exist only for the advisor seats (for example
     `tests/test_advisor_checker_integration.py`, `tests/test_advisor_checker_policy.py`,
     `tests/test_advisor_models_off_google.py`, `tests/test_spec_advisor_seats.py`). Tier 2 deletes them;
   - in the other tests that name advisor seats, remove or change only the advisor parts (trim the
     Google-seat test). Files include tests/test_claude_overlay.py, test_derive_v2_config.py,
     test_orchestrator_prompt_source.py, test_q142_retire_mimo.py, test_q90_t30_kimi_removal.py,
     test_review_pipeline_permissions.py, tests/test_review_pipeline_permissions.js;
   - `tests/test_q182_v2_policy_entry.py` about line 90 hard-codes the RETIRED_AGENT_NAMES declaration. Update it
     to the new declaration;
   - in `tests/test_q182_no_retired_agents.py`, add the 13 names to the asserted absence. Keep the positive control.

Do not change:
- `global-config/plugins/` (Tier 2 removes `/^advisor-/` from READ_ONLY_SPECIALIST_PATTERNS and the guard tests);
- `gentle-ai-verify*`, `odd-apply`, the frontend lanes;
- `verify-workflow.sh`, the verify manifest (Tier 2 updates the digest pin);
- docs, WORKFLOW.md, CLAUDE.md, odd/, prompts and skills (U7).

If a file needs a change that this spec does not cover, do not make it. Report it.

Risk: medium (permissions config and verifier checks). Codex reviews the diff after you finish.

## Dispatch

Test command (run it from the worktree, exact form):
/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/scripts/tier3-run-tests.sh py

Known sandbox failures on this base (not yours): test_opencode_v2_db_swap, test_codegraph_ensure,
test_cli_config_mirror. Manifest-pin failures from verify/ edits are expected until Tier 2 updates the pin.

When you finish, you must send `worker_done` with the orca command. Do not end your turn without it.
Report with `worker_done`:
- the output of `git --no-optional-locks --no-pager status --short`;
- the wrapper result (tests run, pass or fail, skips), with the failures that are not in the known list;
- the files for Tier 2 to delete;
- each advisor reference you left, with the reason;
- anything left open.
Write the report in ASD-STE100 Simplified Technical English.
