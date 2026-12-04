# Q120 U4b-2: quota-percentage thresholds for `check`

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q120-u4b-antigravity` (branch `feat/q120-u4b-antigravity`, HEAD `09e4ce3`). Commit nothing.
Route: D40 direct route, Claude implementer (owner approved 04/12/26).
Threat model: in scope = a wrong state from stale, missing or malformed quota samples; a bad config. Out of scope = hostile local processes, a compromised account.

## Why

The measured baseline (23/11 to 03/12) shows the providers' own quota percentages are the reliable signal: Claude 5 h and 7 d and OpenAI 5 h reached 100% on 27/11, OpenAI 7 d 100% on 29/11, OpenCode Go month 95% on 03/12. The limits in tokens are not known, so the current token-limit `thresholds` cannot be set from data.

## Requirements

1. New optional config key `quota_thresholds`: `{subscription: {window: {"downgrade_at": pct, "skip_tier3_at": pct, "max_age_hours": h}}}`. `window` is one of `5h`, `7d`, `month`. Validate in `load_config`: `0 < downgrade_at <= skip_tier3_at <= 100`, `max_age_hours > 0`; otherwise `die` as today.
2. `check` evaluates each configured (subscription, window) from the `quota` table: take the newest sample for that pair with `ts <= now`. If there is none, or it is older than `max_age_hours`, print `<sub>\t<window>\tunknown\tno recent sample` and treat it as state 0 (unknown never blocks work); a stale sample is not used.
3. Otherwise state = 2 (`skip-tier3`) if `used_pct >= skip_tier3_at`, 1 (`downgrade`) if `>= downgrade_at`, else 0. Use the existing `STATES` names. Print `<sub>\t<window>\t<STATE>\t<used_pct>% (sample <ts>)`. The exit code stays the worst state, combined with the existing token `thresholds` (both may be present; either may be absent).
4. A new real config file `scripts/usage-ledger.thresholds.json` with `quota_thresholds` only:
   - `claude`: `5h` and `7d` at downgrade 70, skip 90, max age 6 h (5h) and 24 h (7d).
   - `openai`: `5h` and `7d`, the same numbers.
   - `opencode-go`: `5h` 70/90 (6 h), `7d` 70/90 (24 h), `month` 80/95 (24 h).
   - `opencode-cc`: `5h` and `7d` 70/90 (6 h, 24 h), `month` 80/95 (24 h).
   - `antigravity`: `5h` and `7d` 70/90 (6 h, 24 h).
   - `antigravity-3p`: `5h` and `7d` 70/90 (6 h, 24 h).
   Add a `_note` key: "Quota percentages reported by each provider; measured baseline 23/11-03/12/26 (Q120 U4b)". `load_config` must ignore keys that start with `_`.
5. Tests in `tests/test_usage_ledger.py` (write them first and see them fail): each state at the boundary (69.99 → ok, 70 → downgrade, 90 → skip-tier3); newest sample wins over an older higher one; a sample older than `max_age_hours` gives `unknown`; no sample gives `unknown`; a sample after `--now` is ignored; invalid config values die with exit 3; the real `scripts/usage-ledger.thresholds.json` loads and every subscription and window in it is one the ledger records (`5h`, `7d`, `month`); the exit code combines token and quota states.

## Edit surfaces

`scripts/usage_ledger.py`, `tests/test_usage_ledger.py`, new `scripts/usage-ledger.thresholds.json`. No other file.

## Verification (run and report the output verbatim)

    python3 -m unittest tests.test_usage_ledger tests.test_usage_ledger_docs 2>&1 | tail -3
    python3 -m unittest discover -s tests 2>&1 | grep -E '^(Ran|OK|FAILED)'
    python3 scripts/usage_ledger.py check --config scripts/usage-ledger.thresholds.json; echo "exit $?"
    git diff --stat

The last `check` reads the real ledger read-only; that is allowed. Size target: under 200 changed lines.
