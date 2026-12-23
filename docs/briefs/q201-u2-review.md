# Diff review brief: review clone reuse and worktree projects (Q201 U2)

Review the diff `git diff HEAD^ HEAD` in this worktree (base 71d5c78f, tree facb66d6fa2140b1a3a20275c5d9d9246250dc95). Review only; do not change code and do not run tests.
Spec: `docs/specs/q201-staged-review-spec.md`, S8 to S11 and S21, facts F3 to F7, tests T4, T5 (S11 part) and T9. U1, U3 and U4 are not in this diff.
Test evidence (affected files, 0 fail): review-clone 108, q174-consent-binding 67, staging-stage-decisions 98, service-host-tools 94, and 13 more files.

The implementer reports these differences from the spec. Judge each one:
1. S9 checks more: the work tree root, an empty `status` with ignored files, the index flags and the replace refs.
2. S10 uses a set in memory (`adoptedClones`), because a creator that timed out can delete a leaf that a later call reused.
3. The `ls-files` read has the usual output cap. A very large repository refuses the reuse; nothing is deleted.

Look first at:
1. A clone that is reused but does not show the pinned result, or belongs to another project, chain, stage or attempt.
2. A reused clone that is deleted, or a new clone that stays after a due assessment.
3. The removed condition in `resolveReviewStartBinding`: a chain of the root project from a worktree, or the reverse.
4. A stage approval that passes without an acknowledged review.
5. Two calls at the same time on one clone path.

Risk: high (review guard, protected paths).
Threat model: in scope: a confused agent that starts a review on content outside the approved work, starts more reviews than approved, or uses a consent of another project, worktree or chain label. Out of scope: hostile local users, a compromised broker, races that need a hostile process.

Give for each S#: MET or NOT MET with file and line. Give each finding with a concrete input and the wrong result. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
