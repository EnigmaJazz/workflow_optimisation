# Q198: Codex round 3 recheck of the V2 plugin cache prune

Review `git diff ebccd59a..ad69ea09ac6606a9f95979ee4db9f9e7f9ea4bb3` in the worktree `~/ai-workspace/worktrees/workflow_optimisation/q198-v2-cache-prune`.
Round 2 returned three blockers (S2, S3, S6) and a test gap (S9). The acceptance criteria are in
`/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q198-v2-cache-prune-review.md`.

Risk class: high (the script deletes directories without a prompt)
Threat model: in scope: deletion of the active copy, of a copy that a running OpenCode process uses, of the rollback copy, or of a path outside the exact cache shape; a symlink that redirects a delete; a silent permanent skip that defeats the outcome; a race between selection and deletion, except the accepted window below. Out of scope: hostile plugins or same-user processes that attack the script, multi-user hosts, enterprise adversaries.

## Fixes to check

1. S3: the two-second tolerance is gone. A process that started before the newest configuration change causes a skip. The computed start time rounds down, so an error causes a skip and not a delete.
2. S6: each selection checks the cache path for a symbolic link, thus also the last selection before each delete.
3. S9: one new test for each of these two cases. Both failed before the fix.

## Accepted window (Tier 2 decision, D41 and D43)

S2: a configuration change in the short time between the last configuration read and `rmtree` is accepted. No lock is
shared with OpenCode, so a check cannot close this window. It needs a change back to a reference that left the
configuration, at that moment of a weekly run. No running process uses the copy, because the process check protects
the copies that a process can have loaded. OpenCode installs an absent copy again at its next start. Report this as a
blocker only if you find a scenario in which a running process loses a loaded copy.

## Evidence

- The 56 tests in the three affected files pass. Dry-run on the live V2 cache: the same 6 stale copies. No delete has run.

Do not edit, commit, run tests or build. Return a verdict for S2, S3, S6 and S9, then `PASS` or `FLAWS_FOUND`,
findings with `file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
