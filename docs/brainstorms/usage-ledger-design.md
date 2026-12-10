# Usage ledger design and baseline

Status: **Ledger built (commit `4f1b338`); baseline and threshold calibration pending.**

This is a description and operating procedure for the existing implementation, not a proposal to rebuild it.

## 1. Feasibility first: what cannot be measured

A local usage ledger is not a provider quota meter. Feasibility is therefore a measured-use estimate against known limits where available, and explicitly low-confidence or unknown-ceiling elsewhere.

| Measurement gap | Why it matters | Feasibility consequence |
|---|---|---|
| Exact provider quota state and reset boundaries are not locally readable: Claude 5-hour/weekly windows, ChatGPT/Codex plan, and Antigravity. | Quota percentages are sampled only where the provider exposes them: Claude statusline, Codex `rate_limits`, and proxy `usage_polls`; the reset boundary is not exposed. | No exact remaining-quota estimate; use a documented ceiling only where one exists, otherwise report unknown ceiling and approved provisional cap. |
| Claude's 5-hour and 7-day percentages are point samples from the statusline; a monthly window may not be exposed. | Resets are unknown, so a later lower reading does not prove how much was consumed, and percentages cannot be summed across sessions or seats. | Treat sampled percentage increases as lower bounds on use; report observed maxima and sample counts, never a synthesized reset or exact consumption. |
| ChatGPT-plan Sol/Luna calls served through OAuth inside OpenCode are only partly observable. | V2 `opencode.db` scalar projection now ingests OAuth-served calls, but the Go proxy stays authoritative and these seats remain a residual blind spot; Sol is moving out. | Report the residual blind spot; do not report zero, and do not subtract proxy rows from OAuth rows. |
| Antigravity has no local meter and is count-only by design. | Owner-reported calls have no token estimate. | Track calls, not token feasibility; mark confidence low and ceiling unknown unless an owner-approved cap exists. |
| Jev/TypeSafe usage is not in any local log. | No automatic ingestion path is observed. | Record each call manually or accept an explicit gap; S8 needs a ledger entry. |
| Enforcement is after the fact: spend is recorded when the call completes. | A long or runaway call may cross a limit before the ledger sees its completed usage. | `check` is a warning/routing aid, not a preventive quota control or hard stop. |

## 2. Subscription sources and confidence

Observed source formats below come from the existing `scripts/usage_ledger.py`; measured fields are locally recorded usage, not provider quota state.

| Subscription / seats | Source | Measured fields | Not measurable from this source | Confidence |
|---|---|---|---|---|
| Claude Code: Tiers 1, 2, 2s | `~/.claude/projects/**/*.jsonl` (`message.usage`) plus statusline 5-hour/weekly percentage stamps | Input, output, cache-read, cache-creation tokens; session, model, cwd/project, timestamp; `usage.iterations[]` advisor tokens; sampled percentages. | Exact plan reset boundaries; percentages are point samples, not account state. | Medium for logged calls; low for plan feasibility. |
| OpenAI Codex/ChatGPT: Tier 4 and Planner/Luna seats | Codex `~/.codex/sessions` JSONL (`session_meta`, `turn_context`, `token_count`) plus `rate_limits`; V2 `opencode.db` scalar projection for OAuth-served calls | Codex last-turn input/output/cache-write with cached input as cache-read; session, cwd, model; sampled 5-hour/7-day percentages; V2 token and cost fields excluding `providerID=opencode-go`. | ChatGPT-plan reset boundaries; the OAuth seats remain a residual blind spot and Sol is moving out. | Medium for Codex logs; low/incomplete for OAuth seats and plan feasibility. |
| Google Antigravity: Tier 3 | Manual `record` entry per owner-reported use. | Calls; optional tier and metadata. | Tokens and provider quota/reset. | Low; count-only. |
| OpenCode Go pool + proxy: Tier 5 | Proxy SQLite `requests` and `usage_polls`; `opencode.db` session → directory lookup. | Calls; `fresh_in`, `cache_read`, `cache_write`, output, `cost_usd`; backend, model, agent, session, project; 5h/7d/month percentages and caps. | Provider-side quota outside the sampled windows; OAuth sessions outside the proxy. | High for proxy-observed traffic; not a full OpenCode/plan meter. |
| TypeSafe Jev | Manual `record`; no local Jev log observed. | Calls and any manually supplied token fields. | Automatic call discovery and provider quota. | Low until ingestion evidence exists. |
| Advisor calls | Claude assistant usage `iterations[]` with `type: advisor_message`; TypeSafe advisor calls require manual record if applicable. | Claude advisor input/output/cache fields, stored as `kind=advisor`; manual records can include calls/tokens. | Provider allowance and any advisor route absent from these sources. | Medium for Claude logged advisor usage; low for manual entries. |

