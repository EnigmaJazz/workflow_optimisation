# Diff review brief: the `blocked` outcome of host_orca_report (Q111)

Two staged diffs, branch `fix/orca-outcome-blocked` in each repository:
- Sandbox worktree `~/ai-workspace/worktrees/agent-sandbox-integration/orca-outcome-blocked` (base df8af467, tree 52a7b5f3).
- Workflow worktree `~/ai-workspace/worktrees/workflow_optimisation/orca-outcome-blocked` (base bc8e8bf0): the prompt text.

Cause: the tool accepted `outcome: blocked`, but `orca orchestration send` accepts only `succeeded` or `failed` (message 2266).

Requirements:
- S1. The broker and the tool schema accept only `succeeded` and `failed`. The refusal tells the agent to use `failed` with the blocker in the body.
- S2. The tool description, the manifest and the orchestrator prompt agree with S1.
- S3. No other behaviour changes. A settled Codex report with an unknown outcome is still refused.

Risk: medium (a contract that the orchestrator uses; no security effect).
Threat model: in scope: a blocked worker whose report does not arrive; a wrong outcome that is accepted. Out of scope: hostile Orca output.
