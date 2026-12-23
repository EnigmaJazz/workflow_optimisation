# Codex diff review: START identity and removed project folders (Q203)

Review the staged diff `git diff --cached 8c347071` in this worktree (tree `83a9e0f59405ee6e4060de804f97f00e03ca6d4a`). Review only; do not change code and do not run tests.

Spec: `docs/specs/q203-start-identity-spec.md`. It corrects your finding of 23/12/26 on ordinary START, and one fault that the first live staged review found.

Test evidence on this tree: `q203-start-identity` 22 pass, `review-clone` 111 pass, `q174-consent-binding` 79 pass, `q201-staged-start` 53 pass, and all other test files that use these modules pass. The full suite runs after this review. The new tests failed before the change.

Look first at:
1. A START that can still spend a consent or an owner approval and then be refused for a cause that the broker knew before.
2. A caller value that changes what the owner approved, or that the broker sends but did not compare.
3. The direct pinned branch together with an owner approval: `approvedCandidate.startIdentity` goes into `bindPinnedReviewStart`.
4. `existingRealPath` in `review-clone.ts`: a clone root inside a project that now passes.

Risk: high (consent use, protected paths).
Threat model: in scope: a confused agent that omits or changes a START argument, and a consent that is spent on a START which cannot run. Out of scope: hostile local users, a compromised provider binary, races that need a hostile process.

Give each finding with file, line, a concrete input and the wrong result. Give NOT MET for each spec statement that the code does not meet. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
