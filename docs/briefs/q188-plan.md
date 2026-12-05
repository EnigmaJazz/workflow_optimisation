# Q188 plan r4: pace-aware routing and Antigravity as an implementer (05/12/26)

Owner 05/12/26: "We need to consider when it's reset and how long it is until the next reset before we
prioritise using different options. We should be able to use anti-gravity for application in equivalence
to the Claude application." Owner approved Q188 before Q182 U3.

Facts (07:13-07:44 UTC 05/12): Claude 7d 26% about 20 h after its reset (even pace about 12%), 5h 77%
(`downgrade-model`); Antigravity 7d 5.7%, about 142 h left; Codex 7d 61%; opencode-go month 98% (`skip-tier3`).
`usage_ledger.py route` (Q187) ranks only `plan` and `question`, by headroom and use-before-reset surplus
(`scripts/usage_ledger.py:1258-1340`); `antigravity` is allowed only for `plan` (`:1324-1326`). The Tier 3 hook
(`scripts/antigravity-tier3-hook.py`, tracker branch) allows reads, one draft write and Orca mail only.

**Threat model (D41).** In scope:
1. An implementer change lands without the checks that stay: Tier 2 host suite, Codex diff review, owner-approved commit and merge.
2. An Antigravity implementer writes outside its feature worktree (symlink, `..`, `.git/`, `~/.config`, live V2 root, other worktrees), commits, pushes, or runs derive, restart or a live verifier.
3. A model error in a test command (for example a wrong path in a test) that damages files outside the worktree.
4. The router sends work to a pool that will run out before its reset, or idles a pool with spare quota that expires.
Out of scope: a hostile same-user process; a deliberately malicious model; prompt injection beyond the hook boundary; enterprise adversaries. Findings outside this go under OUT_OF_SCOPE and do not block.

**Risk:** high (Tier 3 hook is a permission guard; routing changes which agent writes code).

## Owner decision O1 (05/12/26)

Owner approved Antigravity as an implementer: Tier 2 answers "Allow once" only for file edits inside its
`tier3-impl-*` worktree and the pinned test wrapper; never "Always Allow"; Antigravity does not commit or push;
no production implement dispatch until the U4 hook check passes and the owner confirms.

## r4 changes (Codex plan review r2, msg_b39745ca00a1, `docs/briefs/q188-plan-codex-r2.txt`; final, D43)

Round 2 was the last Codex round (D43). Tier 2 accepts both blockers and closes them here, without a third round.
The "r4 changes" section wins over "r3 changes".

- **B3 (U3, host suite containment).** A throwaway `HOME` does not protect absolute paths. Tier 2 runs the host
  suite for a `tier3-impl` diff inside the same pinned bwrap wrapper: root read-only, rw binds only for the
  worktree, a throwaway `HOME` and a throwaway `TMPDIR`. The wrapper fails closed on a scan error, a missing mount
  or a failed namespace check. Test: a planted test that writes an absolute path under the real HOME fails, and
  the host file stays unchanged (positive control: the same write to the scratch HOME succeeds).
- **New (U2b/U3, git status writes).** In implement mode only, the required status command is
  `git --no-optional-locks --no-pager status --short`; the hook allows that exact form and denies plain
  `git status` there. Draft mode is unchanged. Test: after a touch of a tracked file, the index mtime in the
  linked gitdir does not change.
- **Non-blocking, adopted.** B1: `expiring` needs `not over_pace` too (a weekly projection of 95 above
  `skip_tier3_at=90` is not expiring). B2: fail closed on scan errors, missing mounts and failed namespace checks.
  U2a/U4: check every live write target, nested edit arguments included; check each component of a new-file path
  for symlinks and agent config even when the final file does not exist; keep draft names and reasons. Land U1
  before Tier 2 routing goes live; production dispatch stays off until the tracker changes, U4 and O1 are complete.
- **B4.** No repeat finding. Checkpoints on the feature branch only; protected-path commits and the final merge
  stay with the owner, after Codex review and the host suite.

## r3 changes (Codex plan review r1, msg_596da6cdb9e4, `docs/briefs/q188-plan-codex-r1.txt`)

