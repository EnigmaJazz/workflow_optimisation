# Maintenance session 13/12/26 to 14/12/26 (Q179 U4, first session)

- Trigger: Q179 setup (first session). Lead: tracker Tier 2. Sandbox Tier 2 (`orca-a3`) gave the supervisor and
  timer evidence on 13/12/26.
- Status: CLOSED 18/12/26 (docs merged `eb0d873`). Earlier: OPEN for items 2 to 4 below. The version and pin work is done. The native-review smoke check passed on
  14/12/26. The Q178 probes were not needed (step 6 of `docs/maintenance/checklist.md`).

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
   check, including its review start. Result (14/12/26 10:10 to 10:20 UTC): PASS. Lineage `review-155d5bf9cd7a36e5`,
   candidate `53089a0..49016f3` committed-only, worktree `q73-review` (branch `review/q179-u4a`), fresh master
   `term_b3cab956`. Risk tier high; 14 files, 275 lines. Four lenses ran: risk 1, resilience 3, readability 0,
   reliability 0. Verdict approved, acknowledged (`target_already_acknowledged`). No refusal code, no correction.
   Advisory findings (non-blocking):
   - R1-001 WARNING `scripts/v2-plugin-autoupdate.py:106`: the comma lookahead skips only whitespace. A block comment
     between a trailing comma and `]` or `}` leaves the comma, so the fallback parse fails. The baseline accepted it.
   - R4-rollback-split-removed WARNING `scripts/derive-v2-config.py:89-92`: the V1/V2 version split is gone. V1 rollback
     gets AFT 0.66.0, not verified on V1. The written rollback procedure cites the deleted `V2_PLUGIN_VERSIONS`
     (see items 2 and 3).
   - R4-verifier-red-until-derive-apply WARNING `verify/checkers/v2-runtime-config.py:31`: a live config derived before
     U4a fails the exact-pin check until derive `--apply` and a restart. Already done on 14/12 00:25.
   - R4-exact-pins-timer-report-only SUGGESTION `scripts/derive-v2-config.py:270`: registry fixes now arrive only
     through maintenance sessions. This is the owner decision of 13/12/26 and the checklist cadence.
   Limit: the master could not read the canonical `WORKFLOW.md` (EACCES). The review is read-only, so it continued.
   Q178 probes: not needed this session (no core version change; owner 14/12/26 "Yes").
2. CLOSED 18/12/26: V1 removed by Q184. Was: V1 rollback path now gets AFT 0.66.0 from the shared source. Not tested on V1 (V1 service inactive).
3. DONE 18/12/26 on `fix/q179-pin-docs` `04c5575` (lean verify PASS; `tests.test_verifier_v2_mode` OK); owner merges. Was: stale docs: `docs/upgrades/opencode-v2-operations.md` (lines 63, 114, 312, 319, 344, 373, 377, 409, 428) and
   `docs/upgrades/opencode-v2-cutover.md:39` still describe `~` ranges and `V2_PLUGIN_VERSIONS`.
4. Owner calendar reminder: DONE 18/12/26. Owner "Yes, on Fridays starting in 2 weeks". Todoist task `6jCJ3P43xhhRMV6w`, every other Friday from 01/01/27.
