# Diff recheck brief: chain attach and stage registration, round 2 (Q108)

Review the staged diff in this worktree (git diff --cached, tree 70f0f523f9ddd9780fced396c1ca71811e367830) on HEAD 5522b91a, branch fix/chain-attach-fresh.
Your round 1 verdict was FLAWS_FOUND (message 2305) on tree f31a4e36. The delta is `git diff f31a4e365aa8c30cbdf19234dc7693f3f63c0b0c 70f0f523f9ddd9780fced396c1ca71811e367830`. Do not run tests. Do not edit repository files.

Spec: docs/specs/chain-tools-spec.md, S14 to S21 (S18, S19 and S20 have new text). The round 1 brief is ~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/chain-attach-review.md.

## Corrections

- B1: applyResult refuses a chain session whose result is not the registered stage, before it changes the record or the host. Thus an unregistered chain result cannot reach APPLIED.
- B2: a keep of a chain session does not export again after the registration. If the worker files or its HEAD changed after the registration (removal proof `dirty` or `tip-mismatch`), the keep is refused and the worker stays.
- B3: the unfinished sweep reads the chain membership again immediately before the lifecycle claim, with no await between. An attach to a SANDBOX_ACTIVE session is refused while another operation holds the claim.

## Points to check

1. B1, B2 and B3 are closed, and each has a test that shows it.
2. No await is between the second membership read and the claim in the sweep, or between the claim check and the write in the attach.
3. The attach inside a worker creation (`opts.bind`) does not refuse because of its own claim.
4. A refused keep loses no edits, and there is a way to recover. Look for a permanent block that the base did not have.
5. A session without a chain does not change.

## Evidence

15 affected test files at the current code: 362 pass, 0 fail. Two keep tests first failed because the test adapter did not map the index path; that adapter is corrected. The full suite passed on tree f31a4e36 (3470 pass, 0 fail at both umasks; reviewer server 614 of 614). It runs again on the final tree after your verdict.

Risk: high (broker lifecycle, permission surface).
Threat model: in scope: a session other than the orchestrator that creates, binds or reads a chain; a stage that starts from a baseline that the broker did not derive; a writer that was put on a chain but starts as an ordinary worker; two sessions on one stage; a stage that holds content the writer did not finish. Out of scope: a hostile owner account, a hostile OpenCode host process, the choice of a wrong label. Put findings beyond this under OUT_OF_SCOPE. They do not block.

Return S14 to S21 as MET or NOT MET, B1 to B3 as CLOSED or OPEN, a SECURITY section, OUT_OF_SCOPE, and one verdict: PASS or FLAWS_FOUND. Give each finding with file and line, and the scenario that makes it occur.
