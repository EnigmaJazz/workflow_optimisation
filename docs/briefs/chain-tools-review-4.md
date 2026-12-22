# Codex review brief, round 4: staging chain tools (Q108)

Worktree: `~/ai-workspace/worktrees/agent-sandbox-integration/chain-tools`, branch `feat/chain-tools`, HEAD `8a8438c8`. Review the staged diff (`git diff --cached`, tree `8800b725b63c3da7b7ecf1b02c2ba6a72ba07ac7`). Do not run tests. Do not edit files.

This is a recheck of B1 (S4, S4a, S5). Rounds 2 and 3 gave MET for the other requirements. Round 3 reviewed tree `82baf03de79286ab063b57b042328ebb1137285e`. The delta: `git diff 82baf03de79286ab063b57b042328ebb1137285e 8800b725b63c3da7b7ecf1b02c2ba6a72ba07ac7`.

## Fix for round 3

`restoreCleanupAllocations` now reads each record separately (`SessionStore.sessionIDs()`, then `get`). An unreadable record does not drop the holds of the other records. It also holds one slot itself, because it can hide a live worker, so the accounting before the first admission is never too low for these workers. The broker writes one log entry for it. If the directory read fails, the constructor throws and the broker does not start.

## Evidence

The new test (one corrupt record between two failed cleanups) failed before the fix. After it, 45 broker test files: 1234 pass, 16 skip, 0 fail. Type check (`typescript@5.9.3`, `tsc --noEmit -p broker/tsconfig.json`): exit code 2 with 1052 errors for the base and for this tree. The change adds no type error. The full suite runs now.

Decided by Tier 2, not a finding: other workers that survive a broker stop stay uncounted, as before this change (`docs/TODO.md`, "Worker release gaps"). Old `APPLY_PENDING` records name workers, and a general restore would hold their slots with no path that frees them.
Known before this change: `adapter.remove` and `adapter.stop` do not throw on a timeout, for all release paths.

Risk: high (broker lifecycle, permission surface).
Threat model: in scope: a session other than the orchestrator that creates, binds or reads a chain; a stage that starts from a baseline that the broker did not derive; a writer that was put on a chain but starts as an ordinary worker; two sessions on one stage. Out of scope: a hostile owner account, a hostile OpenCode host process, the choice of a wrong label. Put findings beyond this under `OUT_OF_SCOPE`. They do not block.

Return S1 to S13 as MET or NOT MET, a SECURITY section, `OUT_OF_SCOPE`, and one verdict: PASS or FLAWS_FOUND. Give each finding with file and line.
