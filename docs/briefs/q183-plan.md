# Q183 initial plan: repository questions go to the master, routed by subscription headroom

Status: Tier 2 initial plan, 04/12/26. Owner: "Drive". Route: lean, D40 direct for U1, Tier 2 for U2.

Threat model (D41): in scope = a wrong route from stale, missing or malformed quota samples; a master claim
accepted without its evidence; a question sent to a master that is busy, paused (peak hours) or out of quota;
Go and Command Code treated as one OpenCode pool when a model is on Go only. Out of scope = hostile agents,
a compromised account, other local users.

## Facts this plan uses

- `scripts/usage_ledger.py check --config scripts/usage-ledger.thresholds.json` gives a state per
  (subscription, window): ok, downgrade-model, skip-tier3, unknown (main `9d90666`).
- The OpenCode Go proxy is in `live` mode. It sends a new session to Go or Command Code by headroom. A model
  marked Go only (`hy4-flash`) stays on Go; its fallback chain goes to `deepseek-v4.1-flash@worker`, which
  the proxy sends to Command Code first (deployed `83612cc`, 04/12/26).
- OpenCode masters run on Go and Command Code models. DeepSeek peak hours pause OpenCode work
  (01-04 and 06-10 UTC Mon-Fri).
- Masters cannot read the tracker repository and have no shell.

## U1: `usage_ledger.py route` (code, about 150 lines with tests)

A new read-only subcommand: `route --config <thresholds> [--now T] [--json]`.

1. Pools: `claude` = {claude}; `codex` = {openai}; `opencode` = {opencode-go, opencode-cc};
   `antigravity` = {antigravity}. Pools are config, key `route_pools` in `usage-ledger.thresholds.json`.
2. A subscription's state is its worst window state from the `check` logic (reuse; no second copy).
   Its headroom is `100 - max(used_pct)` over its windows with a recent sample.
3. A pool's state is the best state of its members (a pool is usable while one member is usable).
   Pool headroom is the largest member headroom. This is the Go plus Command Code rule.
4. A pool with all members unknown has state unknown and headroom null. Unknown never wins over a pool with
   data, but it is usable when no pool has data.
5. The `opencode` pool is unavailable in peak hours (a `peak_hours` config block, UTC hour ranges and
   weekdays; the same numbers as the owner rule).
6. Output: one line per pool, `pool state headroom reason`, then `choice <pool>`. The choice is the
   usable pool (state ok, else downgrade-model) with the largest headroom; ties go to `opencode`.
   `--json` gives the same data. Exit 0 when a choice exists, 2 when every pool is skip-tier3 or unavailable.
7. Tests first: pool combine (Go 97 and cc 54 gives opencode usable with headroom 46); every member
   skip-tier3 gives the pool skip-tier3; peak hours remove opencode; unknown handling; ties; exit codes;
   the real config loads.

## U2: Tier 2 and Tier 4 procedure (tracker docs, Tier 2 writes)

`roles/tier-2.md` new section "Repository questions (Q183)":

1. Tracker-repo questions and quick lookups (one known file, under about 5 reads) stay with a Claude
   subagent.
2. For other repository questions, run `route`. If the choice is `opencode` and the repository's retained
   master is idle, send the question to that master with `dispatch-worker.sh --terminal`.
3. The brief asks for claims, each with `file:line` evidence and the quoted line. The master answers from its
   context or through an OpenCode `explore` subagent. It changes no file.
4. Tier 2 re-reads only the quoted lines before relying on a claim. A claim without evidence, or whose quote
   does not match, is discarded.
5. If the choice is `claude` or `codex`, or the master is busy or paused, use a Claude subagent (Haiku
   explorer) or a Codex worker as today.
6. `roles/tier-4.md`: Codex may ask Tier 2 a repository question through its `ask` channel, with the same rule.

## Out of scope

Automatic routing inside the proxy or the fallback plugin; changing master seats; Tier 3 routing (Tier 3 has
its own quota check through `skip_tier3_at`).

## Review

One Codex plan review (D1, D43: at most a review and one delta recheck). No Opus review: the change is
medium size and touches no security guard, permission or protected path.