## 3. Ledger format as built

Observed implementation: SQLite at `$USAGE_LEDGER_DB`, default `~/.local/state/usage-ledger/ledger.sqlite`, at `PRAGMA user_version=2` after an atomic, idempotent migration. The `usage` table keeps primary key `(source, key)` and its earlier columns `source`, `key`, `ts`, `subscription`, `tier`, `kind` (default `usage`), `session`, `model`, `project`, `stage`, `calls`, `input`, `output`, `cache_read`, and `cache_write`, with nullable additions `agent` and `cost_usd` (`NULL` means unavailable; numeric `0` is an observed zero). A `quota` table stores `(source, subscription, window, ts)` with `window` in (`5h`, `7d`, `month`), `used_pct`, optional `resets_at` and `cap_usd`. A `cursor` table stores `(source, path, mark)` with allow-listed JSON marks for incremental sync, and a per-source status row carries `ok`, `empty`, `missing` or `error`.

`INSERT OR REPLACE` makes re-ingestion idempotent and lets a later streaming partial replace the earlier row with the same key. The ledger stores counts, not message content. `tests/test_usage_ledger.py` uses a secret fixture and asserts it never appears in CLI output; the implementation only maps usage metadata into rows. Cursor and status rows can contain private source paths locally and are never exported.

Source names are `claude`, `codex`, `opencode` (proxy rows), `opencode-v2` (V2 `opencode.db` rows), and the quota-only `proxy-polls`, `codex-limits` and `claude-statusline`. Proxy ingestion writes the proxy `agent` value into `agent` and leaves `stage` NULL; a one-time migration moved existing proxy `stage` values into `agent` without touching manual rows or other sources. V2 rows map `providerID` exactly to `openai`, `google` or `deepseek`; `providerID=opencode-go` contributes no V2 usage row because the proxy is authoritative for both Go and Claude Code backends.

## 4. Repository ownership, attribution, and configuration (D25, OPEN-14, S1)

Observed repository artifacts: implementation `scripts/usage_ledger.py`, placeholder `scripts/usage-ledger.example.json`, tests `tests/test_usage_ledger.py`. The task tracker records T1 built at commit `4f1b338`, with S1-S8 implemented; S9 needs a measured week (seven consecutive local dates) and thresholds remain placeholders.

Interpret D25 as the code, schema, config, and derived baseline artifacts living in `workflow_optimisation`; the mutable runtime SQLite database does not. Keep the live DB in host state: it is a mutable binary, may grow, and can contain private usage metadata. Committed outputs under `docs/usage/` are the `rollup` JSON and a hand-written Markdown summary, never the SQLite DB, cursor state or a raw TSV with identifiers.

Attribution behavior observed: an explicit `--tier` on ingestion/record wins. Otherwise `tier_map` uses the first matching entry by project prefix, subscription, model, and/or agent; unmatched rows become `unattributed`. The example config has ordered `tier_map` entries and `thresholds` per subscription. Each threshold defines `unit` (`tokens` or `calls`), `window_hours`, positive `limit`, `downgrade_at`, and `skip_tier3_at`; validation requires `0 < downgrade_at <= skip_tier3_at <= 1`.

## 5. One-week baseline procedure (seven consecutive local dates)

