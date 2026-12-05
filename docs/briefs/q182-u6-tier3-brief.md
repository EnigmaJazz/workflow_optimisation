# Q182 U6: retire gentle-ai-verify, gentle-ai-verify-routine and odd-apply

Repository: workflow repo. Change ID: q182-u6-retire-verifiers.
Worktree: /home/james/ai-workspace/worktrees/workflow_optimisation/tier3-impl-q182-u6
Branch: feat/q182-u6-retire-verifiers. Base commit: 965a23681e929813a95ea4b3dfd531ab5c0d5cc2.
Read CLAUDE.md in the worktree first.

## Context

Q182 makes the lean route the default. U3-U5 removed the PM, planner and advisor seats (commit 965a236).
The lean route verifies with `gentle-ai-verify-lean` and writes with `gentle-ai-worker` (`frontend-apply`
for frontend work). The old verifiers and the old ODD writer are now dead. U6 removes them. This is the last
removal unit.

## Unit spec (plan r4, row U6, notes B5 and U6)

1. `global-config/opencode.json`:
   - remove the agent definitions `gentle-ai-verify`, `gentle-ai-verify-routine` and `odd-apply`;
   - remove every task-map entry, grant and deny that names them;
   - remove the `frontend-apply` and `frontend-apply-local` task grants from the design lanes `frontend-dev`
     and `frontend-dev-premium`. From U2 the design lane returns to the orchestrator. Do not remove the
     `frontend-apply` or `frontend-apply-local` agents themselves;
   - keep `gentle-ai-verify-lean`, `gentle-ai-worker`, `gentle-ai-explore`, the frontend agents.
2. `global-config/rate-limit-fallback.json` and `global-config/systematic.jsonc`: remove entries for the three
   retired agents (and their `-astra` aliases, if named). If a fallback source model becomes unused by every
   remaining agent, remove that source too (the checker refuses an inactive source). Update the
   systematic.jsonc comment that names `odd-apply`.
3. `verify/checkers/check-runtime-agents.cjs`:
   - remove `odd-apply` from the writer lists (about lines 1769-1794 at plan time; search for it);
   - remove the design-lane frontend writer grants from the writer-dispatcher allowlist: writers come only
     from `gentle-orchestrator`;
   - move the verifier checks (registration, read-only tools, `sandbox_bash`) from `gentle-ai-verify` and
     `gentle-ai-verify-routine` to `gentle-ai-verify-lean`. Do not drop a check: retarget it. If
     `gentle-ai-verify-lean` already has the same check, remove the duplicate;
   - remove the retired names from other agent lists (for example the read-only, memory-isolated, Astra or
     model-family lists). Keep every check that does not depend on the retired agents;
   - add the three names to `RETIRED_AGENT_NAMES`.
4. `verify/58-section-7-recipe.sh`: remove or retarget rows that require the retired agents.
5. Tests:
   - delete nothing. List the test files that exist only for the retired agents (for example
     `tests/test_verify_routine.py`). Tier 2 deletes them;
   - in the other tests, remove or change only the parts for the retired agents. Update the Astra count test.
     Files include tests/test_claude_agent_seat_policy.py (the routine verifier uses claude-agent/haiku: if
     no remaining agent uses the claude-agent provider, change the test to assert that none does),
     test_grok_seat_policy.py, test_model_independence.py, test_orchestrator_prompt_source.py,
     test_pm_task_allowlists.py, test_q90_t30_fallback_repair.py, test_review_pipeline_permissions.py,
     tests/test_review_pipeline_permissions.js, test_sandbox_lifecycle_prompts.py, test_ste_quiet_rule.py,
     test_usage_ledger.py, test_verify_lean.py;
   - `tests/test_q182_v2_policy_entry.py` hard-codes the RETIRED_AGENT_NAMES declaration. Update it;
   - in `tests/test_q182_no_retired_agents.py`, add the three names to the asserted absence. Keep the
     positive control and the negative control (`gentle-ai-verify-lean` passes).

Do not change:
- `global-config/plugins/` (Tier 2 edits ODD_SPECIALIST_WRITERS and READ_ONLY_SPECIALIST_PATTERNS and the guard tests);
- `global-config/prompts/` and `global-config/skills/` (U7), unless a test of this unit fails because a prompt
  names a removed agent as a live dispatch target. Then report it; do not edit;
- `verify-workflow.sh`, the verify manifest (Tier 2 updates the digest pin);
- docs, WORKFLOW.md, CLAUDE.md, odd/ (U7).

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
- each reference to a retired agent you left, with the reason;
- anything left open.
Write the report in ASD-STE100 Simplified Technical English.
