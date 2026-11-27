§1063§ b ## B3d-1 — PLAN r4 (folds every recheck item literally). No code written. Base `fbdabae`.

Tier 2 amendments accepted: **split stands**; **whole-tree/dir-mode and unchanged-run controls are IN B3d-1**.

---

### (1) HIGH — validate parent attachment **and** the live name/type/link count before a no-op return

`_publish_file` (legacy branch) validates in this order, and **the no-op return sits behind the same validation as the rename path**:

1. `refuse_unsafe_destination(dest)`; `created = _create_missing_parent_dirs(...)`; re-check.
2. **`_pin_parent(dest.parent)`** → `(fd, ident)`.
3. **Parent identity** — compare `ident` against **every mkdir identity this run recorded**, i.e. the **`pending_dirs`** entries **plus** the `created` records from this leaf. Mismatch → refuse *"not the directory this run created"*. (`pending_dirs` is the run-wide accumulator, so a directory created for an earlier file is also honoured.)
4. **Parent attachment** — `os.lstat(dest.parent)` must still resolve to `ident`; otherwise refuse *before* any read.
5. **`_read_pinned_live(parent_fd, dest.name)`** — `O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC` under `parent_fd`; `fstat` requiring **`S_ISREG`** and **`st_nlink == 1`**; capture both ns times; `pread`.
6. **Planned-state binding** — planned absent but present now → **refuse, never invent a backup**; planned `"file"` but absent now → **refuse**.
7. **No-op return only after 2–6 have all passed**: identical bytes **and** unchanged inode → genuine no-op (no backup, no write, no announcement). Identical bytes with a **different inode** → **refuse**.
8. **Rename path, backup-first ordering:** the live check (attachment + name + type + link count + bytes/identity) runs **before the FIRST rename** — the backup — and **again before the LIVE rename**, because the file can change in between.
9. `_commit_group`'s existing **parent-only post-check (`verify()` / `verify([])`) is kept unchanged**.
10. **Late refusals name the paths already landed**: the messages prefix `written`, which main mode now threads through `_commit_group`.

---

### (2) HIGH — xattr check on **both staged leaves**, not just the live file

An xattr-free live file does **not** prove the staged leaves are xattr-free: a **parent's default ACL is inherited at creation**, so a staged leaf can carry `system.posix_acl_access` with no live counterpart.