- **B1 (U1, expiry vs pace).** A pool that is over pace is never `expiring`. Rule: `expiring` needs the Q187 tests
  and `projected <= 100` (no projected deficit); among expiring pools the Q187 order holds. When the two signals
  disagree, the projected deficit wins. Test: 80 % at 130 h, 38 h left, flat recent burn → not expiring, `rest`.
- **B2 (U2b, hard links).** Instead of a copy: dispatch refuses a `tier3-impl-*` worktree that holds any file with
  `st_nlink > 1`, ignored files included (`find <wt> -xdev -type f -links +1`, `.git` excluded); the wrapper repeats
  the check before each run and fails closed. The hook already denies a write to a multiply linked file, and agy has
  no `ln`. Test: a planted hard-linked ignored fixture blocks launch and the wrapper (positive control: a clean tree runs).
- **B3 (U3, host suite).** For a `tier3-impl` diff, Tier 2 reads the full test diff first, then runs the host suite
  with a throwaway `HOME` (`HOME="$(mktemp -d)"`, as the bun guard suite already does) and disposable `TMPDIR`;
  tests that need the live HOME skip. Tier 2 runs a live-HOME test only after it reads that test.
- **B4 (U3, commit gate).** Partly accepted. Checkpoint commits go only on the Q188-created feature branch, never on
  `main` or the tracker branch, under the direct-route rule (tier-2.md:148, rule 9: Tier 2 branch commit with trailer,
  owner commits protected paths). The owner approval gate is the merge, as in Q182 now. tier-2.md:27 and rule 9
  disagree today; U3 rewrites :27 to name "merges to `main` or the tracker branch" as the owner step. No per-checkpoint owner approval (it would block every fix cycle).
- **NB adopted.** Expired sample or missing `resets_at` on any eligible member → pool pace unknown (`rest`); mixed
  members take the worst member. `edit_file` and every path key confirmed in U4 before production; implement dispatch
  stays off until U4 passes and the owner decides O1. bwrap smoke must show `--unshare-all` really unshares (user and
  net namespaces checked inside), else fail closed. No edit or test prompt is answered until the post-launch hook check passes.

## r2 changes (05/12/26)

Inputs: Opus check `docs/briefs/q188-opus-check.md` (LOCK WITH AMENDMENTS A1-A13) and the Tier 3 draft
`docs/briefs/q188-tier3-draft.md` (Antigravity, independent; the drafter was told not to read `docs/briefs/q188-*`,
and its command log shows no such read). r2 adopts A1-A13. The sections below "Design" are r1 text; where they
differ, this section wins.

Routing (U1):
- Three classes (A1): `expiring` (Q187, unchanged); `steady` = pace known and not over pace and every window at
  state 0; `rest` = over pace, pace unknown, or state 1 on any window. Headroom orders each class. Over pace means
  `used * window_hours / max(elapsed, min_elapsed_hours) > skip_tier3_at` of that window.
- Pace and measured burn stay separate terms (A2); pace comes from the newest long-window sample; no `resets_at`
  means pace unknown (row says so, `rest` class). Fixed window hours `{"5h":5,"7d":168,"month":720}` (A3).
- `implement` tie order: `antigravity`, `claude`, `opencode`. `antigravity` legal for `plan` and `implement`;
  `codex` not legal for `implement` (Tier 3 draft). JSON adds `projected`, `over_pace`, `pace_class`; text adds one `pace` column.
- Tests first with fixed clocks: the 05/12 facts give `implement` → antigravity; a fresh reset is not over pace;
  a quiet night does not hide an over-pace pool; missing `resets_at` is `rest`, never a crash; Claude +1 h pad
  (hours_left > window) clamps elapsed at 0; route text-output tests (`tests/test_usage_ledger.py:1897+`) updated.

Implementer mode (U2a, U2b, U3, U4), tracker branch, built in a separate feature worktree (A12: the tracker
checkout file is the live hook):
- Slot key `tier3Mode` (`draft` default, `implement`); invalid denies; `implement` iff worktree `tier3-impl-*`;
  draft mode refuses `tier3-impl-*` (A9). `release-settled-workers.py` validates the key (Tier 3 draft).
