# Q188 plan r1: pace-aware routing and Antigravity as an implementer (05/12/26)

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
