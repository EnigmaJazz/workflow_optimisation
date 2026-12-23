# Delta recheck brief: plan documents and test runs (item 73)

Review only the delta `git diff HEAD^ HEAD` in this worktree (tree 3dc45abad3dee2f2976dab6d9c2246069625bd35). HEAD^ is the commit d912047c that you reviewed before (FLAWS_FOUND). Review only; do not change code and do not run tests.
Spec: `docs/specs/plan-data-loss-spec.md`, S6 and the new S9. Code: `runTestCommand` and `appendTaskMarkTick` in `broker/src/service.ts`.

Corrections:
1. Blocker, part 1: the first cause (timeout or output cap) stops the run timer and starts one SIGKILL timer. New test: truncated run that ignores SIGTERM (failed before with `timedOut: true` after 3 s).
2. Blocker, part 2: `exit` clears the SIGKILL timer. `settle` can still run a second time from `close`; a second resolve of a promise has no effect, so there is no guard.
3. S9: `taskMark` appends to the one Ticks section in each layout. This corrects your two `appendTaskMarkTick` findings.
Not changed: a line that starts with an inline triple-backtick span is refused (closed failure, no data loss).
Test evidence (0 fail): task-mark 27, test-run 22, plan-doc-write 38, gate-test-evidence 53, plan-gate-verdict 13, gate-checks 21, plan-doc-commit 18, gate-verdict-auto 37.

Risk: medium.
Threat model: in scope: a confused agent that sends bad plan content; data loss through normal use and through edits by a person; a runner that leaves a child process. Out of scope: a hostile local user, a race in the time between the last check and the rename.

Give for the blocker: CLOSED or OPEN, and for S6 and S9: MET or NOT MET, with file and line. Report a new finding only if the delta causes it. End with PASS or FLAWS_FOUND.
