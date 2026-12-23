# Diff recheck brief: chain attach and stage registration, round 3 (Q108)

Review the staged diff in this worktree (git diff --cached, tree 0140b3a35d416e76fc29bda17282348394525bef) on HEAD 5522b91a, branch fix/chain-attach-fresh.
Your round 2 verdict was FLAWS_FOUND (message 2307) on tree 70f0f523: B1 and B3 CLOSED, B2 OPEN. The delta is `git diff 70f0f523f9ddd9780fced396c1ca71811e367830 0140b3a35d416e76fc29bda17282348394525bef`. Limit the recheck to this delta and its effects. Do not run tests. Do not edit repository files.

Spec: docs/specs/chain-tools-spec.md, S14 to S21 (S18 has new text).

## Correction

B2 is corrected in runPrepare, the one export function. If the session's stage is registered, runPrepare compares the worker (clean files and HEAD) with the stage commit before it changes the worker. If they differ, or if the status is not readable, it refuses. It compares the bundle tip again before it publishes the result ref. Thus a finish, a keep retry, a discard, a sweep, a disconnect and a pool release cannot move the result of a registered stage. The worker stays with its edits.

The check reads the stage ref and does not load the chain record, so a session with a lost chain record can still be released and discarded.

Accepted tradeoff: a worker with edits after the registration holds its pool slot until the writer restores the files or the owner releases the worker. The base had the same block, because the registration refused after the export.

## Points to check

1. B2 is closed. No export path publishes a result ref that differs from the registered stage.
2. A refused export does not change the worker HEAD, its files or the record, and the writer can restore the files and finish.
3. An unregistered stage, an unchanged finish again, and a session without a chain do not change.

## Evidence

- New tests: edits after the registration, with idle sweep, pool pressure, disconnect, finish and keep; each then restores and finishes. The keep tests now include a retry, a sweep and the recovery. They failed before the correction.
- One old test changed on purpose (staging-chain.test.ts): the result ref does not move, thus the next stage can start. One old test uses a valid chain id for its absent chain.
- 51 affected test files: 1698 pass, 1 fail. That failure (validation.test.ts, registration targets) also occurs at the base. Type check: same error list as the base. The full suite runs on the final tree after your verdict.

Risk: high (broker lifecycle, permission surface).
Threat model: in scope: a session other than the orchestrator that creates, binds or reads a chain; a stage that starts from a baseline that the broker did not derive; a writer that was put on a chain but starts as an ordinary worker; two sessions on one stage; a stage that holds content the writer did not finish. Out of scope: a hostile owner account, a hostile OpenCode host process, the choice of a wrong label. Put findings beyond this under OUT_OF_SCOPE. They do not block.

Return S18 to S21 as MET or NOT MET, B2 as CLOSED or OPEN, a SECURITY section, OUT_OF_SCOPE, and one verdict: PASS or FLAWS_FOUND. Give each finding with file and line, and the scenario that makes it occur.
