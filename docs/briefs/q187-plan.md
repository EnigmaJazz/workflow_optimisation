# Q187 initial plan: use quota before it resets (repository questions and planning drafts)

Status: Tier 2 plan r3 (Codex round 1 `msg_4b23ef366526`, round 2 `msg_ba7d42c3905e`; r3 fixes by Tier 2, no third round, D43), 04/12/26. Owner decision 04/12/26: option B (repository questions and planning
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

## U1: `route --task question|plan` with use-before-reset ranking, Claude reset import (code)

1. **Tasks** (config `route_tasks`): `question` = [opencode, codex, claude] (Q183, unchanged default);
   `plan` = [antigravity, codex, claude]. `--task` defaults to `question`. Antigravity is allowed only in
   `plan`. A pool not listed for the task is not considered. The Q183 allowlist grows to the four pools.
2. **Long window** (config `long_window`, per subscription): `7d` or `month`, values above.
0. **Claude reset time (r2).** The Claude statusline line already carries the reset, for example
   `session 26%, resets in 1h 29m · week 10%, resets in 6d 13h`. The importer parses `resets in [Nd] [Nh]
   [Nm]` for each window and stores `resets_at` = file mtime + that duration + 1 m if minutes are shown, else 1 h (U1
   review r1: the renderer truncates, so the estimate must never be earlier than the real reset). A line
   without a reset still imports with `resets_at` null, as today.
3. **Expiring surplus** of a member, from its long window only (r2: the long window, not the tightest one):
   - `long_headroom` = `100 - used_pct` of the long window's newest fresh sample.
   - `hours_left` = `resets_at - now` from that sample. It must satisfy `0 < hours_left`; an elapsed or null
     reset, or a stale sample, gives unknown and no priority.
   - `burn` = percentage points per hour over the last 24 h: newest fresh sample minus the oldest sample in
     [now - 24 h, now] in the same cycle. r3: two samples are in the same cycle when their `resets_at`
     values differ by at most 2 h (the Claude countdown shows hours only and the file mtime varies;
     cycles of a 5 h, 7 d or month window are at least 5 h apart). Samples from another cycle are not used. Unknown with
     fewer than 2 samples or less than 2 h between them.
   - `surplus` = `long_headroom - burn * hours_left`, kept in [0, `long_headroom`] (U1 review r1: a falling
     use cannot add quota). With a known reset and unknown burn, `hours_left` is still reported. The short windows only decide
     eligibility (Q183 rules); they never reduce the surplus. Unknown when an input is unknown.
4. **Priority window** (config `use_before_reset_hours`): 48 for `7d`, 168 for `month`. A member is
   *expiring* when it is eligible (Q183 rules, short windows included), `0 < hours_left <= ` this value,
   and `surplus >= min_surplus` (config, 10 points).
5. **Pool (r2).** A pool is expiring only when every eligible member is expiring: the work may run on any
   eligible member (a retained master stays pinned to its backend), so priority must hold for each of them.
   Pool surplus is the smallest member surplus; pool `hours_left` is the largest member `hours_left`.
6. **Choice.** Expiring pools come first, ordered by smallest `hours_left`, then largest surplus. If no pool
   is expiring, the Q183 rule applies unchanged (largest headroom, ties opencode, codex, claude; for
   `plan` ties antigravity, codex, claude).
7. Output adds `expiring`, `surplus` and `hours_left` per pool (text and JSON), and `ranked`: the eligible
   pools in choice order (r3), so a caller can fall back without re-ranking. `choice` is `ranked[0]` or none.
   Exit codes unchanged.
8. Tests first: a pool 20 h before a weekly reset with 40% surplus wins over a pool with more headroom;
   the same pool with burn that uses the surplus before reset does not get priority; samples from before a
   reset are not used for burn; sparse samples give unknown burn and no priority; a pool outside 48 h gets
   no priority; an expiring pool with a short window at skip-tier3 gets no priority; 60% weekly left with
   8% 5 h left (eligible) and zero burn gives surplus 60; a fresh sample with an elapsed reset gives no
   priority; opencode with only cc expiring gets no priority; the Claude statusline line above stores both
   resets, and a line without a reset still imports; `--task plan` can choose
   antigravity and `--task question` never does; antigravity in `question` dies with exit 3; the default
   task is `question`, and with no expiring pool its `choice`, `eligible` and `headroom` values equal the
   Q183 values (r3: field values, not identical output); `ranked` lists only eligible pools in rank order
   (an ineligible codex row between antigravity and claude is skipped); two Claude samples whose resets
   differ by 9 min share a cycle and give a burn; the real config loads.

## U2: procedure (tracker docs, Tier 2 writes)

1. `roles/tier-2.md` "Repository questions (Q183)": the `route` command stays; text notes the new ranking.
2. `roles/tier-2.md` "Tier 3 draft (D42)": before a planning draft, run `route --task plan --json`. Take
   the pools in `ranked` order only (r3: never the `pools` rows, which include ineligible pools):
   - `antigravity`: use the Tier 3 draft procedure. Its checks stay: one Tier 3 worker at a time and the S8
     gate. If D42 refuses, take the next pool.
   - `codex`: a Codex worker writes the draft. If the Codex slot is in use, take the next pool.
   - `claude`: a Claude subagent writes the draft.
   If no pool can take the draft (none eligible, or all refused), no independent draft is written: Tier 2
   always writes its own plan (D42 step 2), so the draft is extra advice, not a required step.
   The D1 Codex plan review is unchanged: review is not a planning draft.

## Out of scope

Implementer and review seats (option C); changes to the proxy; automatic dispatch.

## Review

One Codex plan review and one delta recheck (D1, D43). No Opus review: medium size, no security guard,
permission or protected path.
