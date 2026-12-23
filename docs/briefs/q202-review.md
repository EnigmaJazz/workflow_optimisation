# Diff review brief: a test runner names its projects (Q202)

Review the diff `git diff HEAD^ HEAD` in this worktree (tree be9712340df871c106dbc29086cc02e365292b66). Review only; do not change code and do not run tests.
Spec: `docs/specs/q202-stage-evidence-spec.md`, S1 to S7. Correction to fact F6: a two-part id `<project>~<name>` does not exist in the code; a worktree id has three parts.
Test evidence: test-run 42, gate-verdict-auto 42, gate-test-evidence 55, staging-chain-tools 69 and 6 other files, 0 fail.

Look first at:
1. A gate pass with a missing or failed run, with no selected runner, or with a log of a runner of another project (S3). The spec asks that such a log does not count; the code relies on `checkTests`, which reads only the required runners. Is that sufficient?
2. A `projects` value that selects too many or too few projects: `~*`, a near miss (`ab~c`), a two-part stem (S1, S2).
3. An import cycle between `config.ts` and `validation.ts`.
4. `host_codex_review`: does `collectTestEvidence` treat a log of another project's runner as evidence?
5. A runner without `projects`: its behaviour must not change.
6. A wrong instruction in the documents (S7).

Risk: high (gate evidence, protected paths).
Threat model: in scope: a failed or missing run that counts as a pass, or a runner of another project that counts for this one. Out of scope: a worker that forges its own tests, hostile local users.

Give for each S#: MET or NOT MET with file and line. Give each finding with a concrete input and the wrong result. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
