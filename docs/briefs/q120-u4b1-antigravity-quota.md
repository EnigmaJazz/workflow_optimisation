# Q120 U4b-1: Antigravity quota source for the usage ledger

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q120-u4b-antigravity` (branch `feat/q120-u4b-antigravity`, base `8c606db`). Tier 2 made the branch.
Route: D40 direct route, Claude implementer (owner approved 04/12/26).
Threat model: in scope = wrong, stale or malformed quota data; `agy` missing, slow or failing; a sync run that blocks or corrupts the other sources. Out of scope = a hostile `agy` binary, a compromised account, other local users.

## Outcome

`usage_ledger.py sync` records Antigravity quota samples on each run, so that `rollup` shows Antigravity 5 h and weekly use next to the other subscriptions.

## Source

The official Antigravity CLI gives its quota in machine-readable form at zero token cost:

    agy -p "/usage" --output-format json

Real output (04/12/26, trimmed):

    {"conversation_id":"","status":"SUCCESS","response":"...","duration_seconds":0,"num_turns":0,
     "usage":{"input_tokens":0,"output_tokens":0,...},
     "command":{"name":"usage","data":{"description":"...","groups":[
       {"name":"Gemini Models","description":"Models within this group: Gemini 4 Neon, ...","buckets":[
         {"id":"gemini-weekly","name":"Weekly Limit Remaining","window":"weekly","remaining_fraction":0.9727614521980286,"reset_time":"2026-12-11T06:23:23Z"},
         {"id":"gemini-5h","name":"Five Hour Limit Remaining","window":"5h","remaining_fraction":0.94985032081604,"reset_time":"2026-12-04T21:18:26Z"}]},
       {"name":"Claude and GPT models","description":"Models within this group: Claude Opus 5.5, Claude Sonnet 5.5","buckets":[
         {"id":"3p-weekly","name":"Weekly Limit Remaining","window":"weekly","remaining_fraction":1,"reset_time":"1970-01-01T00:00:00Z"},
         {"id":"3p-5h","name":"Five Hour Limit Remaining","window":"5h","remaining_fraction":1,"reset_time":"1970-01-01T00:00:00Z"}]}]}}}

## Requirements

1. Add a sync source `antigravity-usage` to `sync()` in `scripts/usage_ledger.py`, after `claude-statusline`. Add it to `ROLLUP_SOURCES` and `ROLLUP_CAPABILITIES` (`["quota"]`).
2. New flag `--agy` on `sync`, default `~/.local/bin/agy`. If the file is absent or not executable, raise `MissingSource` (status `missing`, other sources unaffected).
3. Run exactly `[agy, "-p", "/usage", "--output-format", "json"]` with `subprocess.run`, no shell, `timeout=60`, stdin `DEVNULL`, output captured. A timeout, a non-zero exit, output that is not JSON, or `status != "SUCCESS"` raises `BadSource` (status `error`). Never print the raw output.
4. Map each bucket to one `put_quota` row, keyed by group `id` prefix:
   - bucket `id` starts with `gemini-` → subscription `antigravity`; starts with `3p-` → subscription `antigravity-3p`; any other id → count as rejected, skip.
   - `window`: `5h` → `5h`; `weekly` → `7d`; any other value → rejected, skip.
   - `used_pct = (1 - remaining_fraction) * 100`, rounded to 2 decimals. Reject a fraction that is not a finite number in [0, 1] (bool is not a number).
   - `resets_at`: `quota_reset(reset_time)`; a reset at or before `1970-01-02T00:00:00Z` (the unused-bucket marker) becomes `None`.
   - `ts`: the sync time (`now_iso()`), the same for all buckets of one run. `source="antigravity-usage"`, `cap_usd=None`.
5. Return `(counts, last, seen, rejected, 0, True)` like `statusline_sync`; `seen` = buckets read, `last` = the run `ts`.
6. Tests in `tests/test_usage_ledger.py`, using a fake `agy` script under the test temp dir (pass `--agy`). Existing test helpers that call `sync` must pass `--agy` to a missing path so they stay offline. Cover:
   - the real sample above → 4 quota rows with the expected subscriptions, windows, `used_pct` and `resets_at` (`None` for the 1970 marker);
   - `rollup` shows `antigravity` 5 h and 7 d `max_used_pct` from those rows;
   - missing binary → `missing`; non-zero exit, bad JSON, `status` not `SUCCESS`, and a timeout (fake script sleeps; patch the timeout low or make it a module constant the test can lower) → `error`, and the other sources still report their own status;
   - an unknown bucket id, an unknown window, and a fraction of 1.5, `true` and `NaN` are rejected, not stored;
   - the fake binary receives exactly the five-element argv (positive control: the fake writes its argv to a file).
7. Update the sync source list in any test that enumerates sources (for example line 22 and line 974).

## Edit surfaces

Only `scripts/usage_ledger.py` and `tests/test_usage_ledger.py`. No other file. No commit.

## Verification (run and report the output)

    python3 -m unittest tests.test_usage_ledger -v 2>&1 | tail -5
    python3 -m unittest discover -s tests 2>&1 | tail -3
    python3 scripts/usage_ledger.py sync --help | grep -- --agy
    git diff --stat

The full suite has 9 known failures on base `8c606db` (`test_derive_v2_config.RealConfig`, `test_verifier_v2_config`); report any other failure. Do not run `sync` against the real ledger.

Size target: under 200 changed lines.
