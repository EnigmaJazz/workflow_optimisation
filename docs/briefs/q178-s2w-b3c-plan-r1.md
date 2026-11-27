# Q178 S2w B3c plan r1 (master, lean trial, 10:37 UTC 27/11/26)

Extracted verbatim from the master's OpenCode session (session_message, ses_df0238e06ffe53Tx).
§989§ **Q178 S2w B3c — plan for Tier 2 + Codex review. No code written. Stopping here for "plan approved".**

`ROUTE: substantial security-relevant change | intent: authorized change | route: lean flow (owner-approved trial) | specialist: explore → plan → pm-odd → one gentle-ai-worker | basis: Tier 2 lean-flow brief`

Base `038df38` verified (`feat/q178-s2w`). `docs/specs/q178-option3-spec-r5.md` **does not exist** (glob = 0; `docs/specs/` holds six unrelated files) → **P4 goes in the module docstring (`:2-35`), which has no residual/limits section today.**

---

## P1 — PAIR (main item)

**Spec.** Reviewer publication is already **one `publish()` preflight**; what is per-file is the *commit* (`_publish:1879-1889` calls `_publish_file` per entry, each opening its own work dir). Change:
- `_publish:1879-1889` — partition `entries` into groups. When `approved is not None` (reviewer run) form **one group of both entries, ordered `[sidecar, config]`**; every other tree keeps **singleton** groups (behaviour unchanged).
- `_publish_pinned:1575-1700` → `_commit_group(...)`: **one** work dir, stage **all** leaves, then commit in caller order; per step `check_staged` (`:1601-1609`) + `verify()` then `os.replace(src_dir_fd=work_fd, dst_dir_fd=root_fd)`.
- `_publish_file:1554-1556` delegates to the group with a single step, preserving today's behaviour for main mode.
- **Commit order:** all backups (`sidecar.bak`, then `config.bak`), then `sidecar`, then `config` **last**.
- **Partial backup generation is labelled non-authoritative**: if ≥1 backup landed and a later backup fails, the error says so.
- **No-op** unchanged (`:1869-1878` filter runs before grouping). **Never restores** from `.bak-*` (no code path reads it). **Legacy absent-sidecar:** sidecar entry has `kind="absent"` → no sidecar backup; group still commits config last.
- **Doc comment:** two independent filenames cannot be jointly atomic for a reader or a crash; the contract is *refuse*, not *recover*.

**Threats (same-UID window → outcome).** Work-dir `mkdir(dir_fd=root_fd, 0o700)`: token+`O_EXCL`+`O_NOFOLLOW`+`fstat` identity → **refuse**. Staged leaf writes: dir_fd-relative, `O_EXCL|O_NOFOLLOW`, `fchmod`, `fsync` → **refuse** on any mismatch. Backup renames: names frozen in the plan (`:1824`), old bytes frozen in `old[5]` → the live file is never re-read. Live renames re-run `verify()` (root inode + approved names) immediately before each `os.replace`; the check→syscall window is non-CAS → **documented (P4)**. Cleanup deletes only inode-matched leaves and `rmdir` only when `attached()` → **refuse/report**, never delete a stranger.

**Tests (each can fail on `038df38`).**
- **T1 order proof**: wrap `os.replace` and record destination names → expect `[sidecar.bak, config.bak, sidecar, config]`. **Fails today**: today's sequence interleaves (`sidecar.bak, sidecar, config.bak, config`).
- **T2 backup-phase failure**: raise on the **config** backup rename → both live files unchanged. **Fails today**: the sidecar is already replaced before the config backup.
- **T3 between-live-renames failure**: raise on the config rename → next run **refuses** (fail closed) and **both** backups hold old bytes; a third run does **not** auto-restore.
- **T4 success control**: digest matches; both backups hold old bytes; config `0600`; backups owner-bits-only.
- **T5 absent-sidecar**: legacy B1 config → no sidecar backup, one backup total, config committed last.
- **Existing tests legitimately updated**: the rename-order/ordinal pins at `tests:3787-3788`, `:3842`, `:3696-3715` (ordinals 2/4/8), `:4001-4026`, plus exact-listing assertions `:1116`, `:3960`.

## P2 — LEFTOVER WORK DIR

