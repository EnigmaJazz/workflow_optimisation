# Q178 S2w B3d-1 fix round 2 (Codex diff recheck r2 = CHANGES REQUIRED, msg_3a732813efb2)

Ceiling stays 1010 changed lines vs fbdabae (now 918). Forecast first; if over 1010, stop and ask. Advice: none
(fix cycle). Codex confirmed: the final live bind adjacent to rename is right, reviewer xattr refusal stays off,
the non-CAS gap and B3d-2 exclusions are not blockers. Test 7 is correct.

Findings and the Tier 2 fix direction:

1. HIGH (script :1563, :1866-1918). After utime/fsync only the staged FD is rebound; os.replace uses the leaf
   NAME, so the name, staged bytes and mode are unbound at the rename. Fix: the last staged check before the
   rename binds the NAME too: lstat(leaf, dir_fd=work_fd) identity == fd identity, work dir still attached,
   S_ISREG, nlink 1, mode == leaf_mode, size == len(data), and the bytes. The utime was placed after the last
   pread to avoid an atime bump; resolve that by opening the staged leaf with O_NOATIME (derive owns the file,
   so it is allowed) so the full check_staged can run AFTER utime/fsync, immediately before the live bind and
   rename. If O_NOATIME is refused (EPERM), fall back to the current order and say so in a comment; do not
   silently drop the byte check.
2. MEDIUM (:1936-1938, :2230-2234, :2273). False zero-publish or omitted landed paths. Every refusal or OSError
   after any rename landed must name the landed paths: the rename-failure message in _commit_group ("nothing
   further was published") must list `published`; the main-mode wrapper must not re-raise an inner "nothing
   was published" when a rename inside that call already landed (append to `written` at the rename, not after);
   the _commit_group call and the _finalise_dir loop (:2273 onwards) need the same landed-path wrapper.
3. MEDIUM (:1908, :2183). Reviewer (non-main) mode got new checks (_bind_staged identity/nlink, plan-time
   fingerprint) despite the main-only scope. Gate every new B3d-1 check to main mode so the reviewer path is
   byte-for-byte the fbdabae behaviour, except where B3d-1 explicitly intends a change (state any you keep).
4. MEDIUM (:1891-1895). fchmod to the full mode happens before the writes; a write clears setuid/setgid bits.
   Create with 0o600, write, fsync, THEN fchmod to leaf_mode, then fsync.
5. Tests (:1702-1724). Test 8 must put the ACL/xattr on the STAGED leaf (not the live file) and prove it was
   the staged leaf that was refused; test 9 must fire at the FINAL fsync before the rename, not the first.
   Add mutation tests for 1 (leaf name swapped after utime/fsync is refused; staged mode changed is refused),
   2 (a failure after the first rename names it, including in _finalise_dir), 3 (reviewer publish with the new
   checks disabled behaves as fbdabae), 4 (a setgid leaf mode survives). Each asserts its fault fired.

Then finish and request install. Tier 2 answers the install prompt and does the restore if the broker refuses.
