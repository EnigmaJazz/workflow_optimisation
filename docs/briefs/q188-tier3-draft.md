# Q188 Independent Plan Draft: Pace-Aware Routing and Antigravity Implementer

Change ID: q188-route-impl | Base: 40b0b3018b11d57c92e4db700bf2d25e94fc728a | Model: Gemini 4 Neon (High)

## 1. Proposed units

Order matters: Unit 1 lands on main (where scripts/usage_ledger.py route lives); Units 2-4 land on the tracker branch (Enigmajazz/multi-tier-orchestration-spec) in order. Draft mode stays unchanged.

### Unit 1 (main, ~260 lines): Pace-aware routing and implement task

- **Files:** scripts/usage_ledger.py, scripts/usage-ledger.thresholds.json, tests/test_usage_ledger.py
- **Risk:** item 3 (changes existing route ranking contract and thresholds config schema consumed by Tier 2)
- **Changes:**
  - Add optional config keys validated in load_config (exit 3 on invalid): window_hours ({"7d": 168, "month": 720}; for month derive actual calendar-month hours from resets_at back one calendar month when available) and pace_min_elapsed_hours ({"7d": 6, "month": 24}).
  - Add route_tasks["implement"] = ["opencode", "antigravity", "claude"]. Allow antigravity in plan and implement; reject antigravity in question and codex in implement (exit 3).
  - Add long_window_pace(db, sub, window, sample, now, cfg) alongside long_window_surplus():
    - Compute hours_left = (resets_at - now) / 3600. If resets_at is null, pace is unknown. If resets_at <= now on a fresh sample (window just reset), used_pct = 0 and pace is unknown (never negative hours_left).
    - Compute hours_elapsed = max(0.0, W - hours_left) (clamped for clock skew and Claude +1h truncation pad).
    - Compute cycle pace burn pace_burn = used_pct / max(hours_elapsed, pace_min_elapsed_hours) (floors early-reset spikes while still flagging bursts). Let effective_burn = max(pace_burn, recent_24h_burn) when 24h same-cycle burn is known, else pace_burn.
    - Compute signed projected_free = min(long_headroom, 100.0 - (used_pct + effective_burn * hours_left)). Values >= 0 mean spare quota at reset; values < 0 mean the pool will run out before reset.
  - Pool aggregation in route_pool() keeps the retained-pin worst-case rule: if any eligible member has projected_free < 0, pool tier is deficit with min(projected_free); else if all eligible members have projected_free >= 0, pool tier is spare with min(projected_free); else unknown.
  - Rank eligible pools in route() by tier:
    1. expiring (Q187 preserved: all eligible members inside use_before_reset_hours, surplus >= min_surplus, and projected_free >= 0): smallest hours_left, then largest surplus.
    2. spare (projected_free >= 0): largest min(projected_free, headroom) so a hot 5h window ranks below a cool pool, then largest projected_free.
    3. unknown (missing resets_at or just reset): largest headroom.
    4. deficit (projected_free < 0): largest projected_free (least negative first), then largest headroom.
    - Tie-break: question (opencode, codex, claude), plan (antigravity, codex, claude), implement (opencode, antigravity, claude).
  - Keep existing JSON/text keys (eligible, headroom, expiring, surplus, hours_left, reason, ranked, choice) and add hours_elapsed, projected_free, pace_tier.
- **Acceptance checks (tests first, observe RED before fix):**
  - 05/12 case: Claude (7d 26%, 20h elapsed / 148h left, 5h 77%) -> deficit (-118.4); Antigravity (7d 5.7%, 142h left) -> spare (+63.2); opencode-go (month 98%) -> ineligible; route --task implement selects antigravity over claude.
  - Pool at 61% with 24h left (expiring surplus) beats pool at 26% with 148h left (deficit).
  - Early-reset floor: 2% used 1h after reset stays spare; 25% used 1h after reset goes deficit.
  - Recent 24h burst overrides low cycle-to-date average via max(pace_burn, recent_24h_burn).
  - Missing resets_at ranks in unknown (below spare, above deficit); elapsed resets_at on fresh sample gives used_pct 0 and non-negative hours_left.
  - Multi-member opencode pool takes worst-case member (deficit if either eligible member is deficit).
  - --task implement accepts antigravity and rejects codex (exit 3); --task question rejects antigravity (exit 3); existing Q183/Q187 tests pass; real thresholds config loads.

