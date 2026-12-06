# Q189 plan r2: use the Antigravity Claude quota (Tier 2, 06/12/26)

## Owner decision (06/12/26, verbatim)

"1 as long as we keep use of gemini models for independent plan where appropriate"

Option 1 was: Antigravity Opus does advisor-ladder step 1; Antigravity Sonnet writes D42 plan drafts;
fall back when the bucket is empty; the ledger reads the bucket.

## Facts (checked 06/12/26)

- `agy usage`: bucket "Claude and GPT models" 100 % weekly and 100 % five-hour (never used). Gemini weekly 85 %.
- `agy models` in that bucket: `claude-opus-5-5-{low,medium,high}`, `claude-sonnet-5-5-{low,medium,high}`. No GPT model.
- `usage_ledger.py` already samples the bucket as subscription `antigravity-3p` (`AGY_SUBSCRIPTIONS`, `3p-` prefix)
  and `usage-ledger.thresholds.json` has `antigravity-3p` thresholds. No route pool names it.
- `scripts/dispatch-worker.sh` (tracker) pins Tier 3 to `MODEL = "gemini-pro-orchestrator-neon"` and refuses
  any other `--model`. Modes: `draft`, `implement`.
- `scripts/antigravity-tier3-hook.py` accepts slot modes `draft` and `implement`; the draft write target is
  `~/orca/plan-drafts/<repo>/<cid>.md`. `tier3_explorer` keeps `Model: inherit` (its agent file sets Hydrogen).

## Revision 2 (06/12/26): Tier 3 Gemini draft folded in

Draft: `~/orca/plan-drafts/workflow_optimisation/q189-agy-claude.md` (ctx_1383d0b2d806, Gemini 4 Neon). Taken:
- **A1 Unused-bucket ranking.** Checked live: `antigravity-3p` has headroom 100, state 0, pace `None`, so `pace_class` is
  `rest` and an eligible `claude` (steady) ranks first. U1 treats a bucket with no reset sample (1970 marker) and
  `used_pct == 0` as `steady` with projected 0, so the unused bucket ranks first.
- **A2 Separate advice directory** `~/orca/advice/<repo>/<cid>.md`, so an advice file can never satisfy `--plan-draft`.
- **A3 Worktree prefix** `tier3-advice-<name>`; `draft` refuses it; `advice` refuses any other prefix.
- **A4 Defense in depth.** `dispatch-worker.sh` writes `model` into the slot; the hook checks it against the mode allowlist.
- **A5** `advice` allows `read_file` and denies repo writes, `plan-drafts/` writes, the test wrapper, `invoke_subagent`, `mcp_*`.
- **A6** `antigravity-3p` thresholds: `skip_tier3_at` 85 (small bucket reserve).
Not taken: Antigravity Claude in `implement` (the owner chose option 1, not option 2; a small weekly bucket can run out
mid-unit). Kept from r1 against the draft: Sonnet as the `plan` pool after Gemini and Codex, in place of the
Claude Code subagent drafter, which is the same model family; Gemini and Codex stay first.

## Design

Gemini stays the first choice for the D42 independent draft, because Tier 2 is Claude and the draft must
come from a different model family. Antigravity Sonnet only replaces the Claude-subagent drafter, which
is the last pool today. Antigravity Opus replaces the Claude Code Opus subagent at advisor-ladder step 1,
which needs no family independence.

Route order after the change:

| Task | Order |
|---|---|
| `plan` | `antigravity` (Gemini), `codex`, `antigravity-claude` (Sonnet), `claude` |
| `advise` (new) | `antigravity-claude` (Opus), `claude` |
| `implement`, `question` | unchanged |

## Units

**U1, workflow repo (`usage_ledger.py`, thresholds; about 40 lines plus tests).**
1. Add pool `antigravity-claude` to `ROUTE_POOLS`; config pool `{"members": ["antigravity-3p"]}`.
2. Add task `advise` to `ROUTE_TASKS` with order `("antigravity-claude", "claude")`.
3. Allow `antigravity-claude` only in `plan` and `advise` (same rule shape as `ANTIGRAVITY_TASKS`).
4. Config `route_tasks.plan` becomes `antigravity, codex, antigravity-claude, claude`; `long_window` gets `antigravity-3p: 7d`.
5. Tests: an empty bucket makes the pool ineligible; a 1970 reset sample counts as unused; plan keeps Gemini first
   when both are eligible; `advise` refuses `antigravity` (Gemini) and `codex`.

**U2, tracker (`dispatch-worker.sh`, hook, roles; about 80 lines plus tests).**
1. `prepare`: model allowlist per mode. `draft`: `gemini-pro-orchestrator-neon` (default) or
   `claude-sonnet-5-5-high`. `advise` (new mode): `claude-opus-5-5-high` only (default). `implement`: Gemini only.
2. `advise` takes the same guards and worktree rule as `draft` (`tier3-<name>`, clean, at base commit), the role
   file `roles/tier-3-advise.md` (new), and the write target `~/orca/plan-drafts/<repo>/<cid>.advice.md`.
   The slot records `tier3Mode: "advise"`.
3. Hook: accept slot mode `advise` with the draft rules and the `.advice.md` target. Unknown modes stay denied.
4. D42 gate: `advise` is not an implementation dispatch; it needs no `--plan-draft`.
5. `roles/tier-2.md`: D42 step 0 names the `antigravity-claude` pool (Sonnet) and says Gemini stays first;
   a new "Advice on Antigravity" short section for ladder step 1 (`route --task advise`).
6. `~/.claude/rules/advisor.md` ladder step 1: route `advise` first; Claude Code Opus subagent when the pool is
   ineligible. This file is outside git; the owner confirms the edit.
7. Tests: model refusal per mode; `advise` slot and target; hook denies a write outside `.advice.md` in advise mode.

## Threat model (D41)

In scope: a Tier 3 worker that writes outside its registered target; a model outside the allowlist;
Antigravity Claude used where the owner wants an independent Gemini plan; quota exhaustion mid-task.
Out of scope: hostile actors, a compromised account, multi-user use. Antigravity terms section 6 (a)-(c)
stay as in D42 (one bounded task per dispatch, no loops or pools).

## Risk

Medium. U2 touches a guard (`dispatch-worker.sh`, the Tier 3 hook): Codex review with a SECURITY section,
two rounds maximum (D43). U1 is routing config: Codex review together with U2.
