# Q178 S2w B3c brief: lean-flow trial

Owner-approved trial, 27/11/26. Tier 2 sends this inline to the OpenCode 2 master after the 10:02 UTC
peak-pause resume. The master cannot read the tracker repository, so everything it needs is below.

---

TIER 2 BRIEF: Q178 S2w unit B3c, run on the LEAN FLOW (owner-approved trial).

First, CANCEL the old B2b planning unit. B2b was committed long ago as ccdd63d; do not plan or write anything for it.

LEAN FLOW for this unit (this replaces the PM/planner/gate pipeline for this unit only):
1. YOU plan, using `explore` subagents only. No planner, no advisors, no Gate 1 or Gate 2, no record-only plan revisions,
   no gentle-ai-verify.
2. Send me the plan with `ask` (or put it on screen) and STOP. Tier 2 and Codex review it. Do not write code before
   Tier 2 replies "plan approved".
3. After approval, hand the approved plan to ONE `pm-odd` session. Tell it to dispatch exactly ONE
   `gentle-ai-worker` with the plan verbatim, with no planner, no advisors, no gates and no verify, and then to return
   the worker's result. The same PM and worker handle any fix rounds.
4. The worker works tests first: it writes each new test, runs it RED on the current code, then implements and runs
   GREEN. It reports RED output and the focused test result.
5. Apply the result to the host worktree (sandbox_apply and host_sandbox_result_install prompts are expected).
   Then report worker_done with the changed files, line ranges, test names and RED evidence. Tier 2 runs the full
   host suite. Codex reviews the diff.

Repository and branch: workflow repo, worktree ~/ai-workspace/worktrees/workflow_optimisation/q178-s2w,
branch feat/q178-s2w, HEAD 038df38 (B3b, owner-committed). Edit ONLY scripts/derive-v2-config.py,
tests/test_derive_v2_config.py and, for the residual-risk section, docs/specs/q178-option3-spec-r5.md if present
in the worktree (otherwise put the residual text in the module docstring of derive). Never commit. Never touch the
untracked odd/ files. Risk class: security-relevant (publish path for reviewer config); Codex reviews with SECURITY.

SIZE: forecast first. The plan must give a line forecast per item. Hard cap is 400 changed lines (numstat vs
038df38, both files summed). Above 400, propose a split instead.

SCOPE (Codex B3 design memo plus items moved to B3c from B3b's eight Codex rechecks):
P1 PAIR (main item). The reviewer publish writes two files, the config and the sidecar `.reviewer-config.sha256`.
   Today each file is published separately in `_publish` -> `_publish_file` -> `_publish_pinned`. Replace this with
   ONE prepare/commit group:
   - stage BOTH new files and BOTH backups (complete old generation) first;
   - publish the backups before either live rename;
   - rename the sidecar first and the config LAST, so a reader seeing the new config also has the new sidecar;
   - keep stable filenames and the legacy absent-sidecar distinction;
   - never auto-restore from backup names;
   - keep no-op behaviour (nothing changes when both are identical);
   - label a partial backup generation non-authoritative;
   - document that two independent filenames cannot be jointly atomic for readers or a crash under this contract.
   Tests inject failures in three places:
   - during prepare/backup: the live pair is unchanged;
   - between the two live renames: the next derive run fails closed, and full old backups exist;
   - a successful changed-pair control: the digest matches, and backups and modes match.
P2 LEFTOVER WORK DIR (Codex Low). A successful publish can leave a `.derive-v2-*` work dir that the next run's
   discovery refuses (derive about :1695 and the discovery screen in `reviewer_discovery_offences` about :918-925).
   Fix it so that one of these holds:
   - a successful run never leaves a work dir it provably owns;
   - discovery treats an empty, owner-only `.derive-v2-*` dir left by a previous run safely (decide which, and
     justify it in the plan).
   Test: two successive successful runs both exit 0.
P3 SCRATCH SETUP on the legacy (non-snapshot) path. `_publish_file` with `old is _UNAPPROVED` still uses
   `tempfile.mkdtemp(dir=dest.parent)` by path (about :1614-1623 and :1992). Either move it into the pinned-root
   mkdir-with-dir_fd pattern that `_publish_pinned` uses, or document why the legacy path is out of scope. A path
   change needs a test.
P4 RESIDUAL-RISK DOCUMENTATION (docs only, no code). Write one section listing what derive cannot guarantee:
   - created-root provenance: the identity is taken by lookup after mkdir, so it cannot be proven;
   - non-CAS rename and cleanup windows: the time between a check and the syscall;
   - crash mismatch is a refusal, not a recovery;
   - same-UID mutation of HOME/runtime is outside derive and needs owner-controlled quiescent publication;
   - derive never attests launcher or runtime discovery.
   Keep safe ACL refusal for unreadable directories. Never weaken it with a path chmod.
OUT OF SCOPE: S2a keyed authority, B2b file-tool denies, ACL chmod support.

PLAN CHECKLIST. The plan must answer each item, in one or two lines:
- Spec: for each P-item, which functions change and why. Use current names: `_publish`, `_publish_file`,
  `_publish_pinned`, `_verify_approved`, `_pin_root`, `reviewer_discovery_offences`.
- Threats: for each new filesystem operation, what a same-UID process could swap between the check and the act,
  and whether this design refuses, reports or documents it. Keep the B3b invariants:
  - the root is pinned once;
  - both rename operands are descriptor-bound;
  - staged leaves are identity- and byte-checked before each rename;
  - cleanup deletes only provably owned entries.
- Tests: for each new test, name the assertion that makes it FAIL on 038df38. Every test must be able to fail;
  an absence assertion needs a positive control.
- Refusals: which input shapes or states are refused, with an exit code and an escaped message (_render_path).
- Forecast: lines per P-item, and the total.

Consent to apply, merge or commit belongs to the owner alone. This brief grants none.
