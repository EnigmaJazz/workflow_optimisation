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

## U1: `usage_ledger.py route` (code, about 180 lines with tests)

Revision r3 (Codex round 1 `msg_504acd7358c1`, round 2 `msg_4ddd493c049c`; r3 fixes by Tier 2, no third round, D43). A new read-only subcommand:
`route --config <thresholds> [--now T] [--json]`.

1. **Pools map to one route each** (config key `route_pools`, in `usage-ledger.thresholds.json`):
   - `opencode` = the subscriptions that serve the retained master's model. The config states the model and
     its members: today `deepseek-v4.1-flash` (gentle-orchestrator and `explore` on V2), served by
     {opencode-go, opencode-cc} (proxy registry: `cc-first`). A Go-only model such as `hy4-flash` would list
     {opencode-go} only. Route: the repository's retained master.
   - `codex` = {openai}. Route: a Run-bound Codex worker.
   - `claude` = {claude}. Route: a Claude Haiku subagent.
   - Antigravity is not a pool: Tier 3 is not used for repository questions.
   A test checks that the configured `opencode` model and members match the live V2 agent model and the proxy
   registry backends for that model (read-only, skipped with a reason when the files are absent).
2. **Window state at reset.** For each configured window take the newest sample with `ts <= now` (as `check`).
   If the sample is older than `max_age_hours`, the window is unknown, whatever its `resets_at` says (r3: a
   week-old 5 h sample proves nothing about the current window). Else, if its `resets_at` is not null and
   `resets_at <= now`, the window has reset since a fresh sample: used 0, state ok. Else use `used_pct`.
3. **Subscription.** A subscription is known only when every configured window is known. Its headroom is
   `100 - max(used_pct)` over its windows; its state is the worst window state. One missing window makes the
   whole subscription unknown (a fresh 5 h reading does not prove weekly headroom).
4. **Pool.** Eligible members are known and not skip-tier3. Pool headroom is the smallest eligible member
   headroom (r3: the proxy keeps a session pinned to its backend, so the question may run on either member;
   rank the worst case, not the best). A pool with no eligible member is not eligible. The `opencode` pool is not eligible in peak hours
   (`peak_hours` config: UTC hour ranges and weekdays, the owner rule's numbers).
5. **Choice.** Among eligible pools, the largest headroom wins. Ties go to `opencode`, then `codex`. State is
   not a rank key: downgrade-model is eligible.
6. **No eligible pool.** If every pool is unknown or not eligible, print `choice none` and exit 2. Tier 2 then
   answers from its own reads with no subagent, or holds the question and tells the owner.
7. Output: one line per pool, `pool eligible headroom reason`, then `choice <pool|none>`. `--json` gives the
   same data. Exit 0 when a choice exists.
8. Tests first: Go 97 and cc 54 with the master model on both gives opencode eligible with headroom 46 (cc only; Go is skip-tier3); the
   same samples with a Go-only member list give opencode not eligible; Go 60 and cc 79 used gives opencode
   headroom 21, so codex at 71 used (29) wins (retained-pin case); a sample older than `max_age_hours` with a
   past `resets_at` is unknown; a sample past `resets_at` counts as 0;
   a missing weekly window makes the subscription unknown; 79% opencode against 71% codex picks codex;
   peak hours remove opencode; ties; `choice none` with exit 2; the real config loads and passes the
   live-match test.

## U2: Tier 2 and Tier 4 procedure (tracker docs, Tier 2 writes)

`roles/tier-2.md` new section "Repository questions (Q183)":

1. Tracker-repo questions and quick lookups (one known file, under about 5 reads) stay with Tier 2's own reads.
2. For other repository questions, run `route`. Use the route of the chosen pool. If that route cannot take the
   question now (the master is busy, the Codex slot is in use), use the next eligible pool in `route` order.
   Never use a pool that `route` marks not eligible.
3. The master brief asks for claims. Each claim gives `file:line`, the quoted lines, and the code path it
   applies to. The master answers from its context or through an OpenCode `explore` subagent. It changes no file.
4. Tier 2 re-reads the quoted lines and their enclosing function, and confirms the claim holds on the code path
   in question. A test file or fixture is evidence for the test only, not for production behaviour. A claim
   without evidence, with a quote that does not match, or on a different code path, is discarded.
5. `roles/tier-4.md`: Codex may ask Tier 2 a repository question through its `ask` channel, with the same rule.

## Out of scope

Automatic routing inside the proxy or the fallback plugin; changing master seats; Tier 3 routing (Tier 3 has
its own quota check through `skip_tier3_at`).

## Review

One Codex plan review (D1, D43: at most a review and one delta recheck). No Opus review: the change is
medium size and touches no security guard, permission or protected path.
