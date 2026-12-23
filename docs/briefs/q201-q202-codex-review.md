# Codex diff review: staged native review (Q201) and runner projects (Q202)

Review the diff `git diff 419fa91e HEAD` in this worktree. The tree is the combined candidate of Q201 (U1 to U5) and Q202. Review only; do not change code and do not run tests.

Specs in this worktree:
- `docs/specs/q201-staged-review-spec.md`
- `docs/specs/q201-u5-stage-rework-spec.md` (T11 and section 8 are not in this diff)
- `docs/specs/q202-stage-evidence-spec.md`

Gemini reviewed each unit before this review. U4 had one blocker: the staged START dropped the negotiated identity. The correction is `negotiatedStartIdentity` in `broker/src/sdd-runtime.ts`. Q202 had one blocker: `collectTestEvidence` accepted a bound log of a runner that is not a runner of the project. It now uses `runnersForProject`.

Test evidence on this tree or on its unit trees: the changed test files and the Codex review, gate, stage, policy and validation files pass, 0 fail. The full suite runs after this review.

Look first at:
1. A staged review START that uses the consent of a different commit, tree, branch or path set, or that starts more reviews than `--max-reviews` permits.
2. The path scope of a consent (`assertConsentPaths`, `assertChangedPathsInScope`): a changed path outside the scope that passes, or an empty list that passes.
3. The routing of a staged call to the review clone: a clone of a different project or chain, or a clone that changed after its check.
4. `negotiatedStartIdentity`: a START that gentle-ai refuses, and which therefore uses one review for no result. Examine also the chain starts without `pinnedHead` in `sdd-service.ts` (owner-approved chain and plain root). Do they have the same fault?
5. `host_stage_rework`: a stage with an owner decision, or an `approved` lineage, that the master can return.
6. Q202: a missing or failed run that passes the gate, or a log of a runner of another project that counts as evidence (`checkTests`, `collectTestEvidence`).
7. The merge of Q201 and Q202 in `service.ts`, `staging-chain.ts` and `validation.ts`: a rule that one of them lost.

Risk: high (consent, stage decisions, gate evidence, protected paths).
Threat model: in scope: a confused agent that starts a review without consent, uses a consent for other content, avoids an owner decision, discards good work, or acts on another project or chain; a missing or failed test run that counts as a pass. Out of scope: hostile local users, a compromised broker, a worker that forges its own tests, races that need a hostile process.

Give each finding with file, line, a concrete input and the wrong result. Give NOT MET for each spec statement that the code does not meet. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
