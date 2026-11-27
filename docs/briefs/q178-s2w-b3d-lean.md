# Q178 S2w B3d brief: lean flow

Tier 2 sends this inline to the OpenCode 2 master, 27/11/26. B3c (lean-flow trial) was approved by Codex in one plan
review and two diff rounds and owner-committed as fbdabae; B3d runs on the same lean flow (Tier 2 routing decision).

---

TIER 2 BRIEF: Q178 S2w unit B3d, LEAN FLOW (same as B3c).

LEAN FLOW:
1. YOU plan, using `explore` subagents only. No planner, no advisors, no Gate 1 or Gate 2, no record-only plan revisions,
   no gentle-ai-verify.
2. Put the plan on screen and STOP. Tier 2 and Codex review it. Do not write code before Tier 2 replies "plan approved".
3. After approval, hand the approved plan to ONE fresh `pm-odd` session. Tell it to dispatch exactly ONE
   `gentle-ai-worker` with the plan verbatim (no planner, advisors, gates or verify) and return the worker's result.
   The same PM and worker handle any fix rounds. The worker must first confirm the host baseline is fbdabae.
4. Tests first: write each new test, run it RED on fbdabae, then implement and run GREEN. Report RED output and the
   focused test result.
5. Apply the result to the host worktree (sandbox_apply and host_sandbox_result_install prompts are expected), then
   report numstat, changed line ranges, test names and RED evidence. Tier 2 runs the full host suite; Codex reviews.

Repository and branch: workflow repo, worktree ~/ai-workspace/worktrees/workflow_optimisation/q178-s2w, branch
feat/q178-s2w, HEAD fbdabae (B3c, owner-committed). Edit ONLY scripts/derive-v2-config.py and
tests/test_derive_v2_config.py. Never commit. Never touch the untracked odd/ files.
Risk class: HIGH. The main-mode (non-reviewer) publish path is what the live V2 `derive --apply` runs, so a regression
here breaks the owner's live config derivation. Codex reviews with SECURITY.

SIZE: forecast first, per item. Hard cap 400 changed lines (numstat vs fbdabae, both files summed). If the forecast is
above 400, propose a split (for example D1 pinning/scratch, D2 metadata and mode preservation) instead.

SCOPE (deferred from B3c; Codex plan review msg_4fda1c9c8907 P3 HIGH, and recheck msg_7bce3f154383 LOWs):
D1 LEGACY SCRATCH. `_publish_file` (about :1544) with `old is _UNAPPROVED` still creates its work dir by path:
   `tempfile.mkdtemp(prefix=".derive-v2-", dir=str(dest.parent))` (about :1602) and copies with `shutil.copy2` by path
   (:1605, :1612). Move the main-mode path onto the pinned-root pattern B3b/B3c use for reviewer mode: pin the
   destination parent once (dev, ino), `mkdir(dir_fd=parent_fd, 0o700)`, stage leaves with O_EXCL|O_NOFOLLOW,
   rename with both operands descriptor-bound (src_dir_fd = work fd, dst_dir_fd = pinned parent fd), and clean up
   only inode-matched leaves, rmdir only while attached. Validate parent identity and attachment before each rename.
D2 METADATA AND MODES. Today `copy2` carries metadata and the installed mode is set explicitly (docstring :1559).
   The descriptor-based staging must preserve the same observable result: installed mode as today (fresh_mode or the
   existing file's mode), mtime/permission behaviour as today for existing files. State exactly what copy2 preserved
   that the new path keeps or drops, and test the modes.
D3 TESTS. Late parent-swap RED (swap the destination parent after pinning, before the rename: refused, live file
   unchanged); mode control (fresh and existing modes preserved); nesting control (nested destination dirs, e.g. the
   plugins/ and skills/ mirrors); mirror control (a mirror_dirs publish still lands every file). Plus a no-op control:
   an unchanged main-mode run changes nothing and leaves no scratch.
D4 LOWs from B3c recheck: the no-op rerun wording after the final rename assumes scratch cleanup
   (derive-v2-config.py about :1632-1637): make it state that an abrupt death leaves scratch the next run refuses.
   The t5c twin uses old-generation bytes despite its "identical bytes" comment (test file about :4031, :4047): fix the
   comment or the bytes so they agree.
OUT OF SCOPE: reviewer-mode publish (done in B3b/B3c; do not change its behaviour), S2a keyed authority, ACL chmod
support. Keep safe ACL refusal for unreadable directories.

PLAN CHECKLIST (one or two lines each):
- Spec: per D-item, which functions change and why (`_publish`, `_publish_file`, `_publish_pinned`, `_commit_group`,
  `_pin_root`). Say whether main mode reuses `_publish_pinned`/`_commit_group` or gets a parallel path, and why.
- Threats: for each new filesystem operation, what a same-UID process could swap between check and act, and whether the
  design refuses, reports or documents it. Keep the B3b invariants (pinned once, both rename operands descriptor-bound,
  staged leaves identity- and byte-checked before rename, cleanup deletes only provably owned entries).
- Live-path safety: how you prove the live V2 `derive --apply` output is byte-identical before and after (a test that
  runs main mode on a fixture tree and compares the full output tree and modes against fbdabae behaviour).
- Tests: for each new test, the assertion that makes it FAIL on fbdabae. Every test must be able to fail; an absence
  assertion needs a positive control.
- Refusals: which states are refused, with exit code and escaped message (_render_path).
- Forecast: lines per D-item and total.

Consent to apply, merge or commit belongs to the owner alone. This brief grants none.
