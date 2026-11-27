§1055b§

## B3d — PLAN (lean flow). No code written. Base `fbdabae`.

**Name correction first:** there is no `_publish_pinned` in this file. The pinned pattern is **`_pin_root` + `_commit_group`**; the brief's checklist names a function that does not exist, and I plan against the real ones.

### Design decision — reuse `_commit_group` per destination parent

`_publish_file` has **exactly one caller** (`:1988`, always `old=_UNAPPROVED`), so the pinned branch already inside it (`:1591-1601`) is **dead production code**: the machinery is reachable from main mode, merely never taken. Main mode therefore gets **no parallel implementation of the security logic**; it gets **one pin per destination directory**, because `publish` owns a single fd per run (`:1847`/`:1852`) while main mode writes into nested `prompts/`, `skills/`, `plugins/`, `mcp/` destinations.

**D1 — Legacy scratch → pinned parent (code ~78)**

`_publish_file` (`:1544-1617`), legacy branch only:
1. `refuse_unsafe_destination` → `_create_missing_parent_dirs` → re-check (unchanged).
2. `kind = _destination_kind`, `mode` computed exactly as today (`:1585-1590`).
3. **New `_pin_parent(path)`** — `os.open(path, O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)`, `fstat`, return `(fd, ident)`. Any `ELOOP`/non-directory → `DeriveError`.
4. Build `leaves`/`steps`: backup leaf from the **live dest read once here** (bytes, **live dest's full mode**, its times) when `backup is not None and kind == "file"`; new leaf from `src` (bytes, `mode`, `src`'s times). Steps: backup first, then new.
5. `_commit_group(..., target_root=dest.parent, pin={"fd": parent_fd, "ident": parent_ident}, verify=<parent attachment>)` — sleaf names are basenames, so the basename-only namespace is satisfied.
6. `finally: os.close(parent_fd)`; return `created` unchanged.

`_commit_group` gains **three minimal parameters**, none of which alter reviewer behaviour: optional **per-leaf `times`** (`os.utime(fd, ns=…)` after write+fsync); an optional **`context` label** for the "moved away" message (defaults to today's string); `published=None` tolerated. **The `& 0o700` backup mask stays where it is — caller-side** (`:1596`/`:2003`), so the legacy backup keeps the live file's full mode exactly as `copy2` does today.

**D2 — Metadata and modes (code ~10)**

Today `copy2` sets mode+atime+mtime (+ xattrs on Linux) and `chmod` overrides only the mode — so the installed **mtime comes from the source staging file**. The new path reproduces: mode exactly as today, **times via `os.utime(fd)`**, and **drops xattrs deliberately** — propagating arbitrary repo metadata into the live config tree is not a property worth keeping, and it is the only thing `copy2` gave that a descriptor path does not. That drop is stated in the docstring, not implied.

**Threats (per new operation)**

| Operation | Same-UID swap | Outcome |
|---|---|---|
| `open` parent | swapped **before** the open | undetectable in principle — **documented** non-CAS |
| pin + `mkdir(dir_fd)` | work name collides | token+`O_EXCL`+`fstat` identity → **refuse**, 16 tries |
| stage leaves | leaf swapped/hard-linked | `check_staged` inode+`nlink==1`+bytes → **refuse** |
| each rename | parent swapped **after** pin | `verify()` = lstat path vs pinned ident → **refuse before the rename**, nothing lands in a detached dir |
| backup bytes | dest swapped between read and rename | backup may hold previous bytes; live file untouched — **documented** |
| cleanup | stranger in the work dir | inode-matched unlink, `rmdir` only while `attached()` → **refuse/report** |

B3b invariants hold: pinned once per parent; **both** rename operands descriptor-bound (`src_dir_fd=work_fd`, `dst_dir_fd=parent_fd`); staged leaves identity- and byte-checked before every rename; cleanup deletes only provably owned entries.

**Live-path safety**

A new test runs main mode `--target --apply` on `main_source` and compares the **whole output tree** — `{relpath: (mode, sha256)}` for every file and `{relpath: mode}` for every directory — against a **literal map captured on `fbdabae`** before the change. That is the byte-identical claim with evidence; `test_m6`'s single-file pin stays as it is.

**D3 — Tests (assertion that fails on `fbdabae` first)**

| Test | Fails on `fbdabae` because |
|---|---|
| **Late parent swap (RED)** — swap `dest.parent` right after the work dir is created (hook `os.mkdir`); expect refusal, substitute dir empty, original file unchanged | today `os.replace` resolves the path and writes into the substitute |
| **`copy2` retired (RED)** — patch `shutil.copy2` to raise; main-mode `--apply` still succeeds | today the legacy branch calls it (`:1605`, `:1612`) |
| **`mkdtemp` retired (RED)** — patch `tempfile.mkdtemp` to raise; main-mode `--apply` still succeeds | today it creates the work dir (`:1602`) |
| **Late **no-scratch** (RED)** — after a refused main-mode publish, no `.derive-v2-*` dir remains in the destination parent | today `mkdtemp` names it `.derive-v2-*` and only `rmtree` removes it |
| Mode matrix (control) | — pins fresh mode, existing-mode preservation, **and backup = live mode** |
| Nesting (control) | — `skills/…/SKILL.md` arrives under `--target` (no coverage today) |
| `mirror_dirs` (control) | — every staged file lands for `--out` |
| No-op (control) | — unchanged run writes nothing, makes no backup, leaves no scratch (no such test today) |

Controls are labelled as controls, as in B3c: they pin behaviour that must **not** change, and each carries a falsifiable assertion.

**D4 — LOWs (code ~10)**
- `:1632-1637` wording: the no-op rerun claim must say an **abrupt death** leaves scratch the next run refuses (`_commit_group` docstring).
- `tests:4047` — the t5c comment says *"identical bytes"* while its twin carries **previous-generation bytes**. Fix the **comment** (the inode assertion is the point), not the fixture.

**Refusals** (exit 2, `_render_path` escaped): parent not a real directory (`ELOOP`/non-dir) · parent identity changed before a rename · staged leaf inode/link/bytes mismatch · work-dir collision after 16 attempts · unsafe destination (unchanged, pre-existing).

**Forecast — cap 400, numstat vs `fbdabae`, both files**

| Item | Code | Tests | Total |
|---|---|---|---|
| D1 | ~78 | — | **~78** |
| D2 | ~10 | — | **~10** |
| D3 | — | ~167 | **~167** |
| D4 | ~10 | ~4 | **~14** |
| **Total** | **~98** | **~171** | **~269** |

**≈269 vs 400 — 131 headroom** (range 230–320). No split needed; if the full-tree pin runs long I will report before compressing any test.

**OUT OF SCOPE, untouched:** reviewer-mode publish behaviour, S2a keyed authority, ACL `chmod`; safe ACL refusal for unreadable directories stays as-is.

**Awaiting "plan approved". No code.**
