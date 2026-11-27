## B3d — PLAN r2 (supersedes r1). No code written. Base `fbdabae`.

Every review item folded. Name correction accepted: `_pin_root` + `_commit_group`; no `_publish_pinned`.

---

### Item 1 — HIGH SECURITY: pin **before** any live read; one descriptor binds bytes, mode and times

**Order in `_publish_file` (legacy branch), replacing r1's order:**
1. `refuse_unsafe_destination(dest)` (path-based, unchanged).
2. `created = _create_missing_parent_dirs(...)`; re-check unsafe (unchanged).
3. **`_pin_parent(dest.parent)`** → `(fd, ident)` via `os.open(O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)` + `fstat`. **No live metadata or byte is read before this point.**
4. **If this run created `dest.parent`**, compare the pinned identity against its mkdir record in `created` — mismatch → refuse *"not the directory this run created"* (this reuses the guard `:1208-1234` already relies on).
5. **`_read_pinned_live(parent_fd, dest.name)`** — one `os.open(name, O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC, dir_fd=parent_fd)`, then `fstat` requiring **`S_ISREG` and `st_nlink == 1`**, then `pread` for the backup bytes, and **mode, atime, mtime and the xattr set all taken from that same descriptor**. One descriptor, one instant: no stat/read race, no path re-resolution.
6. Build leaves/steps from those bindings; `_commit_group(..., target_root=dest.parent, pin={"fd": parent_fd, "ident": parent_ident}, verify=<parent attachment>)`.
7. `finally: os.close(parent_fd)`.

**Pin lifetime: one pin per file, opened and closed inside `_publish_file`.** Each destination may live in a different parent (`prompts/`, `skills/`, `plugins/`, `mcp/`, the HOME overlay), so a run-wide pin map would mean many fds held across the whole publish for no gain; per-file keeps the descriptor count at one and its lifetime bounded by a single file's commit. The cost is one `open`+`fstat` per file. This makes **per-file re-pinning** a stated window rather than an unmentioned one.

**Bounded and documented, explicitly:**
- **Path-based ancestor creation before the pin** — `_create_missing_parent_dirs` still resolves and creates ancestors by path; a same-UID racer can swap an ancestor before we pin. Bounded: the pin then binds whatever the path names at that moment; nothing downstream re-resolves the path.
- **Intermediate-symlink resolution** — `O_NOFOLLOW` covers **only the final component** of the parent open. Intermediate links are refused earlier by `refuse_unsafe_destination`'s ancestor walk; the residual is a link created **between** that walk and the open, which is the same non-CAS class.
- **Per-file re-pinning** — a swap between two files' pins is not detected; each file is individually correct.
- **Check-to-rename** — non-CAS; `verify()` re-checks the parent path against the pinned identity immediately before each rename and refuses, so no byte lands in a detached directory.

---

### Item 2 — HIGH: xattrs are **preserved**, not dropped

Reverses r1. Two distinct attribute sources, stated per leaf:

| Leaf | Bytes | Mode | Times | xattrs |
|---|---|---|---|---|
| **Backup** (`.bak-<stamp>`) | live file, `pread` from the pinned descriptor | **live file's full mode** (no `& 0o700`; that mask stays reviewer-only, caller-side) | live file's atime/mtime, **nanosecond** | **live file's xattrs, copied fd→fd** |
| **New file** | `src` staging bytes | today's rule (`fresh_mode` / existing mode / staged mode) | `src`'s atime/mtime, nanosecond | `src`'s xattrs, fd→fd (preserves today's `copy2` behaviour) |

**Copy mechanism:** `os.listxattr(fd)` → per name `os.getxattr(fd, name)` → `os.setxattr(dst_fd, name, value)`, all fd-based, so no path is re-resolved and the ACL/label bytes move between inodes.
**Failure policy, stated:** `ENOTSUP`/`EOPNOTSUPP`, or `EPERM`/`EACCES` on a `security.`/`trusted.` name, is a **recorded skip** — a capability gap (derive is unprivileged; SELinux labels are not settable without `CAP_MAC_ADMIN`), reported as a note. **Any other error refuses**, so a genuine preservation failure cannot pass silently.

**Order inside staging:** write bytes → `fchmod(mode)` → `os.utime(fd, ns=…)` → xattr copy → **`fsync` last**, so mode, times and metadata are durable together with the data.

---

### Item 3 — MEDIUM: main-mode interruption and retry, defined

B3c's leftover-scratch refusal lives in `reviewer_discovery_offences` and **does not apply to main mode**. Definition:

- **Abrupt death mid main-mode publish** leaves the per-file work dir `.derive-v2-<16hex>` inside whichever destination parent it was created in, plus **any files already published before the death** — a partial publication across several files is possible, because main mode commits file by file. The live files that *were* published are each individually complete (fd→fd rename); the set may be mixed old/new.
- **The next live `derive --apply` must not wedge silently and must not auto-delete scratch.** Design: before pinning a destination parent, main mode lists that parent through its own descriptor; **any** `.derive-v2-<16hex>` entry causes a **refusal** whose escaped message names the directory and says the owner may remove it **when derive is not running**. derive never deletes it.
- **Cleanup diagnostics on a caught error** are `_commit_group`'s existing "left in place: …" text, plus the list of files already published this run — so the operator sees exactly which files landed, not just that something failed.