**Spec.** Discovery is a **name allowlist over `iterdir()`** and refuses *any* unexpected directory (`:913-925`), emptiness/mode never examined. Two facts decide the fix: a successful run already `rmdir`s only when attached (`:1683-1688`), so a leftover means a leaf unlink or `rmdir` failed **after** the renames landed. **Chosen: tolerate a leftover it provably owns.** Allowlist an entry that is a **directory**, **not a symlink**, mode **exactly `0700`**, **empty**, and named `^\.derive-v2-[0-9a-f]{16}$`; everything else stays refused. *Justification:* an empty directory carries no config bytes to merge; the token shape is the one this script mints; V2 discovers `opencode.json`/`.jsonc`, `.opencode`, `.claude`, `.agents`, `AGENTS.md` — all still screened by the existing sweeps (`:907-911`, `_config_name_offences:847-862`), so an empty dir is inert. Non-empty, wrong-mode, symlinked or non-token `.derive-v2-*` stays an offence.

**Threats.** An attacker pre-creating an empty `0700` dir with a guessed token gains nothing (nothing to merge, nothing executable). A **non-empty** one is still refused, so it cannot smuggle content. No cleanup change, so no new delete path.

**Tests.** T6: an empty `0700 .derive-v2-<16 hex>` in the root → run **exits 0** (**fails today: refused at `:925`**). T7 positive controls: non-empty / `0755` / symlink / non-hex name → refused. T8: two successive successes exit 0 **and** no work dir remains (test does the publish→publish walk that no test does today; `state():3639` hides it).

## P3 — SCRATCH SETUP, legacy path

**Spec.** `_publish_file:1557` is the **only** `mkdtemp` in the script; the pinned path already uses `os.mkdir(dir_fd=root_fd)` (`:1612`). Change: after `_create_missing_parent_dirs` (`:1541`), open **`dest.parent` itself** (`O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC`), `fstat` it, and create/stage the work dir through that fd, matching `_publish_pinned`. `ELOOP`/non-regular → **refuse**, never fall back to a path.

**Threats.** Today `mkdtemp` resolves `dest.parent` **by path** after the parent chain was created, so a swapped parent is followed. With the fd, the work dir is created in the inode we opened and every staged leaf is written dir_fd-relative. Dest renames keep the existing `os.replace(staged_new, dest)` path form (a change there belongs with main-mode pinning, out of scope).

**Tests.** T9: patch `tempfile.mkdtemp` to raise → legacy publish **still succeeds** (**fails today: it is called**). T10: a symlinked `dest.parent` → refusal (no path fallback).

## P4 — RESIDUAL-RISK DOCUMENTATION (docs only)

One section in the **module docstring `:2-35`** (the r5 spec file is absent) listing exactly: created-root provenance is taken by lookup after `mkdir` and cannot be proven; non-CAS rename and cleanup windows; crash mismatch is a **refusal, not a recovery**; same-UID mutation of HOME/runtime is outside derive and needs owner-controlled quiescent publication; derive never attests launcher or runtime discovery. Safe ACL refusal for unreadable directories stays as-is — **never** weakened by a path `chmod`.

## Refusals

| State | Behaviour |
|---|---|
| Work-dir name collision | retry ×16, then refuse, exit 2 |
| Work dir / parent not a real dir (`ELOOP`, non-regular) | refuse, exit 2, `_render_path` escaped |
| Staged leaf inode/bytes mismatch before rename | refuse, exit 2 |
| Partial backup generation | refuse, message labels it **non-authoritative** |
| `.derive-v2-*` non-empty / wrong mode / symlink / bad token | refuse, exit 2 |
| Both files identical | no write, no backup, exit 0 |

## Forecast (numstat `038df38`, added+removed, both files)

| Item | Impl | Tests | Total |
|---|---|---|---|
| P1 | ~95 | ~140 (5 new + order-pin updates) | **~235** |
| P2 | ~15 | ~30 | **~45** |
| P3 | ~20 | ~15 | **~35** |
| P4 | ~25 (docstring) | 0 | **~25** |
| **Total** | **~155** | **~185** | **~340** |

**≈340 against the 400 cap — 60 headroom.** Range 290–380. If P1's order-test rewrite runs long I will stop and report rather than compress it; the split point would be P1 alone, then P2+P3+P4.

## Not covered

P1 does **not** make the pair jointly atomic for a concurrent reader — only ordered and crash-consistent-by-refusal. P3 does not move the **destination rename** to fd-relative form. S2a keyed authority, B2b file-tool denies and ACL `chmod` support stay out of scope. No commit, no merge.

**Awaiting "plan approved" before any code.**


