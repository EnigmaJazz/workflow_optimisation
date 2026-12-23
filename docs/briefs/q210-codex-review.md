# Codex diff review: a passive stage cannot be approved (Q210)

Review the staged diff `git diff --cached 221eec89` in this worktree (tree `73f7803eac35c9ec83c39dd81372637dde7cfadc`). Review only; do not change code and do not run tests.

Fault: `gentle-ai review assess --json` (5.3.0) returns `"risk": "passive"` with `"review_due": false` for a documentation-only stage. The broker accepted only `high`, `medium` and `low`, so `stageApprove` refused the stage with `STAGE_ASSESS_FAILED` (broker log, 23/12/26 16:40:14 UTC).

Requirements:
- S1. `risk: "passive"` with an own `review_due: false` gives tier `passive`, and the stage can be approved.
- S2. `risk: "passive"` with `review_due: true` is refused as review due. With no boolean `review_due` it is refused as a failed assessment. `assessmentTier` gives `high` for both.
- S3. All other values keep their result: `high`, `medium`, `low`, an unknown risk, an explicit tier, and the candidate check.

Test evidence: 3 tests failed before the change. After it, 9 affected test files give 456 pass, 0 fail. The full suite runs at the same time as this review.

Look first at:
1. Each caller of `assessmentTier` and `assertAssessmentEnvelope`, for example the task tick path. Find a caller for which `passive` now removes a check that `high` made.
2. An envelope that is approved now and must be refused.

Risk: medium (approval gate, one protected path).
Threat model: in scope: a stage that needs a review and is approved without one. Out of scope: a hostile gentle-ai binary, hostile local users.

Give each finding with file, line, a concrete input and the wrong result. Give MET or NOT MET for each requirement. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
