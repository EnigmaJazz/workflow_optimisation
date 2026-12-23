# Diff review brief: plan documents and test runs, no silent loss (item 73)

Review the diff `git diff HEAD^ HEAD` in this worktree (base cea51c79, tree 14236044e7b2d808dfe4bd837f2216df40f4fb3b). Review only; do not change code and do not run tests.
Spec: `docs/specs/plan-data-loss-spec.md`, S1 to S8. All code is in `broker/src/service.ts`.
Test evidence (affected files, 0 fail): plan-doc-write 38, task-mark 26, test-run 21, gate-test-evidence 53, plan-gate-verdict 13, gate-checks 21, plan-doc-commit 18, gate-verdict-auto 37.

Look first at: a document layout that the broker itself writes but `planDocWrite` now refuses; plan data that is still lost with no error; the `exit` and `close` order in `runTestCommand` (two settlements, a lost last output block, a timer that stays).

Risk: medium (broker plan data and evidence).
Threat model: in scope: a confused agent that sends bad plan content; data loss through normal use and through edits by a person; a runner that leaves a child process. Out of scope: a hostile local user, a race in the time between the last check and the rename.

Give for each S#: MET or NOT MET with file and line. Give each finding with a concrete input and the wrong result. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
