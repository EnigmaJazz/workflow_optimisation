# Recheck brief: correction of the Q201 U4 review findings

Review the diff `git diff HEAD^ HEAD` in this worktree (tree 98079fdbb722ff557ec06926e67a43e65b3c5956). It corrects your U4 report (`~/orca/advice/agent-sandbox-integration/q201-u4-review.md`). Review only; do not change code and do not run tests.
Spec: `docs/specs/q201-staged-review-spec.md`, S12 to S18.

Proof on gentle-ai 5.3.0 (throwaway clone): before the correction, START gave status 1, `Error: review start --agent requires a negotiated --contract`. After it, START gave status 0 and `"state": "reviewing"`.
Test evidence: q201-staged-start 53 pass, q174-consent-binding 79 pass, and 46 other affected files with 0 fail.

Answer these questions:
1. Is Blocker 1 closed? Does each wrong, missing or disagreeing `contract`, `projection` or `lineage` refuse before the consent reservation?
2. Are the non-blocking points 1, 2, 3 (`committedOnly`) and 4 closed?
3. `bindPinnedReviewStart` now uses the shared function `negotiatedStartIdentity`. Is its behaviour the same as before?
4. The fixture of `q174` B1 changed to the provider's real `workspace` answer. Is a check now weaker?
5. Does the correction add a new fault?

Risk: high (consent guard, protected paths).
Threat model: in scope: a confused agent that starts a review on content outside the approved work, starts more reviews than approved, or uses a consent of another project, worktree or chain label. Out of scope: hostile local users, a compromised broker, races that need a hostile process.

Give each finding with a concrete input and the wrong result. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
