# Codex diff recheck round 2: Q178 S2w B3d-1 (main-mode publish)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none.

Review the UNCOMMITTED diff in ~/ai-workspace/worktrees/workflow_optimisation/q178-s2w (branch feat/q178-s2w)
against base fbdabae: `git diff fbdabae -- scripts/derive-v2-config.py tests/test_derive_v2_config.py`
(918 changed lines: script 329/80, tests 496/13; owner-approved ceiling 1010). Ignore untracked odd/ files.
Do not run tests (Tier 2 ran them on the host: 1467 OK, skipped 1; manifest check ok). Do not edit.

Your round 1 (CHANGES REQUIRED) found: HIGH1 no-op return not rebound to pinned parent / live inode;
HIGH2 separate lstat observations, identity error swallowed at plan time; HIGH3 mode/mtime drift missed and
checks ran before pread/utime/fsync; HIGH4 staged xattrs checked once and xattr refusal must be main-mode only
(B3c reviewer publish must not be newly refused); MEDIUM5 late refusals omit landed paths / OSError may claim
nothing was published.

Fix design (Tier 2 decision after an Opus design review): one whole-inode fingerprint
`_fingerprint(st) = (dev, ino, S_IFMT, mode, nlink, size, mtime_ns, ctime_ns)` compared at one choke point.
`_bind_live(parent, parent_fd, parent_ident, name, expected)` (expected = fingerprint or _ABSENT) does
attachment, stat(name, dir_fd, follow_symlinks=False), equality. `_bind_staged(fd, ident, xattrs)` with
listxattr only in main mode. Call sites: plan-time lstat (ENOENT = absent, other errors refuse); fstat after the
_read_pinned_live loop; no-op return; first replace bind; in _commit_group check_staged -> utime/fsync ->
_bind_staged -> _bind_live -> os.replace; one wrapper in _publish naming landed paths from `written`.

Check:
1. Each round-1 finding is closed as a class, not only at the cited line. Name any bind point still missing.
2. No slow I/O between the final bind and the rename it guards.
3. Reviewer (non-main) mode behaviour is unchanged from fbdabae except where B3d-1 intends.
4. Every refusal after the first landed rename names landed paths; none says nothing was published.
5. Tests: each of the 12 B3dFingerprint tests asserts its fault actually fired and would fail if the
   matching check were removed (mutation-style). Tier 2 verified on a clean fbdabae tree that all 12, and
   T1-T8, fail or error there; T9/T10 controls pass there. test_7_a was rewritten so the fault reaches the
   plan-time lstat on Python 3.15 (Path.lstat -> os.lstat); confirm it is version-independent and not vacuous.
6. Known and accepted, do not re-raise as blocking: the gap between the final bind and renameat (no
   compare-and-rename on Linux; renameat2 RENAME_EXCHANGE is a later item); dry-run by-path read asymmetry
   and pre-existing _linked_ancestor swallowing non-ENOENT errors (both B3d-2).

Output: APPROVE or CHANGES REQUIRED, findings with severity and file:line, and a SECURITY section
(symlink/TOCTOU, privilege, partial-publish integrity).
