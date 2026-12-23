# Diff review brief: path consent record (Q201 U1)

Review the diff `git diff HEAD^ HEAD` in this worktree (base 71d5c78f, tree ae75d506c68e951ffa6a75a243c2d96f16260ff6). Review only; do not change code and do not run tests.
Spec: `docs/specs/q201-staged-review-spec.md`, S1 to S7, section 5, and tests T1 to T3. U2, U3 and U4 are not in this diff.
Test evidence (affected files, 0 fail): review-consent 118, review-consent-paths 10, sandboxctl-consent-args 36, sandboxctl-consent-e2e 27.

Look first at:
1. A path record that can fund a review now. U1 must fund none; the path check comes with U4.
2. A path list that the owner did not sign, or that the banner or the list shows in a wrong form.
3. An old proof or an old stored record that changes its bytes or its result.
4. A path pattern that is wider than the spec permits.
5. A second arm that uses the paths of an earlier arm.

Risk: high (consent guard, protected paths).
Threat model: in scope: a confused agent that starts a review on content outside the approved work, starts more reviews than approved, or uses a consent of another project, worktree or chain label. Out of scope: hostile local users, a compromised broker, races that need a hostile process.

Give for each S#: MET or NOT MET with file and line. Give each finding with a concrete input and the wrong result. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
