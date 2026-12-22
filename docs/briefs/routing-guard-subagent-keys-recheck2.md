# Routing guard subagent keys: Codex recheck of S3

Recheck commit `d55b1124` (`git diff 2e339dc4..d55b1124`, branch `fix/routing-guard-subagent-keys`) in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/routing-guard-subagent-keys`. The last review of `2e339dc4` found S3 NOT_MET: a skill
load that overlaps the link can write a direct child key after the cleanup.

- S3: `walkWorkflowKeys` ignores the direct keys (valid or expired) of a session that has a readable `inherited.key`. Only its
  ancestors can authorize it, thus the time of the direct write has no effect. The cleanup from `2e339dc4` is removed.
- R1: the change adds no new fault to S1, S2, S4 or S5. A root session keeps its own key.

Risk class: low effort delta recheck of one finding (warning-only guard)
Threat model: in scope: a link that hides a correct warning, a wrong parent, a tool call that fails or waits without limit,
state that goes to a different session; out of scope: a hostile local user, forged key files, enterprise threats.

Evidence: RED before the change: the test that writes a direct key after the link failed. GREEN: `bun test tests/routing-guard`
80 pass, 0 fail.

Do not edit, commit, run tests or build. Return a verdict for S3 and R1, then `PASS` or `FLAWS_FOUND`, findings with
`file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