### Unit 2 (tracker, ~320 lines): Contained test runner and hook implementer mode

- **Files:** scripts/tier3-run-tests.py (new), scripts/antigravity-tier3-hook.py, tests/test_q186_tier3.py
- **Risk:** item 2 (security guard widening inside tier3-* namespace) and item 3 (shared hook contract for draft mode)
- **Changes:**
  - Add host-pinned test wrapper scripts/tier3-run-tests.py (invoked only by its stable tracker path, never from the editable worktree):
    - Verify cwd equals the registered tier3-worker.json worktree with mode == "implement".
    - Create a fresh tempfile.TemporaryDirectory and run with HOME, XDG_CONFIG_HOME, XDG_DATA_HOME, XDG_STATE_HOME, XDG_CACHE_HOME, TMPDIR, USAGE_LEDGER_DB, and SYSTEMATIC_ROUTING_GUARD_STATE_ROOT pointed inside it, plus GIT_CONFIG_GLOBAL=/dev/null and GIT_CONFIG_NOSYSTEM=1.
    - Allow only explicit runners via subprocess.run(..., shell=False, cwd=wt, timeout=180): unittest (python3 -m unittest with -v/discover/-s/-p/dotted-name/relative path in wt), bun-test (bun test with -t/relative path in wt), pytest (python3 -m pytest with -q/-v/-x/-k/-m/relative path in wt). Reject absolute paths, .., -c, --rootdir outside wt, and unknown flags.
  - Extend scripts/antigravity-tier3-hook.py:
    - load_slot(): accept optional mode ("draft" default when omitted; "implement" requires worktree basename tier3-impl-* and 40-hex baseCommit). Unknown mode or wrong prefix fails closed.
    - Keep draft mode completely unchanged (exact Q186 read/write/command/orca rules and tier3-readonly: reasons).
    - Implementer mode (mode == "implement", reason prefix tier3-impl:):
      - Reads: allow read_file (Path, StartLine, EndLine, ByteOffset) plus existing READ_ARGS inside sc.wt.
      - Writes: allow write_file, edit_file (Path, Target, Replacement, Edits) and legacy write tools only for targets whose realpath and existing parent components lie strictly inside sc.wt, denying .git, .git/*, .codegraph, .codegraph/*, symlinks, hard links (st_nlink > 1), non-regular files, and ~/orca/plan-drafts/*.
      - Commands: keep read-only draft commands (plus git --no-pager diff --no-ext-diff --no-textconv --stat), allow exact /usr/bin/python3 <TRACKER_CHECKOUT>/scripts/tier3-run-tests.py <runner> [args...], allow orca orchestration ask and worker_done without --report-path. Deny git commit/push/add/reset/checkout/merge/rebase/clean/worktree, verify-workflow.sh, derive-v2-config.py, changeset.py, systemctl, bare python3/bun/bash/sh, rm/mv/cp, MCP tools, and invoke_subagent. Keep exit_plan_mode allowed.
- **Acceptance checks (tests first, RED before fix; every denial paired with a positive control):**
  - Draft mode regression: all existing Q186 hook tests pass; positive control write_file to registered draft allowed vs repo file denied.
  - Scope/slot: ordinary worktree returns {} vs tier3-impl-a decides; invalid mode or implement mode in non-impl worktree denies, paired with valid tier3-impl-a slot allowing pwd.
  - Implementer writes: write_file and edit_file on wt/src.py allowed (control), paired with denials for ../outside.py, symlink wt/esc, hard link, wt/.git, wt/.git/config, wt/.codegraph/idx, and draft path.
  - Implementer commands: pinned tier3-run-tests.py unittest tests/test_ok.py allowed (control), paired with denials for worktree-local ./scripts/tier3-run-tests.py, git commit, git push, git add, bash verify-workflow.sh, python3 -c, bun test, rm, systemctl, and worker_done --report-path.
  - Test wrapper containment: fake test writes $HOME/probe and verifies real $HOME/probe is untouched (positive control: temp $HOME/probe written and test exits 0); timeout kills hung test; ../outside.py rejected.

### Unit 3 (tracker, ~260 lines): Dispatch, single-slot reservation, and release

- **Files:** scripts/dispatch-worker.sh, scripts/release-settled-workers.py, tests/test_q186_tier3.py
- **Risk:** item 2 (launch guard and slot concurrency) and item 3 (shared dispatch/release CLI)
- **Changes:**
  - scripts/dispatch-worker.sh: add Tier 3-only --tier3-mode draft|implement (default draft; reject for non-antigravity agents).
  - In draft mode: reject tier3-impl-* worktrees so draft and implement namespaces stay disjoint; preserve all existing Q186 behaviour.
  - In implement mode: require canonical ~/ai-workspace/worktrees/<repo>/tier3-impl-<name>, non-main/master branch (no detached HEAD), clean git status at --base-commit <40-hex>, --change-id, --run, --environment local, nonempty brief; verify tier3-readonly hook and pinned tier3-run-tests.py exist before and after launch; reserve the shared tier3-worker.json slot with mode="implement" and baseCommit (preventing concurrent draft + implement workers); prepend roles/tier-3-implementer.md with Dispatch metadata including the pinned test wrapper command; pin model gemini-pro-orchestrator-neon; bind dispatchId on ok receipt.
  - scripts/release-settled-workers.py: validate optional mode (draft|implement) and baseCommit in read_slot() so corrupt slots fail closed; keep confirmed-release slot clearing unchanged.
- **Acceptance checks (tests first, RED before fix):**
  - Existing draft, Codex, and OpenCode 2 dispatch tests pass unchanged (control); --tier3-mode rejected on codex/opencode2.
  - Valid tier3-impl-a launch on a feature branch reserves slot with mode="implement" and baseCommit, prepends roles/tier-3-implementer.md, and binds dispatchId (control); paired with refusals for main branch, detached HEAD, non-impl path, dirty worktree, missing tier3-run-tests.py, missing hook, and second launch while a draft or implement slot is held.
  - Settled implementer release clears the mode="implement" slot only after confirmed Orca resource release (control), paired with dry-run, failed release, and mismatched ID retaining the slot.

### Unit 4 (tracker, ~180 lines): Role contracts and Tier 2 procedure

- **Files:** roles/tier-3-implementer.md (new), roles/tier-2.md, roles/README.md, docs/TODO.md
- **Risk:** item 3 (operating contract for Tier 2 and Tier 3)
- **Changes:**
  - New roles/tier-3-implementer.md (version: 1): worktree-only edits, pinned tier3-run-tests.py test execution, no commit/push/deploy/restart/verify, no MCP/Engram, one worker_done report with summary, test results, and Risk line.
  - Update roles/tier-2.md (version 2 -> 3): add "Implementer selection (Q188)" calling route --task implement --json and falling through ranked; specify Antigravity implementer dispatch (--tier3-mode implement in tier3-impl-<name>), prompt handling ("Allow once" only for in-worktree edits/reads and tier3-run-tests.py; never "Always Allow"), and mandatory post-work gates (confirm git rev-parse HEAD == baseCommit, run Tier 2 host suite, run Tier 4 Codex diff review with D41 Threat model:, owner approves commit and merges, run release-settled-workers.py).
  - Update roles/README.md role table and docs/TODO.md Q188 entry.
- **Acceptance checks:**
  - python3 -m unittest tests/test_roles.py passes.
  - Traceability check confirms every threat-model gate (no worker commit, host suite, Codex diff review, owner commit/merge) and draft-mode invariance.
  - Owner live smoke probe (post-merge, matching Q186 S8): one disposable tier3-impl-q188-probe edits a test file, runs tier3-run-tests.py, observes denial on git commit and out-of-worktree write, verifies HEAD == baseCommit, and releases the slot.

## 2. Risks

1. **Permission-prompt friction on live agy** (docs/specs/q186-spec.md:169-175): hook allow does not suppress agy permission prompts. Multi-file edits and test runs may stall waiting for Tier 2 to click "Allow once" per call; never grant "Always Allow" for broad commands.
2. **Live agy tool-name drift** (scripts/antigravity-tier3-hook.py:24-34,264): READ_ARGS lacks read_file (denied live during this draft) and WRITE_TOOLS lacks edit_file. Live agy arg keys for edit_file/read_file must be confirmed in the smoke probe before relying on implementer mode.
3. **Two-branch deployment skew** (scripts/dispatch-worker.sh:44-45, docs/specs/q186-spec.md:144-150): Unit 1 lands on main while Units 2-4 land on the tracker branch. Deploying Unit 3 before Unit 2 merges to the tracker checkout breaks hook/wrapper checks; deploying Unit 4 before Unit 1 breaks route --task implement.
4. **Worktree .git pointer tamper** (scripts/antigravity-tier3-hook.py:93-100): resolve() checks only inside(real, sc.wt), which would permit editing wt/.git (pointing to the main repo gitdir) unless .git and .git/* are explicitly denied in implementer write checks.
5. **Hardcoded absolute paths in tests** (CLAUDE.md:30-33): throwaway HOME/XDG_*/TMPDIR protects compliant suites (unittest, bun test tests/routing-guard), but tests/use-grep-tool reads ~/.config/opencode/plugins (fails under throwaway HOME) and any test hardcoding /home/james bypasses HOME isolation without mount-namespace sandboxing.
6. **Reset timestamp edge cases** (scripts/usage_ledger.py:745, docs/briefs/q187-plan.md:27-32, docs/briefs/q120-u4b1-antigravity-quota.md:34): Claude +1h truncation pad can make hours_left > 168 right after reset (clamp hours_elapsed >= 0), and unused Antigravity buckets yield resets_at = None (must land in unknown, never crash).
7. **Terms scope and single-slot contention** (docs/brainstorms/provider-terms-review.md:107-115, scripts/release-settled-workers.py:26,77-83): extending Antigravity beyond read-only drafts widens the D42 owner terms exception; sharing one tier3-worker.json slot serialises plan drafts and implementations.

## 3. Open questions

1. **Implement pool membership:** Should route_tasks["implement"] include opencode (["opencode", "antigravity", "claude"]) or only direct implementers (["antigravity", "claude"]), and what tie-break order should apply?
2. **Test runner set and isolation depth:** Which runners beyond unittest, bun-test, and pytest should tier3-run-tests.py allow initially, and should it add optional bwrap read-only $HOME isolation or stop at throwaway HOME/XDG_*/TMPDIR?
3. **Implementer model and plan mode:** Keep gemini-pro-orchestrator-neon pinned as in draft mode, or select a different Antigravity model for implementation?
4. **Live prompt handling:** Given Q186 amendment 9, will Tier 2 answer "Allow once" per edit/test, or will the owner add a narrow settings.json allow entry for the pinned tier3-run-tests.py path?
5. **Owner terms sign-off and draft-mode read_file:** Does the owner extend the D42 Antigravity terms exception to single-slot implementation dispatches? Separately, should read_file also be backported to draft mode in a follow-up?
