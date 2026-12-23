# Diff recheck brief: chain attach and stage registration, round 5 (Q108)

Review only the delta `git diff 02832bfc6b02ebbf0a3a482e4b36650350c54e4a 7cc292343e3e179dd6d6f17c950bbfbcec0c6f47` in this worktree (HEAD 5522b91a, branch fix/chain-attach-fresh). It closes your round 4 finding (message 2310). Do not run tests. Do not edit repository files.

Correction: `readRef` (broker/src/staging-chain.ts) returns "absent" only when the ref name itself does not resolve. If the name resolves and its commit object is missing, it throws, and runPrepare refuses before it changes the worker. A new test writes a pin to a missing object: it failed before the correction, and the worker HEAD and edits do not change after it.

Check: S18 (docs/specs/chain-tools-spec.md) and B2 for this delta only.

Risk: high (broker lifecycle).
Threat model: in scope: a stage that holds content the writer did not finish; a result that moves away from its registered stage; lost edits. Out of scope: a hostile owner account, a hostile OpenCode host process, hand-made damage to the Git object store beyond a missing object. Put findings beyond this under OUT_OF_SCOPE. They do not block.

Return S18 as MET or NOT MET, B2 as CLOSED or OPEN, a SECURITY section, OUT_OF_SCOPE, and one verdict: PASS or FLAWS_FOUND.