- U2a hook writes (A6): live agy names `write_file`, `edit_file` (keys to confirm in U4) and the legacy names;
  reads add `read_file` (denied live during the Tier 3 draft, so drift is real). Target real path, or the nearest
  existing ancestor for a new file, inside the worktree; deny any `.git` or `.codegraph` component, agent-config
  paths (`.gemini/ .agent/ .agents/ .claude/ .codex/ .opencode/ .vscode/ .envrc`), symlinks, `st_nlink > 1`,
  non-regular files, the draft path. Draft-mode rules and reasons unchanged; existing draft tests unedited.
  Implement-mode reason prefix `tier3-impl:`. Tests: each denial with a positive control; unknown write-like tool and `mcp_*` denied.
- U2b wrapper `scripts/tier3-run-tests.sh` (A4, A5, P1): the hook allows one exact absolute path in the tracker
  checkout; suite regex `^py(:[A-Za-z_][A-Za-z0-9_.]*)?$`; worktree from the slot. Runs `python3 -m unittest`
  under `timeout` and `bwrap --unshare-all --die-with-parent --new-session --cap-drop ALL --clearenv` with
  `--ro-bind / / --tmpfs /run --tmpfs /tmp --tmpfs $HOME --dev /dev --proc /proc`, git common dir read-only,
  `--bind <wt> <wt>`, `<wt>/.git` read-only, `--chdir <wt>`; env PATH, HOME=/tmp/home, LANG,
  PYTHONDONTWRITEBYTECODE=1. Fails closed if bwrap fails (`apparmor_restrict_unprivileged_userns=1`): a real bwrap
  smoke test, not a mock. Containment tests: a test that writes `$HOME/probe`, connects to an Orca socket, or
  reaches the network fails inside and leaves the host untouched (with a positive control inside the worktree).
- U3 dispatch: `--tier3-mode implement`, branch required (`git symbolic-ref HEAD`), not `main`/`master`, clean,
  HEAD = `--base-commit`; wrapper and hook present before and after launch; new `roles/tier-3-implementer.md`
  prepended (Tier 3 draft) so `roles/tier-3.md` stays the draft contract; pinned `MODEL` (P3).
- Report: `git status --short` and the wrapper result in `worker_done` (A11). Commits: Tier 2 checkpoint-commits
  right after `worker_done` (A8), reads the diff and runs the wrapper `py` suite before the host suite (A7), trailer
  `ROUTED: <class>@tier3-impl`, protected paths owner-only (A10). Fix cycles re-dispatch on the new base.
- `roles/tier-2.md`: route `--task implement` first; never route the hook, wrapper, `dispatch-worker.sh`, roles or
  protected paths to Antigravity (A13); draft-only scope for tier-2.md:196 (A10).
- Threat model adds: the D42 Antigravity terms item (tier-2.md:79, section 6 (a)-(c)); extending Antigravity from
  read-only drafts to implementation needs the owner's terms decision.
- Prompt friction (Tier 3 draft risk 1): the hook allow does not stop agy prompts. Every edit and test run prompts.
  Owner decision O1: delegate "Allow once" to Tier 2 for in-worktree edits and the pinned wrapper in implement mode.
- U4 live probe: one disposable `tier3-impl-q188-probe`; confirm live tool names and keys; edit, wrapper run,
  denial of `git commit` and of an outside write; HEAD = base; slot released.

Units r2: U1 (workflow `main` branch), U2a, U2b, U3, U4 (tracker feature worktree, then owner merges to the tracker
branch). Each at most about 400 lines. Every unit: tests first, full `unittest`, Codex diff review (D43).

## Design

### A. Pace-aware routing (workflow repo, `main`)

1. New route task `implement`: pools `antigravity`, `claude`, `opencode` (tie order). `antigravity` becomes legal
   for `plan` and `implement` only (`:1324-1326`).
2. Pace term for every task. For each member's long window: `elapsed = window_hours - hours_left`,
   `projected = used_pct * window_hours / max(elapsed, min_elapsed_hours)`. If `projected` exceeds the
   window's `downgrade` ceiling, the pool is `over_pace`: still eligible, ranked after every pool that is not
   over pace. The existing measured-burn surplus (`long_window_surplus`) stays and wins when known (gap >= 2 h);
   the pace term is the fallback and the tie-break. `min_elapsed_hours` (config, default 12) stops a fresh
   reset from looking over pace.
