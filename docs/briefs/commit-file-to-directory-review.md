# Diff review brief: host_git_commit, a file replaced by a directory (item 90)

Review the diff `git diff HEAD^ HEAD` in this worktree (base f813ee36, tree 6c8a72e631a8c0322f43cef36f559380dc690bf5). Review only; do not change code and do not run tests.
Spec: `docs/specs/commit-file-to-directory-spec.md`, S1 to S4.
Code: `broker/src/gitops.ts` `buildGitCommitArgv`; `broker/src/service.ts` `assertWorktreeMatchesResult`, `directoryHoldsOther`.
Test evidence (affected files): gitops 47 pass, service-git-commit-session 52 pass, service-sandbox-result-lifecycle 12 pass.

Risk: medium (host commit path).
Threat model: in scope: a commit that takes a file that the result does not hold; a commit that loses a deletion. Out of scope: a hostile local user.

Give for each S#: MET or NOT MET with file and line. Give each finding with a concrete input and the wrong result. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