This is deliberately the same policy as the reviewer root (refuse + manual remediation) rather than a second, quieter one.

---

### Item 4 — MEDIUM: test scoping

- **Split the cleanup control from the late-refusal RED.** The post-refusal "no scratch" assertion is a **control**, because caught-error cleanup already passes on `fbdabae` (and detached scratch may remain by design when the parent itself moved). The **late parent-swap RED** is separate and asserts refusal + live state.
- **Assert the injection fired** in every hooked test (`len(injected) == n`, or the hook's counter), so no test passes because the hook never ran.
- **No broad `copy2`/`mkdtemp` mocks** — `build()` and `TemporaryDirectory` use them. Replaced by a narrow behavioural check: hook `os.replace` and assert that **main-mode** renames carry **non-None `src_dir_fd` and `dst_dir_fd`**. On `fbdabae` the legacy rename is path-only, so the assertion fails; nothing else in the process is affected.
- **Added coverage:** real **empty-directory mirroring** (an empty staged dir is recreated under `--out`), and the **HOME overlay** pair (`.config/opencode/systematic.jsonc` under `<target>/home`) publishing through the pinned path.
- **D4 stays scoped to reviewer wording** (`_commit_group` docstring: abrupt death leaves scratch the next run refuses) plus the **t5c comment** fix at `tests:4047` — the twin carries **previous-generation** bytes; only the comment is wrong, and the inode assertion is the point.

---

### Checklist answers

**Spec** — `_publish` unchanged in wiring (parent pinning is per file, inside `_publish_file`); `_publish_file` legacy branch rewritten to pin-then-read-then-`_commit_group`; new `_pin_parent` and `_read_pinned_live`; `_commit_group` gains optional per-leaf `times`, per-leaf `xattrs`, mode/times **before** fsync, and an optional `context` label; `_pin_root` untouched (reviewer-only). Main mode **reuses** `_commit_group`: duplicating the fd-bound staging/rename/cleanup logic for main mode would create exactly the second implementation that drifts.

**Threats** — table above; every new operation either refuses (pin mismatch, non-regular live file, link count ≠ 1, staged-leaf mismatch, parent detached, scratch present) or is a documented non-CAS window (ancestor creation, intermediate link, per-file re-pin, check-to-rename).

**Live-path safety** — new test runs `--target --apply` on `main_source` and compares the **whole tree** `{relpath: (mode, sha256)}` plus directory modes against a literal map **captured on `fbdabae`** before the change.

**Tests — the assertion that fails on `fbdabae`**

| Test | Fails on `fbdabae` because |
|---|---|
| **Late parent swap (RED)** — swap `dest.parent` after the pin (hook `os.mkdir`), assert refusal + substitute empty + original unchanged + injection fired | today the path-resolved `os.replace` writes into the substitute |
| **Descriptor-bound rename (RED)** — hook `os.replace`, assert non-None `src_dir_fd`/`dst_dir_fd` for main mode | today the legacy rename carries no dir fds |
| **Main-mode leftover scratch (RED)** — plant `.derive-v2-<16hex>`, run `--target --apply`, expect refusal naming it, dir retained | today main mode never looks for scratch |
| Mode + **nanosecond** mtime matrix (control) | pins fresh/existing/backup modes and ns times |
| xattr/ACL preservation on the backup (control, **skips cleanly** with a stated reason if the FS lacks `user.*`; **positive control proves the probe detects them** when present) | |
| Nesting — `skills/…/SKILL.md` under `--target` (control) | |
| Empty-dir mirroring + **HOME overlay** (control) | |
| No-op (control) — unchanged run writes nothing, no backup, no scratch | |
| Cleanup control (split from the RED) | |
| Full-tree `{relpath: (mode, sha256)}` vs `fbdabae` literal (control) | |

**Refusals** (exit 2, `_render_path`): parent not a real directory (`ELOOP`/non-dir) · parent ≠ the identity this run created · live destination not a regular file or `st_nlink ≠ 1` · staged leaf inode/link/bytes mismatch · parent detached before a rename · `.derive-v2-<16hex>` scratch in a destination parent · work-dir collision after 16 attempts.

---

### Forecast r2 — cap 400, numstat vs `fbdabae`

| Item | Code | Tests | Total |
|---|---|---|---|
| 1 — pin-before-read, fd-bound live read | ~45 | — | **45** |
| 2 — xattrs both directions, mode/times before fsync | ~30 | — | **30** |
| 3 — main-mode interruption + scratch refusal | ~18 | — | **18** |
| 4 — `_commit_group` params, D4 wording, t5c | ~23 | — | **23** |
| Tests (3 RED + 6 controls) | — | ~242 | **242** |
| **Total** | **~116** | **~242** | **~358** |

**≈358 vs 400 — 42 headroom** (range 320–395). It fits, but it is the tightest round in this unit. **Pre-declared split if it runs over:** **D-a** = item 1 + item 2 (pinning, live-read binding, xattrs) — ~185; **D-b** = item 3 + item 4 + controls — ~173. I will stop and report rather than compress a test to stay inside 400.

**Awaiting "plan approved". No code.**
