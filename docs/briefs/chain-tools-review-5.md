# Codex review brief, round 5: staging chain tools (Q108)

Worktree: `~/ai-workspace/worktrees/agent-sandbox-integration/chain-tools`, branch `feat/chain-tools`, HEAD `8a8438c8`. Review the staged diff (`git diff --cached`, tree `e204da86b17ef6593f8de9d6a78c8d290b89c247`). Do not run tests. Do not edit files.

This is a recheck of B1 (S4, S4a, S5). Rounds 2 to 4 gave MET for the other requirements. Round 4 reviewed tree `8800b725b63c3da7b7ecf1b02c2ba6a72ba07ac7`. The delta: `git diff 8800b725b63c3da7b7ecf1b02c2ba6a72ba07ac7 e204da86b17ef6593f8de9d6a78c8d290b89c247`.

## Fix for round 4

`SessionStore.list` takes an optional `onUnreadable` callback. With it, an unreadable record is reported and the readable records are returned. Without it, the method throws as before. The three release passes (`sweepIdle`, `sweepUnfinished`, `releaseUnderPressure`) and `restoreCleanupAllocations` use it. `sweepStateArtifacts` still throws on purpose: it deletes files that have no record, and an unreadable record must not look like a missing one.

## Evidence

The new test failed before the fix. With a corrupt record present, it frees two failed cleanups through the idle sweep, one unbound worker through the pressure pass and one through the unfinished sweep. After the fix, the staging-chain-tools, reaper, state, queue and release tests: 195 pass, 0 fail. The full suite runs now; on the tree of round 4 it gave 3450 pass, 16 skip, 0 fail at umask 0002. Type check (`typescript@5.9.3`, `tsc --noEmit -p broker/tsconfig.json`): exit code 2 with 1052 errors for the base and for this tree. The change adds no type error.

Decided by Tier 2, not a finding: other workers that survive a broker stop stay uncounted, as before this change (`docs/TODO.md`, "Worker release gaps"). Old `APPLY_PENDING` records name workers, and a general restore would hold their slots with no path that frees them.
Known before this change: `adapter.remove` and `adapter.stop` do not throw on a timeout, for all release paths.

Risk: high (broker lifecycle, permission surface).
Threat model: in scope: a session other than the orchestrator that creates, binds or reads a chain; a stage that starts from a baseline that the broker did not derive; a writer that was put on a chain but starts as an ordinary worker; two sessions on one stage. Out of scope: a hostile owner account, a hostile OpenCode host process, the choice of a wrong label. Put findings beyond this under `OUT_OF_SCOPE`. They do not block.

Return S1 to S13 as MET or NOT MET, a SECURITY section, `OUT_OF_SCOPE`, and one verdict: PASS or FLAWS_FOUND. Give each finding with file and line.
