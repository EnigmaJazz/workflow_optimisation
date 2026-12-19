# Verifier: AGENTS.md routing copy (fix) and stage-review V2 policy (diagnosis)

Repository: workflow_optimisation. Worktree ~/ai-workspace/worktrees/workflow_optimisation/q193-muse-ember, branch fix/verifier-routing-canonical (off main bcd7b889, already checked out).
Risk class: global-tooling-change, low. Threat model: in scope: false or stale verifier results on the owner's machine. Out of scope: hostile local users.
Owner decision 18/12: fix part A; diagnose part B only.

Part A (fix). `verify/58-section-7-recipe.sh:372` fails: "AGENTS.md routing section differs from canonical verifier copy".
Your earlier diagnosis (odd/tasks/verifier-v2-failures-plan.md): `verify/checkers/routing-canonical.md` misses the `### Minimal code (D19)` section in `global-config/AGENTS.md:268-270`.
1. Update `verify/checkers/routing-canonical.md` so that it matches the routing section of `global-config/AGENTS.md`.
2. Run `python3 scripts/verifier_manifest.py update`, then `check`.
3. Run the tests that parse that checker copy, if any.
4. Commit with host_git_commit.

Part B (diagnosis only, no change). The V2 verifier (main bcd7b889) reports STAGE_REVIEW_V2_POLICY_CHECK_FAILED with:
- STAGE_REVIEW_RUNTIME_DECISION_TOOL_NOT_ASK: host_stage_apply/approve/reconcile/reject = "deny"
- STAGE_REVIEW_RUNTIME_READ_TOOL_NOT_ALLOW: host_stage_list/show = "deny"
- STAGE_REVIEW_TASK_NOT_DENIED: systematic-implementer, bug-reproduction-validator, pr-comment-resolver, design-iterator
This failure did not appear in the first V2 run on 18/12 (after the Q193 deploy). Find the check, the cause with evidence (source, derived V2 config at ~/.local/share/opencode-v2/config/opencode, or the check), and what changed. Give the fix and its risk. Write it with host_plan_write to odd/tasks/stage-review-v2-policy-plan.md. Keep open questions in the plan.

Report with worker_done: the commit SHA for part A, and the plan path for part B.
