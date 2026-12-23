# Codex diff review: the sender of the host_codex_review launch (Q207)

Review the staged diff `git diff --cached 0b5a6311` in this worktree (tree `9eab350c166bc42f59074edecf813618be7d8105`). Review only; do not change code and do not run tests.
Spec: `docs/specs/q207-launch-sender-spec.md`, S1 to S3. The owner approved the design.

Test evidence: 8 focused tests failed before the change. Now `orca-codex-review.test.ts` and `codex-review.test.ts` give 45 pass, 0 fail.
Live probes with the Orca CLI gave facts F1 to F5. The full suite runs at the same time as this review.

Look first at:
1. A worker list for which the launch uses a terminal of another worktree, of another Run or of a settled dispatch.
2. A path by which a caller value can become the `--from` value or add an argument.
3. A normal live master that the stricter S1 conditions refuse by mistake.

Risk: medium (the launch step of `host_codex_review`, one protected path).
Threat model: in scope: a launch in the name of a terminal of another worktree or Run, or of a value that the caller gives. Out of scope: hostile Orca output, hostile local users.

Give each finding with file, line, a concrete input and the wrong result. Give MET or NOT MET for each requirement. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
