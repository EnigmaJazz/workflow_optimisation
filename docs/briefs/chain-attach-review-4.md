# Diff recheck brief: chain attach and stage registration, round 4 (Q108)

Review the staged diff in this worktree (git diff --cached, tree 02832bfc6b02ebbf0a3a482e4b36650350c54e4a) on HEAD 5522b91a, branch fix/chain-attach-fresh.
Your round 3 verdict was FLAWS_FOUND (message 2309) on tree 0140b3a3: B2 OPEN. The delta is `git diff 0140b3a35d416e76fc29bda17282348394525bef 02832bfc6b02ebbf0a3a482e4b36650350c54e4a`. Limit the recheck to this delta and its effects. Do not run tests. Do not edit repository files.

Spec: docs/specs/chain-tools-spec.md, S18 to S21 (S18 has new text).

## Corrections

1. Failed pin read: `readRef` returns "absent" only for git exit 1 with no output. Any other result throws, so the export is refused.
2. Late worker writes: for a registered stage, runPrepare does not commit in the worker, makes no bundle and publishes no ref. It reads the worker status and HEAD. If they equal the stage commit, it returns the result ref. If not, it refuses. A write after the check stays in the worker as an ordinary edit, and the removal proof then keeps the worker.
3. A session result ref that is not the registered stage commit is refused before the worker is read.

## Points to check

1. B2 is closed: no path changes the worker HEAD or the result ref after the registration.
2. An unchanged finish again still collects the test evidence and releases the worker.
3. An unregistered stage and a session without a chain do not change.

## Evidence

- New tests: a stage pin that cannot be read (finish and idle sweep); a write that lands after the check (finish and idle sweep). They failed before the correction.
- 51 affected test files: 1701 pass, 1 fail. That failure (validation.test.ts, registration targets) also occurs at the base. Type check: same error list as the base. The full suite runs on the final tree after your verdict.

Risk: high (broker lifecycle, permission surface).
Threat model: in scope: a session other than the orchestrator that creates, binds or reads a chain; a stage that starts from a baseline that the broker did not derive; a writer that was put on a chain but starts as an ordinary worker; two sessions on one stage; a stage that holds content the writer did not finish. Out of scope: a hostile owner account, a hostile OpenCode host process, the choice of a wrong label. Put findings beyond this under OUT_OF_SCOPE. They do not block.

Return S18 to S21 as MET or NOT MET, B2 as CLOSED or OPEN, a SECURITY section, OUT_OF_SCOPE, and one verdict: PASS or FLAWS_FOUND. Give each finding with file and line, and the scenario that makes it occur.
