# Q178 S2w B3c plan r2 (master, lean trial)

Extracted verbatim from session_message ses_df0238e06ffe53Tx.

§1001§ **B3c — PLAN r2** (supersedes r1). Changes from the Codex plan review folded in. No code written. Base `038df38`.

---

## P1 — PAIR

**Functions changed**
- `_publish:1879-1889` — group assembly replaces the per-entry loop (reviewer run → one group `[sidecar, config]`; every other tree singleton, behaviour unchanged).
- `_publish_pinned:1575-1700` → **`_commit_group(...)`** — prepare-all / commit-in-order split.
- **New `_revalidate_published(root_fd, name, staged_ident, staged_bytes)`** — the gap Codex found (below).
- `_publish_file:1554-1556` — delegates one step; main mode unchanged.
- `check_staged:1601-1609`, `attached():1661-1665` — reused per leaf.
- `_verify_approved:821-844` — unchanged, called per commit step (ordinals move).

**The `verify()` gap, closed explicitly.** `check()` verifies only names **not yet published** — after the sidecar rename it no longer covers the sidecar. So **immediately before the config rename**, `_revalidate_published` opens `sidecar` under `root_fd` (`O_NOFOLLOW`), `fstat`s it, and requires: **inode equal to the staged leaf identity**, `st_nlink == 1`, and **bytes equal to the staged new bytes**. Any mismatch → **refuse, and the config is not renamed**.

**Prepare/commit order**
1. No-op filter (`:1869-1878`) unchanged.
2. Groups.
3. Root pinned **once** (`:1806`/`:1860`).
4. **Prepare all**: one work dir via `mkdir(dir_fd=root_fd, 0o700)`; stage both old generations from the frozen snapshot `old[5]` (never re-read from disk) and both new leaves, each `O_EXCL|O_NOFOLLOW` dir_fd-relative, `fchmod`, `fsync`. **A failure here performs zero renames.**
5. **Commit**: `sidecar.bak` → `config.bak` → `sidecar` → **revalidate sidecar** → `config` **last**.
6. **Cleanup**: unlink only inode-matched leaves; `rmdir` only when `attached()`.

**Three interruption outcomes (stated and tested)**

| Interruption point | Live pair | Next run |
|---|---|---|
| During **prepare** (either member) | unchanged, zero renames | may refuse **only** on a leftover scratch dir (P2 message) |
| During **backup-only** | unchanged and internally consistent (old config + old matching sidecar) | succeeds once scratch is gone |
| **Between the live renames** | new sidecar + old config (or, B1 migration, new sidecar + old B1 bytes) | **refuses**: hash mismatch; and for a fresh orphan, the sidecar-present/config-absent offence (`:936-939`) |
| **After the config rename** | new pair valid | no-op rerun succeeds, apart from any leftover scratch |

**Honest limit on the evidence:** an injected exception exercises ordering *and* lets cleanup run; a real process kill cannot be simulated mid-syscall here. So kill-state outcomes are covered by **constructing the post-state** (leftover scratch, orphan sidecar, B1-migration mismatch) and asserting the refusal, not by killing a run.

**Backup-only failure message.** When a backup rename fails, the error **lists exactly which backups completed** and states the **live files are unchanged**. It does **not** claim a later discovery run refuses.

**Threats → handling**
- Work-dir substitution between `mkdir` and use → token + `O_EXCL` + `O_NOFOLLOW` + `fstat` identity → **refuse**.
- Staged leaf swapped/hard-linked → `check_staged`: inode, `nlink==1`, exact bytes → **refuse**.
- **Sidecar replaced between its rename and the config rename** → `_revalidate_published` → **refuse, config not renamed**.
- Backup content raced → old bytes come from the snapshot → nothing to race.
- Swap between `verify()` and `os.replace` → non-CAS window → **documented (P4)**, not claimed closed.
- Cleanup deleting a stranger → inode compare + `attached()` → **refuse/report**.

