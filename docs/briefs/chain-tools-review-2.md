# Codex review brief, round 2: staging chain tools (Q108)

Worktree: `~/ai-workspace/worktrees/agent-sandbox-integration/chain-tools`, branch `feat/chain-tools`, HEAD `8a8438c8`. Review the staged diff (`git diff --cached`, tree `92be427796927cb94641592f859a34eb3b8efe92`). Do not run tests. Do not edit files.

Spec: `docs/specs/chain-tools-spec.md`, S1 to S13, with the new S4a and S4b. Round 1 reviewed tree `d7dd7ba9e324c9be9b92e184c24b6b11a7ce7681`. To see only the fix: `git diff d7dd7ba9e324c9be9b92e184c24b6b11a7ce7681 92be427796927cb94641592f859a34eb3b8efe92`.

## Fixes for round 1

- **B1 (S4a)** `removeFailedCreation` does the stop and the removal independently. The slot and the worker name are released only after a confirmed removal: the removal succeeded, `createWorker` was not called, or `adapter.listNames()` does not hold the name. If not, the record stays `FAILED_CLOSED` with the worker name and `workerState: "FAILED"`, the slot stays as a held allocation, and the idle sweep retries. `FAILED_CLEANUP_STATES` now includes `FAILED_CLOSED`. The direct and the queued creation use the same code.
- **B2 (S4b)** `closePendingWorker` closes a `SANDBOX_ACTIVE` record with `chainPending` as `FAILED_CLOSED` and removes the worker without an export. The shared release body of the sweeps, the pressure pass and the disconnect reap calls it, and `discardResult` calls it. Prepare, keep and apply refuse `chainPending` in each state. The `cleanup` option of `requireActiveWorker` is removed.

## Evidence

Tests first: 8 tests of `staging-chain-tools` failed before the fix. After it: 29 pass, 0 fail. The 29 broker test files that touch worker creation, release or the reaper: 836 pass, 16 skip, 0 fail. The full suite did not run yet; it runs after a PASS.

Type check (Tier 2, `typescript@5.9.3`, `tsc --noEmit -p broker/tsconfig.json`): exit code 2 with 1052 errors for the base and for this tree. The change adds no type error.

## Check

- B1 and B2 are closed, and no other path releases the slot or the name of a worker without a confirmed removal after a failed creation.
- `closePendingWorker` cannot run during a normal creation (the creation holds the lifecycle claim until the bind is complete).
- The new `FAILED_CLOSED` retry removes no worker that can hold unexported edits.

Known before this change, not part of it: `adapter.remove` and `adapter.stop` do not throw on a timeout, for all release paths.
Accepted by Tier 2, not a finding: if a pending writer starts after the previous stage is finished, it gets the next stage. The broker operations accept each `readOnlyAgents` identity as before; the tool admission limits the tools to `gentle-orchestrator`.

Risk: high (broker lifecycle, permission surface).
Threat model: in scope: a session other than the orchestrator that creates, binds or reads a chain; a stage that starts from a baseline that the broker did not derive; a writer that was put on a chain but starts as an ordinary worker; two sessions on one stage. Out of scope: a hostile owner account, a hostile OpenCode host process, the choice of a wrong label. Put findings beyond this under `OUT_OF_SCOPE`. They do not block.

Return S1 to S13 as MET or NOT MET, a SECURITY section, `OUT_OF_SCOPE`, and one verdict: PASS or FLAWS_FOUND. Give each finding with file and line.
