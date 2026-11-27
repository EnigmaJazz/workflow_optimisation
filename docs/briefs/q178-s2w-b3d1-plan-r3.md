§1059b§ ## B3d-1 — PLAN r3 (B3d-1 only, per Tier 2's split). No code written. Base `fbdabae`.

Accepted decisions: **split now** (B3d-2 planned after B3d-1 is committed); **xattrs are never copied** — a live destination carrying **any** xattr is **refused**, which removes mode/ACL reconciliation entirely.

---

### (1) HIGH — every main-apply live read moves under the per-file parent pin

**Order in `_publish_file` (legacy branch):**
1. `refuse_unsafe_destination(dest)` (unchanged).
2. `created = _create_missing_parent_dirs(...)`; re-check (unchanged).
3. **`_pin_parent(dest.parent)`** → `(fd, ident)`; if this run created that directory, compare against its mkdir record → mismatch refuses.
4. **`_read_pinned_live(parent_fd, dest.name)`** — `os.open(name, O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC, dir_fd=parent_fd)`, `fstat`, require **`S_ISREG`** and **`st_nlink == 1`** (a **refusal**, consistent with `:179-200` already rejecting hardlinks), capture **atime/mtime in ns**, then `pread`.
5. **Planned-absent vs newly-present** — the plan's `kind` is now binding: **absent at plan time but present at publish → refuse, and never invent a backup**; **planned `"file"` but absent now → refuse** (the bytes we would back up no longer exist).
6. **No-op comparison moves here**, under the pin: `src` bytes vs the pinned live bytes, plus the plan-time inode. Identical bytes **and** the same inode → genuine no-op (no backup, no write). Identical bytes with a **different inode** → **refuse**, not skip.
7. Stage, then **immediately before `os.replace`**, recheck the live name's inode and link count (or its absence, for planned-absent) through the pinned fd; any change → refuse.
8. `_commit_group(..., pin=parent_pin, verify=<parent attachment>)`; `written` is now wired through so late refusals can name what already landed.

**The no-op comparison at `:1971-1989` is removed from `_publish`**; main mode no longer reads `dest.read_bytes()` by path anywhere.

**Documented limits, stated in code:**
- **One fd is not a snapshot of concurrent in-place writes** — a writer modifying the file during our `pread` can yield a mixed byte image; we bind the bytes we read, not a version.
- **`O_NOFOLLOW` on the parent covers only its basename** — intermediate components are resolved by the kernel; the ancestor-link refusal in `refuse_unsafe_destination` is the earlier guard, and the residual is a link created in between.
- **The last check cannot become a prevention** — `_commit_group`'s post-rename verification can only **report** a rename into a detached inode, never prevent it (POSIX has no compare-and-swap rename).

---

### (2) Xattr refusal + nanosecond times

**Refusal, not copy.** After the pinned `fstat`, `os.listxattr(fd)`; **any** name (including `system.posix_acl_*`) → **refuse before any rename**, exit 2, escaped message naming the file and the offending attribute names (values never shown). New files get **no** xattrs — staging has none, and we set none. Mode stays **exactly** today's rule.

**Nanosecond times:** both `st_atime_ns` and `st_mtime_ns` are captured **before** any read; for the live leaf from the pinned descriptor, for the new leaf from the staging file **before** its bytes are read. Times are applied to the staged leaf **after the last read**, then `fsync` — so reading cannot leave the installed file with a bumped atime.

---

### (3) Scratch retry guard ships with the new producer

**Before pinning, and before no-op filtering**, `_publish` runs a pre-pass over **each planned destination parent**: pin it, `os.listdir(parent_fd)`, and refuse if **any** entry starts with **`.derive-v2-`** — covering both the new `-<16 hex>` names and legacy `mkdtemp` names. Remediation text is escaped: names the directory, says the owner may remove it **when derive is not running**, and states derive never deletes it. Because the scan precedes the no-op filter, a run whose files are all unchanged is still covered.

**Late refusals report what landed:** pin errors, xattr refusals and pre-rename rechecks prefix their message with **the paths already published this run** (`written`), so a partial main-mode publish is never reported as if nothing happened.

---

### (4) Tests — the assertion that fails on `fbdabae`

| Test | Fails on `fbdabae` because | Injection |
|---|---|---|
| **T1 late parent swap (RED)** | the path-resolved `os.replace` writes into the substitute directory | hook fires on the **destination work-dir** `mkdir`, counter asserted |
| **T2 pre-pin no-op read (RED)** — plan `"file"`, then swap in a **different inode with identical bytes** | today's `dest.read_bytes()` comparison skips as a no-op and never notices the swap | `swap_inode` helper; counter asserted |
| **T3 fd-bound rename (RED)** — hook `os.replace`, require non-None `src_dir_fd` **and** `dst_dir_fd` for main mode | today the legacy rename is path-only | counter asserted |
| **T4 main-mode scratch (RED)** — plant `.derive-v2-<16hex>` **and** a legacy `mkdtemp`-style name, with **identical file content** so the no-op filter would otherwise skip | today main mode never scans for scratch and succeeds | counter asserted |
| **T5 xattr refusal (RED)** — a `user.*` attribute on the live destination is refused; **skips cleanly with a stated reason** if the filesystem lacks `user.*`, plus a **positive control** proving the probe detects them | today the attribute is silently carried into the backup | n/a |
| **T6 ns-times (control)** — distinct `atime`/`mtime` ns on the staging source survive onto the installed file | pins preserved behaviour | — |

**Every hooked test asserts its injection fired**, so no test can pass because the hook never ran.

---

### Refusals (exit 2, `_render_path` escaped)

parent not a real directory · parent ≠ the identity this run created · live destination not `S_ISREG` or `st_nlink ≠ 1` · live destination present when planned absent · live destination absent when planned `"file"` · identical bytes with a changed inode · live name changed between read and replacement · **any xattr on the live destination** · `.derive-v2-*` scratch in any planned destination parent · work-dir collision after 16 attempts. Late failures list the paths already published.

---

### Forecast — cap 400, numstat vs `fbdabae`

| Item | Code | Tests | Total |
|---|---|---|---|
| (1) pin, fd-bound read, no-op relocation, absent/present, pre-replace recheck, `written` wiring | ~58 | — | **58** |
| (2) xattr refusal + ns times | ~18 | — | **18** |
| (3) scratch pre-pass + late-refusal reporting | ~28 | — | **28** |
| (4) tests T1–T6 | — | ~155 | **155** |
| **Total** | **~104** | **~155** | **~259** |

**≈259 vs 400 — 141 headroom** (range 225–295). No split needed inside B3d-1.

**Deferred to B3d-2, not planned here:** interruption diagnostics beyond listing completed paths; provisional directory-mode documentation (`:1490-1517`, `:2019-2024`); the empty-dir, `--out` mirror, HOME overlay, nesting, no-op and whole-tree controls; the D4 reviewer wording and the t5c comment fix.

**Awaiting "plan approved". No code.**
