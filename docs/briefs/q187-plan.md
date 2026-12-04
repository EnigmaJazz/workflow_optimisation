# Q187 initial plan: use quota before it resets (repository questions and planning drafts)

Status: Tier 2 initial plan, 04/12/26. Owner decision 04/12/26: option B (repository questions and planning
drafts; not implementer or review seats). Builds on Q183 (`usage_ledger.py route`, main `c64bf2c`).
Route: D40 direct for U1 (Claude implementer), Tier 2 for U2.

Threat model (D41): in scope = a wrong route from stale, missing or sparse quota samples; a wrong burn rate
across a reset; a pool given priority that cannot take the work (paused, short window exhausted);
Antigravity work outside the Tier 3 terms (D42 registered-draft rule). Out of scope = hostile agents,
a compromised account, other local users.

## Facts

- The ledger syncs every 10 minutes (`usage-ledger-sync.timer`); since 04/12 20:15 it records Antigravity
  (`antigravity` 5h and 7d, Gemini group).
- Long windows: claude 7d, openai 7d, antigravity 7d, opencode-go month, opencode-cc month.
- The OpenCode proxy already spends Go and Command Code before their monthly reset ("spend before reset",
  last 7 days before reset). `route` only has to rank the `opencode` pool correctly against the others.

## U1: `route --task question|plan` with use-before-reset ranking (code)

1. **Tasks** (config `route_tasks`): `question` = [opencode, codex, claude] (Q183, unchanged default);
   `plan` = [antigravity, codex, claude]. `--task` defaults to `question`. Antigravity is allowed only in
   `plan`. A pool not listed for the task is not considered. The Q183 allowlist grows to the four pools.
2. **Long window** (config `long_window`, per subscription): `7d` or `month`, values above.
3. **Expiring surplus** of a member, from its long window only:
   - `hours_left` = `resets_at - now` from the newest fresh sample. Unknown if `resets_at` is null or the
     sample is stale (the Q183 rule).
   - `burn` = percentage points per hour over the last 24 h: newest fresh sample minus the oldest sample in
     [now - 24 h, now] with the same `resets_at`. Samples from before a reset are not used. Unknown with
     fewer than 2 samples or less than 2 h between them.
   - `surplus` = `headroom - burn * hours_left` (headroom as Q183), floored at 0. Unknown when an input is unknown.
4. **Priority window** (config `use_before_reset_hours`): 48 for `7d`, 168 for `month`. A member is
   *expiring* when it is eligible (Q183 rules, short windows included), `hours_left` is within this value,
   and `surplus >= min_surplus` (config, 10 points).
5. **Pool.** A pool is expiring when it is eligible and at least one eligible member is expiring. Its
   surplus is the largest expiring member surplus (for `opencode` the proxy itself sends new sessions to
   the expiring backend). Its `hours_left` is that member's.
6. **Choice.** Expiring pools come first, ordered by smallest `hours_left`, then largest surplus. If no pool
   is expiring, the Q183 rule applies unchanged (largest headroom, ties opencode, codex, claude; for
   `plan` ties antigravity, codex, claude).
7. Output adds `expiring`, `surplus` and `hours_left` per pool (text and JSON). Exit codes unchanged.
8. Tests first: a pool 20 h before a weekly reset with 40% surplus wins over a pool with more headroom;
   the same pool with burn that uses the surplus before reset does not get priority; samples from before a
   reset are not used for burn; sparse samples give unknown burn and no priority; a pool outside 48 h gets
   no priority; an expiring pool with a short window at skip-tier3 gets no priority; `--task plan` can choose
   antigravity and `--task question` never does; antigravity in `question` dies with exit 3; the default
   task is `question` and its output for the Q183 cases is unchanged; the real config loads.

## U2: procedure (tracker docs, Tier 2 writes)

1. `roles/tier-2.md` "Repository questions (Q183)": the `route` command stays; text notes the new ranking.
2. `roles/tier-2.md` "Tier 3 draft (D42)": before a planning draft, run `route --task plan`. If the choice
   is `antigravity`, use the Tier 3 draft procedure. If it is `codex` or `claude`, Tier 2 writes the draft
   with that tool (a Codex worker or a Claude subagent). The D1 Codex plan review is unchanged: review is
   not a planning draft.

## Out of scope

Implementer and review seats (option C); changes to the proxy; automatic dispatch.

## Review

One Codex plan review and one delta recheck (D1, D43). No Opus review: medium size, no security guard,
permission or protected path.
