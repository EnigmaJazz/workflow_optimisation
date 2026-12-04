# Q186 Tier 4 recheck 9 (Codex)

Review HEAD of this worktree against `fd758d1` (`git diff fd758d1 HEAD`). Do not run tests.

Recheck 8: item 2 FIXED. Item 1 NOT FIXED: mkdir can follow a leftover ancestor link before validation; link tests can skip cleanup and do not assert that a rotation link suppresses the append.

Fix:
1. Before mkdir, the hook checks `~/.local`, `~/.local/state` and `~/.local/state/orca` in order. If any is a link, it writes no log. After mkdir it keeps the realpath, log-link and rotation-link checks and the `O_NOFOLLOW` open.
2. The link tests are now five separate tests with `addCleanup`: log link, rotation link (asserts the log content is unchanged), state directory link, ancestor link (asserts no `orca` directory appears in the worktree), and a plain-file control.

Tier 2 results: 97 tests OK at HEAD. With the `fd758d1` hook, `test_ancestor_link_is_checked_before_mkdir` fails; the other log tests pass there, because `fd758d1` already covered them.

Check only item 1. U3 stays blocked until the owner live checks pass.

Threat model (D41): in scope = accidental breach of Antigravity terms section 6(a)-(c), a Tier 3 worker writing into a repository worktree, quota exhaustion that blocks owner Tier 1 work. Out of scope = hostile actors, compromised account, multi-user, injection beyond the normal review route. Put findings beyond this under OUT_OF_SCOPE; they do not block.

Consent for any native review or merge belongs to the owner. This brief does not carry consent.

Report with `worker_done`: APPROVE or CHANGES REQUIRED, with item 1 FIXED or NOT FIXED and file:line.
