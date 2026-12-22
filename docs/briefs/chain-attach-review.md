# Diff review brief: chain attach and stage registration (Q108)

Review the staged diff (git diff --cached, tree f31a4e365aa8c30cbdf19234dc7693f3f63c0b0c) on HEAD 5522b91a, branch fix/chain-attach-fresh. Gemini reviewed the same tree: PASS (~/orca/advice/agent-sandbox-integration/chain-attach-review.md). Do not run tests. Do not edit repository files.

Spec: docs/specs/chain-tools-spec.md, amendments S14 to S17 (fresh writer) and S18 to S21 (stage registration). S1 to S13 stay in force; they are merged and had a PASS.

## Cause

First live staging chain, two defects:
1. host_chain_attach refused a writer that only replied READY (no active session). On V2 the plugin binds an agent at a tool call only, and the broker refuses to bind gentle-ai-worker. Thus the writer had no broker record.
2. The writer then made no tool call for 60 seconds. sweepUnfinished exported its unchanged worker and pinned an empty stage 1. The real finish was refused with "already pinned to a different commit".

## Points to check

1. The model cannot supply or change childAgent. It is not in the tool args. Only the V2 host read (ctx.session.get) supplies it.
2. A session attached with no record gets a chain worker or fails closed. It never becomes an ordinary worker. Its project check occurs at worker creation.
3. No path other than an explicit finish or keep registers a stage. Look for an export path that still calls runPrepare with registration, and for a removeWorkerVerified caller that needs registration and lost it.
4. No path loses edits or removes a worker with unexported edits. No path leaves a chain blocked where the base did not.
5. A finish or keep with no live worker cannot report a stage that is not registered.
6. sweepUnfinished skips a chain session. Look for a slot that is never released.

## Evidence

Each new test failed before its code change. 35 affected test files: 1099 pass, 1 fail. That failure (validation.test.ts, registration targets) also occurs at the base. Type check: 1052 errors for the base and for this tree, with the same list. Full broker suite: 3470 pass, 0 fail, 16 skip at umask 0002 and at umask 0022.
Three old tests in broker/tests/gate-test-evidence.test.ts expected a sweep to register a stage. They changed on purpose (S18, S19).

Known, not a finding: no trace shows that ctx.session.get returns agent for a child that only replied READY. If it is absent, the attach is refused as before. A live check follows the deploy.

Risk: high (broker lifecycle, permission surface).
Threat model: in scope: a session other than the orchestrator that creates, binds or reads a chain; a stage that starts from a baseline that the broker did not derive; a writer that was put on a chain but starts as an ordinary worker; two sessions on one stage; a stage that holds content the writer did not finish. Out of scope: a hostile owner account, a hostile OpenCode host process, the choice of a wrong label. Put findings beyond this under OUT_OF_SCOPE. They do not block.

Return S14 to S21 as MET or NOT MET, a SECURITY section, OUT_OF_SCOPE, and one verdict: PASS or FLAWS_FOUND. Give each finding with file and line, and the scenario that makes it occur.