3. Short window: a member at `downgrade-model` (state 1) or worse on any window ranks after pools that are `ok`
   on every window. Today `ok = state < 2`, so a 77 % Claude 5h still ranks by headroom only.
4. JSON output adds `projected`, `over_pace` per pool. Text output adds two columns.
5. Thresholds file: `route_tasks.implement`, `window_hours` per long window (claude/openai/antigravity 168,
   opencode-go/cc month: from `resets_at` minus the previous cycle, else 720), `min_elapsed_hours`.

### B. Antigravity implementer mode (tracker branch: hook, dispatch, role)

1. Slot gains `mode`: `draft` (today) or `implement`. Default `draft`; a missing `mode` is `draft`.
2. `dispatch-worker.sh --agent antigravity --tier3-mode implement`: the worktree is
   `~/ai-workspace/worktrees/<repo>/tier3-impl-<change>`, on a branch that Tier 2 created, never detached.
   Tier 2 creates the worktree and the branch; dispatch refuses a missing branch or a dirty tree.
3. Hook in `implement` mode, in addition to the draft-mode reads:
   - Write tools: target real path inside the slot worktree; never under `<wt>/.git` or a `.git` file; not a
     symlink, not multiply linked; parent directory real and inside the worktree. No draft-path write.
   - Commands: the draft read list, plus exact test forms run through a wrapper
     `scripts/tier3-run-tests.sh <suite>`. Suites are fixed names (`py`, `py:<module>`, `bun-guard`,
     `manifest-check`). The wrapper runs the suite under `bwrap`: root read-only, the worktree read-write,
     a fresh tmp `HOME`, no network, `--die-with-parent`, a time limit. No other command executes repo code.
   - Denied: every `git` verb that changes state, `orca` verbs other than `ask` and `worker_done`,
     `derive-v2-config.py`, `verify-workflow.sh`, `systemctl`, `scripts/verifier_manifest.py update` outside
     the wrapper (the wrapper offers `manifest-update` as a suite, writing inside the worktree only).
4. `roles/tier-3.md` gains an "Implementer mode" section: one unit per dispatch, the brief carries the spec
   inline, commit nothing, report `git diff --stat` and the wrapper results in `worker_done`.
5. Tier 2 flow: route `--task implement` → if `antigravity`, create branch and `tier3-impl-*` worktree, dispatch;
   on `worker_done`, Tier 2 runs the host suite on the uncommitted diff, commits it (Conventional Commits,
   `@tier3-impl` checkpoint), then Codex reviews. Fix cycles: re-dispatch the same mode on the same worktree.
6. `roles/tier-2.md`: implementation routing rule (route first; Claude implementer when the router chooses
   `claude`; OpenCode master when it chooses `opencode`).

## Units (each one commit, about 400 changed lines at most)

| Unit | Repo / branch | Content |
|---|---|---|
| U1 | workflow `main` (feature branch) | Pace term, `implement` task, short-window ordering, config, tests first (fixed-clock fixtures: fresh reset not over pace; Claude 26 % at 20 h over pace; measured burn overrides pace). |
| U2 | tracker branch | Hook `implement` mode + `scripts/tier3-run-tests.sh` + tests (`tests/test_q186_tier3.py` grows): each denial has a positive control; draft mode byte-for-byte unchanged in behaviour. |
| U3 | tracker branch | `dispatch-worker.sh --tier3-mode implement`, slot `mode`, `roles/tier-3.md`, `roles/tier-2.md` rule; tests. |
| U4 | live probe | Owner installs nothing new (hook file path stays). One real Antigravity implement dispatch on a small queue item; Tier 2 checks the hook log for denials and the diff. |

Every unit: full `unittest` in its repo, the hook tests, Codex diff review (D43, two rounds).

## Open points

- P1: should the agy implementer run tests at all (wrapper + `bwrap`), or should Tier 2 run every test? r1 says wrapper, for equivalence with the Claude implementer.
- P2: `opencode` in `implement` while opencode-go is at 98 % month: the existing `skip-tier3` state already makes it ineligible.
- P3: model for the agy implementer: the default `agy` agent (same as the drafter), or a pinned one.
