# Q178 S2w B3d-1 fix round 1 (Tier 2 decision after Opus design review)

HOLD lifted. One fix round on the installed 657-line tree. Hard ceiling 760 changed lines vs fbdabae
(scripts/derive-v2-config.py + tests/test_derive_v2_config.py). If the plan forecasts over 760, stop
and ask before writing. Advice: none (fix cycle). Codex diff recheck follows.

Design: one whole-inode fingerprint compared at one choke point, not field lists per site.

- `_fingerprint(st) -> (dev, ino, S_IFMT, mode, nlink, size, mtime_ns, ctime_ns)`. ctime is the key:
  chmod, link, xattr/ACL, content and utime all bump it and the same user cannot set it.
- `_bind_live(parent, parent_fd, parent_ident, name, expected)`; expected is a fingerprint or ABSENT.
  Parent attachment, then `os.stat(name, dir_fd=parent_fd, follow_symlinks=False)`, then equality.
  Raise DeriveError on any mismatch.
- `_bind_staged(fd, ident, xattrs: bool)`: fstat identity, nlink == 1, listxattr only when xattrs is
  true. xattr refusal is MAIN MODE ONLY; the B3c reviewer publish must not be newly refused.

Call sites:
1. Planning in `_publish`: one lstat gives the planned fingerprint. ENOENT = ABSENT; any other
   error is a refusal (no swallowing, no None).
2. `_read_pinned_live`: fstat again after the read loop; fingerprint must equal the pre-read one.
3. No-op return: `_bind_live` against the planned fingerprint.
4. Replace path: first bind against the planned fingerprint.
5. `_commit_group` per step: check_staged → utime/fsync → `_bind_staged` → verify/`_bind_live` →
   `os.replace`. Nothing slow between the bind and the rename.
6. One `except (DeriveError, OSError)` wrapper round the main-mode loop in `_publish` that prefixes
   landed paths from `written` and never says nothing was published once something landed.
   Remove `_written_note` threading and the old `verify_live` field checks it replaces.

Tests (one parametrised mutation harness; each mutation injected just before os.replace or the
no-op return; each must fail if the named check is removed):
1. chmod live file; 2. same-size rewrite with mtime restored; 3. added hardlink; 4. setxattr on live
file (skip only if the filesystem rejects user xattrs, with a positive control that it can set one);
5. equal-bytes inode swap, replace path and no-op path; 6. parent swap after no-op read;
7. plan-time lstat EACCES refuses; 8. staged-leaf xattr refused in main mode AND reviewer mode with
an xattr/default ACL still publishes; 9. live file mutated from an fsync/utime hook; 10. late refusal
or OSError on the second file names the first as landed; 11. same-size write during pread;
12. positive control: clean run publishes, no-op prints unchanged.
Keep T9/T10 controls green. Keep docstrings short.

Residual risk (documented, not fixed here): microsecond gap between bind and renameat, and writes
through an already-held fd. Race-free fix is renameat2(RENAME_EXCHANGE) via ctypes: a later item.
