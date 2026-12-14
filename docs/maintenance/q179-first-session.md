# Maintenance session 13/12/26 to 14/12/26 (Q179 U4, first session)

- Trigger: Q179 setup (first session). Lead: tracker Tier 2. Sandbox Tier 2 (`orca-a3`) gave the supervisor and
  timer evidence on 13/12/26.
- Status: OPEN. The version and pin work is done. The Q178 probes and the native-review smoke check are not run yet
  (step 6 of `docs/maintenance/checklist.md`).

| Component | Before | Proposed | Resolved (live, 14/12 00:26) | Notes |
|---|---|---|---|---|
| @opencode/cli | 2.5.1 | hold | 2.5.1 (exact, V2 prefix) | no upgrade |
| gentle-ai | 5.3.0 | hold | 5.3.0 (`brew pin`) | no upgrade |
| @cortexkit/aft-opencode | source 0.62.0, live `~0.66.0` | 0.66.0 exact | 0.66.0 | source and live agree |
| @cortexkit/opencode-magic-context | `~0.49.34` live | 0.49.34 exact | 0.49.34 | |
| @fro.bot/systematic | `~3.31.4` live | 3.31.4 exact | 3.31.4 | |

## Findings

1. OpenCode 2.5.1 plugin supervisor: it follows every `~`, `^` or `@latest` npm spec. At activation and every 24 h it
   updates and reloads them. No config key controls it. It does not follow an exact version (sandbox Tier 2, binary
   offsets 173440350, 185159772, ~181431900). The guarded timer was therefore not the only update path.
2. `v2-plugin-autoupdate.service` refused every run from 11/12 to 13/12 ("Expecting ',' delimiter"). Its comment regex
   deleted text inside the glob string `"**/*.key"`. The last good run was 10/12. The move of AFT to 0.66.0 did not come
   from the timer.

## Owner decisions

- 13/12/26 "Yes": pin `@opencode/cli` 2.5.1 and gentle-ai 5.3.0; maintenance every two weeks and for each security release.
- 13/12/26 "Yes": exact pins everywhere, AFT 0.66.0, the timer only reports, all updates come from maintenance sessions.

## Changes and verification

| Unit | Commit (workflow `main`) | Verification |
|---|---|---|
| U1 hold core | `c2a41a4` | 15 focused tests OK; owner ran `brew pin gentle-ai`; held notices in `check-updates.sh` report |
| U2 drift checker | `53089a0` | full suite 1590 OK; manifest ok |
| U4a exact pins, timer parse fix | `49016f3` | full suite 1592 OK; derive dry run exact; timer parses the live config |

After `derive --apply` and the restart (14/12 00:25:43):

- `jq '{update, autoupdate, automations}'`: `null`, `false`, `false`.
- Drift checker: `result: clean (0 drift, 0 unavailable)`.
- `bun scripts/check-v2-stack.ts`: the first runs at 00:25 and 00:26 reported `missing: aft-opencode,
  opencode-magic-context, systematic`. The exact specs were new cache entries, installed at 00:26:04 to 00:26:45.
  The run after that: `All checks passed` (10 plugins loaded).

## Rollback route

Set the previous exact pin in `global-config/opencode.json`, derive `--apply`, restart `secure-opencode-v2.service`.
Do not restore a `~` range: the supervisor follows it again. Cached exact copies: AFT 0.62.0 and 0.66.0.
AFT 0.63.5 is the earlier tested V2 rollback (`docs/upgrades/opencode-v2-operations.md`).

## Remaining holds and open items

1. Native-review smoke check: owner 14/12/26 "Yes" to one native review of `49016f3` (U4a) after 10:00 UTC as the smoke
   check, including its review start. Result: pending.
   Q178 probes: not needed this session (no core version change; owner 14/12/26 "Yes").
2. V1 rollback path now gets AFT 0.66.0 from the shared source. Not tested on V1 (V1 service inactive).
3. Stale docs: `docs/upgrades/opencode-v2-operations.md` (lines 63, 114, 312, 319, 344, 373, 377, 409, 428) and
   `docs/upgrades/opencode-v2-cutover.md:39` still describe `~` ranges and `V2_PLUGIN_VERSIONS`.
4. Owner calendar reminder (every two weeks): not yet confirmed.
