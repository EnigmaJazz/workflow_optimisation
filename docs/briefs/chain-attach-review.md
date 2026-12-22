# Codex review brief: attach of a writer with no broker record (Q108)

Worktree: `~/ai-workspace/worktrees/agent-sandbox-integration/chain-attach-fresh`, branch `fix/chain-attach-fresh`, HEAD `5522b91a`. Review the staged diff (`git diff --cached`, tree `fed700f5a5add012d06f98752b78acab8cc25c3c`). Do not run tests. Do not edit files.

Spec: `docs/specs/chain-tools-spec.md`, amendment S14 to S17. S1 to S9 stay in force. S1 to S13 are merged and had PASS.

## Cause

The first live use refused `host_chain_attach` with `no active session`. On V2 the plugin binds an agent at a tool call only, and the broker refuses to bind `gentle-ai-worker`. Thus a writer that only replied READY has no broker record.

## Points to check

1. The model cannot supply or change `childAgent`. It is not in the tool `args`, and only the V2 host read supplies it.
2. A session attached with no record always gets a chain worker or fails closed. It never starts as an ordinary worker.
3. The project check of a session with no record occurs at worker creation. The creation does not compare its agent with `childAgent`, but its read-only and stage-review checks apply. State if one of these permits a threat that is in scope.
4. A refused attach creates no record.

## Evidence

Tests before the change: 58 pass, 10 fail (the new tests). After the change, the six affected files: 109 pass, 0 fail. Seven more files that read the changed sources: 391 pass, 1 fail. That failure (`registration targets must be existing directories outside banned roots`) also occurs with the base source in a copy of the tree. Type check: 1052 errors for the base and for this tree, with the same list. The full suite did not run yet.

Risk: high (broker lifecycle, permission surface).
Threat model: in scope: a session other than the orchestrator that creates, binds or reads a chain; a stage that starts from a baseline that the broker did not derive; a writer that was put on a chain but starts as an ordinary worker; two sessions on one stage. Out of scope: a hostile owner account, a hostile OpenCode host process, the choice of a wrong label. Put findings beyond this under `OUT_OF_SCOPE`. They do not block.

Return S14 to S17 as MET or NOT MET, a SECURITY section, `OUT_OF_SCOPE`, and one verdict: PASS or FLAWS_FOUND. Give each finding with file and line.
