# Codex diff review: stage test runner for the sandbox repository (Q205)

Review the staged diff `git diff --cached 99e763ee` in this worktree (tree `527cc095fcf2b682cf8b71fcd9ca359e7029a89e`). Review only; do not change code and do not run tests.
Spec: `docs/specs/q205-stage-runner-spec.md`, S1 to S6. The owner approved the design, with `v2-reviewer-server.test.ts` left on the host.

Test evidence: `scripts/stage-tests` ran in a throwaway worker (live image, 2 CPU, 2 GiB, no network, user `nobody`) with the same script and tests:
exit 0, 156 of 156 files, 86 s, and the Git worktree was clean after the run. Before the `service-logs` correction, the same run gave exit 1.
The `prepareResult` test failed before the change and passes after it. The full suite runs after this review.

Look first at:
1. An input or a state for which `scripts/stage-tests` exits 0 but a file that must run did not run or did not pass.
2. An effect of the longer `prepareResult` client timeout on the other requests of the same client, or on the broker lifecycle claim.
3. The runner entry in `docs/config-manifest-host-tools.md` compared with `parseTestRunners` and `runnersForProject`. The project id is `sandbox-integration`, and its worktree ids start with `worktrees~agent-sandbox-integration~`.

Risk: medium (gate evidence, one protected path).
Threat model: in scope: a failed, partial or missing run that counts as a pass; a hidden exclusion. Out of scope: a worker that forges its own tests or edits the runner script, hostile local users.

Give each finding with file, line, a concrete input and the wrong result. Give MET or NOT MET for each requirement. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
