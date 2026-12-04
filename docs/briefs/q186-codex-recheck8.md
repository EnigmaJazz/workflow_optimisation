# Q186 Tier 4 recheck 8 (Codex)

Review commit `fd758d1` in this worktree (`git show fd758d1`). Do not run tests.

Review 7 verdict: CHANGES REQUIRED. (1) The diagnostic append follows a leftover link into a worktree (`scripts/antigravity-tier3-hook.py:317-325`). (2) The S8 draft control names the old tool and key (`docs/specs/q186-spec.md:124`).

Fix (Tier 2, D40 direct route):
1. The log is skipped when `~/.local/state/orca` does not resolve to itself, or when the log or its rotation file is a link. The open uses `O_NOFOLLOW`, `O_APPEND` and mode 0600.
2. Tests plant a link at the log, at the rotation file, and at the state directory. A control writes a plain file. A positive control shows that the new test fails on the old code.
3. S8 step 4 uses `exit_plan_mode`, then `write_file` with `Path` and `Content`. S8 step 3 is pending under amendment 7 and uses `Model: inherit`.

Check only these two items. U3 stays blocked until the owner live checks pass.

Threat model (D41): in scope = accidental breach of Antigravity terms section 6(a)-(c), a Tier 3 worker writing into a repository worktree, quota exhaustion that blocks owner Tier 1 work. Out of scope = hostile actors, compromised account, multi-user, injection beyond the normal review route. Put findings beyond this under OUT_OF_SCOPE; they do not block.

Consent for any native review or merge belongs to the owner. This brief does not carry consent.

Report with `worker_done`: APPROVE or CHANGES REQUIRED, with each item FIXED or NOT FIXED and file:line.
