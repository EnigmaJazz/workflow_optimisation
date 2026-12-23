# Diff review brief: lineage to clone route (Q201 U3)

Review the diff `git diff HEAD^ HEAD` in this worktree (base 71d5c78f, tree f02d5582b52043dfbeb1197cccf7d464224f48c0). Review only; do not change code and do not run tests.
Spec: `docs/specs/q201-staged-review-spec.md`, S19, S20, facts F8 to F10, test T8. U1, U2 and U4 are not in this diff.
Test evidence (affected files, 0 fail): q174-consent-binding 75, service-host-tools 94, lineage-owner-release 31, q158-capture-binding 19, and 9 more files.

Differences from the spec that Tier 2 accepted. Judge each one:
1. A lens-context call at the plain root for a clone-bound lineage that is not routed is now refused.
2. STATUS does not compare the clone HEAD with the recorded result. This is the present behaviour at the clone path.
3. The refusal code is `capture_input_path_unsupported`, because `server.ts` sends only lowercase codes. `input: "-"` stays permitted.

Look first at:
1. A route for a session that does not own the lineage, or from another worktree or the root of a worktree lineage.
2. A clone path that comes from the request.
3. A provider call before a refusal.
4. An operation that uses `gateCapture` but does not use the route, or uses the plain path after the route.
5. A changed result for a lineage without a clone record.

Risk: high (review guard, protected path).
Threat model: in scope: a confused agent that starts a review on content outside the approved work, starts more reviews than approved, or uses a consent of another project, worktree or chain label. Out of scope: hostile local users, a compromised broker, races that need a hostile process.

Give for each S#: MET or NOT MET with file and line. Give each finding with a concrete input and the wrong result. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