The owner decided on 2026-11-08 that a baseline runs one week, not one day, because usage differs by weekday. FROM and TO are dates in Europe/London, and TO is inclusive. A baseline covers exactly seven consecutive local dates; Monday-Sunday is recommended because it includes weekday and weekend use, but it is never enforced and no dates are hard-coded. The selected live week is Monday 2026-11-23 to Sunday 2026-11-29, an owner choice rather than a product constraint.

Preconditions before sampling starts:

- U1 and U2 are merged; U3 may land during sampling without invalidating the week.
- The owner has activated the sync timer on a stable checkout, and the activation time and revision are recorded (owner activation 2026-11-20 19:48 GMT, ten-minute cadence).
- The owner has selected a representative week and recorded why it is representative.
- Use the live `~/.local/state/usage-ledger/ledger.sqlite` that the timer maintains. Never commit that DB, its cursor state or a raw TSV with identifiers.

1. Confirm the timer and capture source freshness before the week starts. `sync` is idempotent and safe to run manually.

   ```fish
   systemctl --user list-timers usage-ledger-sync.timer
   systemctl --user show usage-ledger-sync.timer -p ActiveEnterTimestamp -p FragmentPath
   python3 scripts/usage_ledger.py sync --since 2026-11-23 --json
   ```

2. Record every Antigravity use and every manual/TypeSafe call with an explicit timestamp inside the week. Example syntax (replace values with observed metadata):

   ```fish
   python3 scripts/usage_ledger.py record --subscription google --tier 3 --kind usage --calls 1 --project workflow_optimisation --stage owner-reported --ts 2026-11-23T09:00:00+00:00
   python3 scripts/usage_ledger.py record --subscription typesafe --tier 2 --kind jev --calls 1 --input 1200 --output 80 --project workflow_optimisation --ts 2026-11-23T09:30:00+00:00
   ```

   The implemented record flags are `--subscription` (required), and optional `--tier`, `--ts`, `--kind`, `--session`, `--model`, `--project`, `--stage`, `--calls`, `--input`, and `--output`. If `--ts` is omitted the current UTC time is used, so specify timestamps that fall inside the week.

3. Produce the rollup JSON for the whole week. Both dates are required and inclusive; the document is schema v2 with every requested day, period totals, quota samples and coverage.

   ```fish
   python3 scripts/usage_ledger.py rollup --from 2026-11-23 --to 2026-11-29 --json > docs/usage/baseline-2026-11-23.json
   ```

4. Do not render the Markdown summary from a script: `rollup` has no `--md` mode, and no renderer is planned. Write `docs/usage/baseline-2026-11-23.md` by hand from the JSON and the coverage rows, and state the exact FROM/TO dates, timezone and selected week.

5. Capture freshness, gaps and manual records. For each source record its status, `last_seen` age, rejected counts and any missing interval; every manual row must carry its explicit timestamp. A blank subscription or tier is no observed row, not zero provider usage, and a stale source is not continuous coverage.

**Minimum hand-written summary fields:**

| Field | What to record |
|---|---|
| Weekday totals | Per local date (Monday-Sunday), subscription and tier: calls, input, output, cache-read, cache-write and measured API spend. |
| Attribution | Tier rule used for each row group; list unmatched `unattributed` rows separately. |
| Quota windows | Per subscription and window: sample count, observed maximum, comparable sampled increase (a lower bound) and reset-window maxima. |
| Coverage | Source status, `last_seen` age, rejected counts and missing intervals; never zero-fill. |
| Feasibility | Used amount, documented ceiling and window, ratio and confidence, or `unknown ceiling` with confidence. |
| API spend | Measured `cost_usd` with `cost_observed_calls`; no pricing estimate for unmeasured calls. |
| Owner review | Evidence review status, approved provisional caps, config revision and unresolved gaps. |
| Privacy | Confirm counts and sanitized metadata only, with no identifiers or raw text. |

Lower-bound caveat: a sampled percentage increase is a lower bound on use, never actual daily consumption, and a reset is unknown unless the provider reports one. Report unknown ceilings as unknown rather than inventing a cap.

6. Privacy rules: publish counts and sanitized metadata only. Omit full paths, session and account identifiers, and raw source text; use repository basenames only when attribution genuinely needs them. Never commit the ledger or cursor DB, and never commit a raw TSV that contains identifiers.

