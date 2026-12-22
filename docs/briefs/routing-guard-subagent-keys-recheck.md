# Routing guard subagent keys: Codex recheck of the two findings

Recheck commit `2e339dc4` (`git diff 47185515..2e339dc4`, branch `fix/routing-guard-subagent-keys`) in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/routing-guard-subagent-keys`. The first review returned FLAWS_FOUND for
`47185515` (S1, S4 and S5 MET). The first brief is `docs/briefs/routing-guard-subagent-keys-review.md` in the tracker worktree
`~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec`.

- S2: a lookup that throws synchronously is tried again on the next call. The code now yields before the lookup, so the map
  entry exists before a failure removes it.
- S3: when the guard links a child, it removes each workflow key that the child minted itself. It does this also when the link
  exists already. The task-result hook does the same.
- R1: the change adds no new fault to S1, S4 or S5. A root session keeps its own key.

Risk class: high effort, medium impact (warning-only guard)
Threat model: in scope: a link that hides a correct warning, a wrong parent, a tool call that fails or waits without limit,
state that goes to a different session; out of scope: a hostile local user, forged key files, enterprise threats.

Evidence: RED before the change: the 3 new tests failed. GREEN: `bun test tests/routing-guard` 80 pass, 0 fail. The full suite runs now.

Do not edit, commit, run tests or build. Return a verdict for S2, S3 and R1, then `PASS` or `FLAWS_FOUND`, findings with
`file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