**Tests (RED assertion on `038df38`)**
- **T0 prepare-failure / zero renames** — raise while staging the **config** leaf; assert **zero renames** and both live files unchanged. **Fails today:** the sidecar is fully published before the config is even staged.
- **T1 backup-only interruption** — raise on the config backup rename; assert both live files unchanged, the message lists the completed backups, and a subsequent run **succeeds**. **Fails today:** the sidecar is already replaced.
- **T2 between-renames, fresh target** — raise on the config rename; next run **refuses** (mismatch). **Kept, labelled CONTROL** (need not fail today).
- **T3 between-renames, B1 migration** — no sidecar before; raise on the config rename; next run **refuses** (sidecar present, config still B1 bytes). Control.
- **T4 orphan sidecar** — sidecar present, config absent → refused by `:936-939`. Control, pins the outcome table.
- **T5 revalidation refusal** — after the sidecar rename, swap the published sidecar for a different file; assert **refusal and config still old bytes**. **Fails today:** there is no revalidation, so the config is renamed.
- **T6 success control** — digest matches, both backups hold old bytes, config `0600`, backups owner-bits, no scratch remains.
- **T7 absent-sidecar** — one backup only, config last.
- **Legitimately updated:** `tests:3787-3788`, `:3842`, `:3696-3715` (ordinals 2/4/8), `:4001-4026`, `:1116`, `:3960`.

**Refusals** (exit 2, `_render_path`): work-dir collision (16 tries then refuse) · root/work dir not a real directory · staged leaf mismatch · **revalidated sidecar mismatch → config not renamed** · backup failure with completed-backup list · identical pair → no write, exit 0.

**P1 forecast — code ~115, tests ~160, total ~275.**

---

## P2 — LEFTOVER WORK DIR (allowlist dropped)

**Spec.** The allowlist is **removed**. Name, mode and emptiness do not prove ownership — emptiness can change between the check and the use. Default **refusal stays**. The message becomes **escaped manual remediation**: it names the directory as a leftover scratch directory from an interrupted derive run, and states the owner may remove it **when derive is not running**. derive never deletes it.

**Why refusal, not tolerance:** a `.derive-v2-*` name is mintable by any same-UID process, and "empty" is not a stable property — tolerating it would place a security decision on a mutable observation. Refusing and naming the remedy keeps the decision with the owner.

**Tests.** **T8** empty `0700` `.derive-v2-<16 hex>` → **refused (exit 2)**, escaped path in the message, the words identifying it as a leftover scratch directory, and the manual-removal guidance; the directory **still exists** afterwards. **T9** control: a plain stray `agent/` directory still gets the **generic** message (proves the specific wording is targeted, not blanket). **T10** two successive successful runs exit 0 and leave no scratch.

**P2 forecast — code ~20, tests ~30, total ~50.**

---

## P3 — DEFERRED, REMOVED FROM B3c

No code, no test, no mention in the diff. The legacy main-mode `mkdtemp` path at `:1557` stays **exactly as it is**. Tier 2 queues it separately with main-mode pinning. **P3 forecast: 0.**

---

## P4 — RESIDUAL-RISK DOCUMENTATION (docstring only)

Module docstring `:2-35` (the r5 spec file is absent), listing:
- created-root provenance — identity taken by lookup **after** `mkdir`, so it cannot be proven;
- **scratch mkdir/open provenance — the work dir's identity is likewise taken after `mkdir` and cannot be proven**;
- non-CAS rename and cleanup windows;
- **process interruption versus power loss — there is no directory `fsync`, so rename ordering is guaranteed against process interruption only, not against power loss**;
- crash mismatch is a **refusal, not a recovery**;
- same-UID mutation of HOME/runtime is outside derive and needs owner-controlled quiescent publication;
- derive never attests launcher or runtime discovery;
- safe ACL refusal for unreadable directories is kept — **never** weakened by a path `chmod`.

**P4 forecast — code (docstring) ~35, tests 0, total ~35.**

---

## Forecast r2 (numstat `038df38`, added+removed, both files)

| Item | Code | Tests | Total |
|---|---|---|---|
| P1 | ~115 | ~160 | **~275** |
| P2 | ~20 | ~30 | **~50** |
| P3 | 0 | 0 | **0** |
| P4 | ~35 | 0 | **~35** |
| **Total** | **~170** | **~190** | **~360** |

**~360 vs cap 400 — 40 headroom** (range 320–395). Dropping P3 freed ~35, which the P1 additions consumed. If P1's order/ordinal rewrites run long I **stop and report**; the split point is P1 alone, then P2+P4.

**NOT COVERED:** the pair is not jointly atomic for a concurrent reader; power-loss durability of rename ordering; sidecar revalidation covers the window before the **config** rename only, not a swap after it (nothing follows); S2a keyed authority; B2b file-tool denies; ACL `chmod`.

**Awaiting "plan approved". No code.**
