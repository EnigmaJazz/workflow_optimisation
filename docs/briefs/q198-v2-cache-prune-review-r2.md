# Q198: Codex round 2 recheck of the V2 plugin cache prune

Review `git diff 9d6ba90f..ebccd59a4713b5e8e523e6002dafe8b83eaa45c5` in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q198-v2-cache-prune`. The acceptance criteria S1 to S9 are in
`/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q198-v2-cache-prune-review.md`. Round 1 returned FLAWS_FOUND with S2, S3, S6 and S9 not met.

Risk class: high (the script deletes directories without a prompt)
Threat model: in scope: deletion of the active copy, of a copy that a running OpenCode process uses, of the rollback copy, or of a path outside the exact cache shape; a symlink that redirects a delete; a race between selection and deletion; a silent permanent skip that defeats the outcome. Out of scope: hostile plugins or same-user processes that attack the script, multi-user hosts, enterprise adversaries.

## Fixes to check

1. Process configuration: `OPENCODE_CONFIG`, `OPENCODE_CONFIG_DIR` and `OPENCODE_CONFIG_CONTENT` cause a skip, unless they name this configuration.
2. Rejection after load: the script keeps each copy from the newest pre-start copy without a marker onwards. If there is none, it keeps all copies below the reference.
3. Configuration race: `find_stale` reads the configuration again after the process scan and the selection, and refuses if it changed. A window of a few file operations before `rmtree` stays. A copy lost in that window can be installed again from npm.
4. Linked cache path: the script stops with exit 2 if a component of the cache path is a symbolic link.

Known limit, in the docstring: the script does not read project configuration files.

## Evidence

- Five new test methods failed or pinned a control before the fix. The 54 tests in the three affected files pass after it.
- Dry-run on the live V2 cache: the same 6 stale copies, about 343 MiB. No delete has run.

Do not edit, commit, run tests or build. Return a verdict for S2, S3, S6 and S9, then `PASS` or `FLAWS_FOUND`,
findings with `file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
