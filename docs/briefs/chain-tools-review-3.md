# Codex review brief, round 3: staging chain tools (Q108)

Worktree: `~/ai-workspace/worktrees/agent-sandbox-integration/chain-tools`, branch `feat/chain-tools`, HEAD `8a8438c8`. Review the staged diff (`git diff --cached`, tree `82baf03de79286ab063b57b042328ebb1137285e`). Do not run tests. Do not edit files.

This is a recheck of B1 (S4, S4a, S5). Round 2 gave MET for the other requirements on tree `92be427796927cb94641592f859a34eb3b8efe92`. The delta: `git diff 92be427796927cb94641592f859a34eb3b8efe92 82baf03de79286ab063b57b042328ebb1137285e`.

## Fixes

- **Restart:** `restoreCleanupAllocations` runs in the `BrokerServer` constructor, before the first admission. It adds one held allocation for each record that waits for a failed cleanup, and for each `SANDBOX_ACTIVE` record with `chainPending`. The sweeps free the slot with the removal.
- **Retry:** `releaseWorker` accepts confirmed absence (`adapter.listNames()` was read and does not hold the name) for a worker in state `FAILED` only. An unreadable list keeps the worker and the slot.

## Evidence

Two new tests failed before the fix. After it, 40 broker test files (creation, release, reaper, server): 1058 pass, 16 skip, 0 fail. Type check (`typescript@5.9.3`, `tsc --noEmit -p broker/tsconfig.json`): exit code 2 with 1052 errors for the base and for this tree. The change adds no type error. The full suite runs after a PASS.

Decided by Tier 2, not a finding: other workers that survive a broker stop stay uncounted, as before this change (`docs/TODO.md`, "Worker release gaps"). Old `APPLY_PENDING` records name workers, and a general restore would hold their slots with no path that frees them.
Known before this change: `adapter.remove` and `adapter.stop` do not throw on a timeout, for all release paths.

Risk: high (broker lifecycle, permission surface).
Threat model: in scope: a session other than the orchestrator that creates, binds or reads a chain; a stage that starts from a baseline that the broker did not derive; a writer that was put on a chain but starts as an ordinary worker; two sessions on one stage. Out of scope: a hostile owner account, a hostile OpenCode host process, the choice of a wrong label. Put findings beyond this under `OUT_OF_SCOPE`. They do not block.

Return S1 to S13 as MET or NOT MET, a SECURITY section, `OUT_OF_SCOPE`, and one verdict: PASS or FLAWS_FOUND. Give each finding with file and line.