7. Threshold authority: the owner reviews the evidence and approves any limit, downgrade fraction or skip fraction in the daily review. This procedure calibrates nothing and changes no threshold.

**Retrospective rehearsal (pipeline validation only):** a retrospective run over 2026-11-13..2026-11-19 validates that sync and rollup return exactly seven days, weekday coverage and honest coverage rows. It is labelled retrospective and is NOT the live baseline, which remains 2026-11-23..2026-11-29; it was not run by the implementer of this procedure and produces no committed artifact.

Implemented CLI forms: `sync [--since --claude-root --codex-root --proxy --opencode-db --statusline-root --json]`, `rollup --from --to [--config --json]`, `record --subscription ... [--tier --ts --kind --session --model --project --stage --calls --input --output]`, the legacy `ingest-*` and `report` commands, and `check --config`.

## 6. Threshold calibration (S10-S11)

The example config's numeric limits and fractions are placeholders, not measured values. Calibrate `limit` from a provider-documented ceiling when one exists and its window matches the ledger. Otherwise the measured week is a lower bound on observed use, not a ceiling; label any provisional limit as an owner-approved conservative cap with low confidence.

Choose `downgrade_at` and `skip_tier3_at` so a normal weekday remains below both and a runaway day crosses the intended threshold. Test both threshold transitions before relying on them. One week (seven consecutive local dates) is the S9 baseline; several representative weeks, or at least several days including peak usage, are preferred for calibration before fixing numbers. `check` observes completed usage and cannot prevent an in-flight call from exceeding a limit.

| Calibration case | Expected result |
|---|---|
| Usage below downgrade fraction | `ok` (exit 0). |
| Usage at/above downgrade fraction but below skip fraction | `downgrade-model` (exit 1). |
| Usage at/above skip fraction | `skip-tier3` (exit 2). |
| Invalid units, limits, windows, or fractions | Bad config (exit 3). |

Test using a disposable DB and controlled recorded rows; do not alter the live DB or rely on a real provider limit crossing. For token thresholds, cached tokens do not contribute to `check`'s numerator, so compare the test's input + output with the expected fraction explicitly.

Threshold approval should occur only after the baseline artifact is reviewed:

1. Confirm source coverage and tier attribution, including every `unattributed` row.
2. Record any provider-documented ceiling with its source and matching reset window.
3. Separate measured values from estimates, caps, and unobserved usage.
4. Choose provisional downgrade/skip fractions and identify the owner approving them.
5. Exercise all `check` states in a disposable DB and verify exit codes.
6. Review whether a normal and a high-use day produce sensible routing states.
7. Publish the approved config change separately from baseline evidence; retain its revision in the artifact.

Do not use an `ok` result as proof that quota remains. It means only that recorded rows are below the configured limit in the configured window.

## 7. Known gaps and decisions needed

| Decision | Required owner choice |
|---|---|
| OAuth-served OpenCode models | Resolved by U1: V2 `opencode.db` scalar projection ingests OAuth-served calls, with `providerID=opencode-go` excluded because the proxy is authoritative. A residual ChatGPT-plan blind spot remains and Sol is moving out. |
| Claude windows | Resolved for observation by U2: the statusline is sampled for 5-hour and 7-day percentages. Resets are unknown and percentages are lower bounds; provider quota state remains unreadable. |
| TypeSafe/Jev | Define a supported ingestion path or retain manual `record` entries and accept omission risk. |
| Antigravity | Accept count-only feasibility or select an owner-approved proxy/cap; the ledger has no local token meter. |
| Live DB policy | Confirm that the runtime DB is never committed (recommended: no, keep only derived artifacts). |
| Baseline duration | Owner decision (2026-11-08): one week (seven consecutive local dates), Monday-Sunday recommended but never enforced; several weeks preferred for calibration. |
| `stage` semantics | Resolved by U1: proxy ingestion writes the proxy agent into `agent` and leaves `stage` NULL; a one-time migration moved existing proxy `stage` values into `agent`. |
| Threshold authority | Name who approves limits, downgrade/skip fractions, and any conservative cap. |
