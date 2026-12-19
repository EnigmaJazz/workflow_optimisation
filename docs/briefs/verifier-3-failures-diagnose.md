# Diagnose 3 V2 verifier failures (plan only, no code change)

Outcome: a diagnosis and a fix plan for each failure. Do not change code or config.
Repository: workflow_optimisation, main at 6bac2db0 (~/ai-workspace/workflow_optimisation-main). Read it; do not edit it.
Risk class: global-tooling-change (diagnosis only).
Threat model: in scope: wrong or stale live V2 config on the owner's machine. Out of scope: hostile local users, supply-chain attacks.

Failures from `WORKFLOW_VERIFY_OPENCODE_MAJOR=2 bash verify-workflow.sh < /dev/null` (exit 1, 18/12 after the Q193 deploy):
1. GENTLE_AI_V4_SYNC_VERSION_DRIFT.
2. "AGENTS.md routing section differs from canonical verifier copy".
3. Four `*-astra` reviewer agents are not registered in V2 (`debug agents`).
Advisory: `Cannot find module '@opencode/plugin'`.

For each failure, give: the check that fails (verify/NN-*.sh file and line), the cause with evidence, and whether the source, the derived V2 config or the check is wrong.
Then give the fix, with the files to change and the risk.
Write the result with host_plan_write to odd/tasks/verifier-v2-failures-plan.md. Keep open questions in the plan.
Report with worker_done.
