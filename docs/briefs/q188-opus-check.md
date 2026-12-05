# Q188 plan r1 Opus check (05/12/26): LOCK WITH AMENDMENTS

Arithmetic (ledger 07:54 UTC): Claude 7d 26 % at 19 h → projected 230 (over pace); Antigravity 5.67 % at
25.4 h → 37.5; opencode-cc month 54.5 % → about 125 (over); Codex 7d 61 % → about 232 (over).
`implement` today ranks antigravity, opencode, claude.

- A1 Over-pace ceiling = `skip_tier3_at` (not `downgrade`), so `expiring` and `over_pace` cannot both hold with
  `min_surplus` 10 (usage_ledger.py:1305). Three classes: `expiring` (as :1333); not over pace and all windows
  state 0; the rest (over pace, or state 1 on any window). Headroom inside each class.
- A2 Measured burn does not override pace (24 h trailing rate, :1273-1284). Two separate terms. Pace from the
  newest long-window sample itself (route_pool returns early at :1298-1299). No `resets_at` → pace unknown, no penalty, row says so.
- A3 Fixed window hours `{"5h":5,"7d":168,"month":720}`; no previous-cycle length.
- A4 Hook matches one absolute wrapper path in the tracker checkout (like `TRACKER_HOOK`, dispatch-worker.sh:44-45);
  suite regex `^py(:[A-Za-z_][A-Za-z0-9_.]*)?$`; worktree from the slot, not argv.
- A5 bwrap: `--unshare-all --die-with-parent --new-session --cap-drop ALL --clearenv` (set PATH, HOME=/tmp/home,
  LANG, PYTHONDONTWRITEBYTECODE=1) `--ro-bind / / --tmpfs /run --tmpfs /tmp --tmpfs $HOME --dev /dev --proc /proc
  --ro-bind <git-common-dir> --bind <wt> <wt> --ro-bind <wt>/.git --chdir <wt>`, under `timeout`. Sockets
  (`~/.config/orca/o-*.sock`, `/run/user/1000/bus`, ssh agent) must be hidden. Live-HOME tests skip/fail inside;
  host suite stays the gate. `apparmor_restrict_unprivileged_userns=1`: U2 needs a real bwrap smoke; wrapper fails closed.
- A6 Writes: nearest existing ancestor real path inside the worktree; deny any `.git` component; deny agent-config
  paths `.gemini/ .agent/ .agents/ .claude/ .codex/ .opencode/ .vscode/ .envrc`; keep `st_nlink`; tests for an
  unknown write-like tool and an `mcp_*` tool in implement mode.
- A7 Threat 3: before the host suite on a `tier3-impl` diff, Tier 2 reads the diff and runs the wrapper `py` suite.
- A8 Fix cycles: Tier 2 checkpoint-commits right after `worker_done`, then runs suites; next base is that commit (dispatch needs clean tree, HEAD = base, :124-129).
- A9 Slot key `tier3Mode` (hook `MODE` exists at :19, :155); invalid value denies; implement ⇔ `tier3-impl-` worktree;
  dispatch checks `git symbolic-ref HEAD`; `SLOT_KEYS` unchanged (release-settled-workers.py:26, :99).
- A10 Roles: draft-only scope for tier-3.md "Edit, create or delete" and "See or ask for the Tier 2 plan", tier-2.md:196;
  tier-2.md:27 commit rule → `tier3-impl` follows the direct-route commit rule (tier-2.md:148), protected paths owner-only;
  add the D42 Antigravity terms section 6 (a)-(c) item (tier-2.md:79) to the threat model.
- A11 Report with `git status --short` (no `git diff --stat` form in the hook, :193-195; untracked files).
- A12 `TRACKER_HOOK` is the live working file: no Tier 3 dispatch while U2 is in progress.
- A13 Never route hook, wrapper, dispatch-worker.sh, roles or protected-path changes to the Antigravity implementer.

Who commits: Tier 2 (a worktree commit writes into the main `.git`, runs git hooks unsandboxed, skips trailer rules).
Units: U1, U2a (hook writes), U2b (wrapper), U3, U4. U1 updates route text-output tests (tests/test_usage_ledger.py:1897+).
Draft-mode tests stay unedited. One slot: drafter and implementer are mutually exclusive.
P1 wrapper with `py` and `py:<module>` only. P2 plan fact wrong: opencode stays eligible through opencode-cc
(:1293); third class under A1. P3 keep the pinned `MODEL` (dispatch-worker.sh:43).
YAGNI cuts: bun-guard/manifest suites, previous-cycle month, burn-overrides-pace, code deny list (tests only), one `pace` column.
