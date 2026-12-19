# Fix STAGE_REVIEW_V2_POLICY_CHECK_FAILED in the derived V2 config

Repository: workflow_optimisation. Worktree ~/ai-workspace/worktrees/workflow_optimisation/q193-muse-ember, branch fix/stage-review-v2-policy (off main bcd7b889, already checked out).
Risk class: global-tooling-change, high (permission policy). A native review follows; owner consent for it is a separate step.
Threat model: in scope: wrong permissions in the derived V2 config (a writer that can reach stage-review, or stage-review tools that are blocked). Out of scope: hostile local users, compromised account.
Owner decision 19/12: implement the fix from your plan odd/tasks/stage-review-v2-policy-plan.md (revision 1, aef1be15, ref refs/odd/fix/verifier-routing-canonical).

Outcome:
1. `scripts/derive-v2-config.py` (about lines 440-478): the four access-mirror agents (systematic-implementer, bug-reproduction-validator, pr-comment-resolver, design-iterator) get `permission.task["stage-review"] = "deny"`.
2. The derived stage-review agent's `host_stage_*` rules take effect: decision tools (apply, approve, reconcile, reject) = ask; read tools (list, show) = allow. Fix the rule order so the broad `host_*: deny` does not come after them (V2 last match wins). Confirm the ordering rule with evidence before you change it.
3. Tests first: extend `tests/test_stage_review.py` so that its fixture models the real mirror task map and the rule order. Show RED, then GREEN.
4. Run the derive in dry-run against a temporary target and run `verify/checkers/check-stage-review-v2.cjs` on the result. Do not use --apply on the live root.
5. If you edit verifier files, run `python3 scripts/verifier_manifest.py update`.
6. Commit with host_git_commit. Do not start a native review.
Close the plan's open question (why the first run on 18/12 did not show the failure) if the evidence allows it.
Report with worker_done: commit SHA, tests, and the checker result on the temporary derive.
