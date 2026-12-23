# Codex diff review: Run list entries without a workspace (Q206)

Review the staged diff `git diff --cached 99e763ee` in this worktree (tree `b1b738b6bc3cdecf3518dfae7a14bcb07bf1d616`). Review only; do not change code and do not run tests.
Spec: `docs/specs/q206-run-list-spec.md`, S1 to S3.

Test evidence: the new test failed before the change. After it, `orca-codex-review.test.ts` and `codex-review.test.ts` give 44 pass, 0 fail.
The corrected parser accepts the live `worker-list` output that the deployed parser refuses. The full suite runs after this review.

Look first at:
1. An entry list for which the parser now returns a live dispatch that does not use `projectRoot` or is not in this Run.
2. Another reader of the same `worker-list` output that has the same fault.

Risk: medium (Run check of `host_codex_review`, one protected path).
Threat model: in scope: a review that starts for a worktree or a Run with no live dispatch. Out of scope: hostile Orca output, hostile local users.

Give each finding with file, line, a concrete input and the wrong result. Give MET or NOT MET for each requirement. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
