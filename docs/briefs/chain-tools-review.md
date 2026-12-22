# Codex review brief: staging chain tools for the orchestrator (Q108)

Worktree: `~/ai-workspace/worktrees/agent-sandbox-integration/chain-tools`, branch `feat/chain-tools`, HEAD `8a8438c8`. Review the staged diff (`git diff --cached`, tree `d7dd7ba9e324c9be9b92e184c24b6b11a7ce7681`). Do not run tests. Do not edit files.

Spec: `docs/specs/chain-tools-spec.md`, S1 to S13. The owner approved the three tools `host_chain_create`, `host_chain_attach` and `host_chain_status` for `gentle-orchestrator` only.

Evidence: tests first (`staging-chain-tools` 17 fail before the change). After it: `staging-chain-tools` 22 pass, `staging-stage-rework` 26, `staging-stage-decisions` 96, `staging-stage-ops` 22, `staging-chain` 9, `gate-test-evidence` 51, all with 0 fail. The implementer ran 33 lifecycle, service, state and tool files: 729 pass, 0 fail. The full suite did not run yet.

Type check: there is no Tier 5 terminal; Tier 2 does this work directly. Tier 2 ran `node typescript@5.9.3/bin/tsc --noEmit -p broker/tsconfig.json` in temporary copies with cached type packages. Exit code 2 for the base and for this tree, with 1052 errors in each. The change adds no type error. The base errors are not part of this review.

Check these points also:
- No path lets a session with `chainPending` run a worker operation as an ordinary worker, also after a broker stop, a queued creation, a park or a rehydration.
- A failure after `SANDBOX_ACTIVE` releases the slot exactly one time and removes the worker.
- `chainStatus` now offers the pinned commit after an `APPROVED` or `APPLIED` tip. Before, it was null. Confirm that `stageApply` still refuses a stage whose baseline or host state is wrong.
- `requireActiveWorker` has a `cleanup` option for the export and the discard. Confirm that it opens no other operation.

Accepted by Tier 2, not a finding: if a pending writer starts after the previous stage is finished, it gets the next stage. The broker operations accept each `readOnlyAgents` identity as before; the tool admission limits the tools to `gentle-orchestrator`.

Risk: high (broker lifecycle, permission surface).
Threat model: in scope: a session other than the orchestrator that creates, binds or reads a chain; a stage that starts from a baseline that the broker did not derive; a writer that was put on a chain but starts as an ordinary worker; two sessions on one stage. Out of scope: a hostile owner account, a hostile OpenCode host process, the choice of a wrong label. Put findings beyond this under `OUT_OF_SCOPE`. They do not block.

Return S1 to S13 as MET or NOT MET, a SECURITY section, `OUT_OF_SCOPE`, and one verdict: PASS or FLAWS_FOUND. Give each finding with file and line.