- **After staging both leaves, before any rename:** `os.listxattr(fd)` on **each** staged leaf. Non-empty → **refuse**. Unreadable/uncheckable → **refuse** (fail closed, never assume empty).
- **The live xattr check is re-run at the final validation boundary** (step 8's live check), not only at the initial read.
- **Main backup mode stays exactly as today** — the live file's full mode, **no** `& 0o700`; that mask remains reviewer-only and caller-side.
- **Times:** both `atime_ns` and `mtime_ns` are captured **before** any read, and are applied to each staged leaf **after that leaf's LAST staged pread** (`check_staged` preads before every rename, so the last pread is the one in the commit step), **then `fsync`**, then the rename. This is what keeps a bumped atime from reaching the installed file.

---

### (3) MEDIUM — scratch preflight, scoped and non-creating

Before any publish work, and **before no-op filtering**:
- For **each planned destination parent**: if the parent is **genuinely missing**, **skip it — never create it**; otherwise pin it, `os.listdir(parent_fd)`, and refuse if **any** entry starts with **`.derive-v2-`** (covers the new `-<16 hex>` names and legacy `mkdtemp` names alike). **Every scanned descriptor is closed in a `finally`.**
- **Any error other than `ENOENT` fails closed** — refusal, not a skipped parent.
- **Scope stated explicitly:** the same branch serves **`--target`, the HOME overlay, and `--out`**, because all three publish with `approved is None`; the preflight iterates every planned pair, not just the primary tree.
- **Dry-run no-op reporting is kept**, and **no applied replacement is ever announced for a no-op**: the "replace"/"write" line is emitted only after the no-op decision, from inside `_publish_file`, so a skip prints an unchanged line and never a replacement.

---

### (4) MEDIUM — existing tests updated, plus the required new coverage

**Updated in place:**
- **`:1039-1057`** (a link appears at the file destination after validation). Today's expectation *"replaced, not followed"* is obsolete: with the descriptor contract the live name is no longer a regular single-link file, so the run must **refuse**. The test asserts the **new refusal** and that the live file is unchanged.
- **`:1074-1086`** (the `copy2`-interruption hook). `copy2` is gone; the test is rewritten to assert the **descriptor-prepare contract**: an interrupted stage leaves the previous file complete because **nothing is renamed** before all leaves are staged.
- **`:1163-1178`** direct **no-backup** coverage is kept as is.

**New tests:**
- **fresh parents** — a destination parent created by this run is pinned and its identity matched against the **`pending_dirs`** record;
- **no-op name revalidation** — a no-op whose name changed is refused, and a genuine no-op announces no replacement;
- **inherited-ACL refusal** — a **default ACL on the parent** makes a staged leaf carry an inherited xattr → refusal; **skips with a stated reason** if the filesystem lacks ACL support, with a **positive control** proving the probe detects a propagated default ACL;
- **each scratch spelling independently** — `.derive-v2-<16 hex>` **and** a legacy `mkdtemp`-style name, each in its own test.

---

### Tests with the assertion that fails on `fbdabae`

| Test | Fails on `fbdabae` because |
|---|---|
| **T1 late parent swap (RED)** | path-resolved `os.replace` writes into the substitute; injection fires **before the destination work-dir `mkdir`** |
| **T2 pre-pin no-op read (RED)** — identical bytes, **different inode** | today's `dest.read_bytes()` comparison skips it |
| **T3 fd-bound rename (RED)** — `os.replace` must carry non-None `src_dir_fd` **and** `dst_dir_fd` | legacy rename is path-only |
| **T4a scratch, 16-hex (RED)** / **T4b scratch, legacy spelling (RED)** — identical file content, so the no-op filter would otherwise skip | main mode never scans for scratch |
| **T5 live xattr (RED)** — `user.*` on the live file refused; clean skip with reason if unsupported; **positive control** | today it is carried into the backup |
| **T5b inherited ACL (RED)** — parent default ACL propagates to a staged leaf → refused; clean skip + positive control | today it is installed |
| **T6 ns-times (control)** | pins preserved behaviour |
| **T7 fresh parent (control)** | pins identity-from-`pending_dirs` |
| **T8 no-op revalidation (control)** | pins refusal on name change and no replacement announcement |
| **T9 unchanged-run (control)** | pins that a fully unchanged run writes nothing |
| **T10 whole tree + directory modes (control)** — `{relpath: (mode, sha256)}` plus dir modes vs a literal captured on `fbdabae` | pins byte-identical output |
| **Updated `:1039-1057`, `:1074-1086`** | assert the new refusal and descriptor-prepare contract |

**Every hooked test asserts its injection counter fired.**

---

### Refusals (exit 2, `_render_path` escaped)

parent not a real directory · parent ≠ an identity this run created (`pending_dirs` ∪ `created`) · parent detached · live not `S_ISREG` or `st_nlink ≠ 1` · live present when planned absent · live absent when planned `"file"` · identical bytes with a changed inode · **any xattr on the live destination** · **any xattr on either staged leaf (including an inherited default ACL)** · xattrs uncheckable · live changed between backup and live rename · `.derive-v2-*` scratch (either spelling) · work-dir collision after 16 attempts. Late failures list the paths already published.

---

### Forecast — cap 400, numstat vs `fbdabae`

| Item | Code | Tests | Total |
|---|---|---|---|
| (1) validation before no-op, dual live checks, `pending_dirs` identities, `written` | ~42 | — | **42** |
| (2) staged-leaf xattr checks, final live recheck, times after last pread | ~30 | — | **30** |
| (3) scratch preflight, descriptor hygiene, print relocation, dry-run no-op | ~38 | — | **38** |
| (4) tests: 6 RED, 5 controls, 2 updated, 1 kept | — | ~245 | **245** |
| **Total** | **~110** | **~245** | **~355** |

**≈355 vs 400 — 45 headroom** (range 320–395). This is the tightest of the B3d rounds; if the ACL/whole-tree tests run long I **stop and report the number** rather than compress a test.

**Moved to B3d-2, not planned here:** richer interruption diagnostics, provisional directory-mode documentation, the full empty-dir / `--out` mirror / HOME overlay / nesting controls, and the D4/t5c wording.

**Awaiting "plan approved". No code.**
