I inspected the existing ledger, its CLI tests, the S9/D6 requirements and baseline documentation, and obtained schema-only clarification from Tier 2. The specification below extends rather than rebuilds the ledger, fixes incomplete-message and quota-reset pitfalls, and cuts features that do not serve D6. Implementation, executable real-host evidence, owner timer installation and the selected live week remain outstanding.

# Q120 D1 implementation specification

## Authority, boundaries and evidence
- Base: feat/q120-usage-ledger from main cd0f84d; no writes, tests or builds performed by this specification worker
- Existing anchors: scripts/usage_ledger.py:20-43 schema/upsert, :67-80 Claude/advisors, :83-100 Codex, :103-110 proxy, :139-156 attribution, :159-174 legacy report, :193-210 CLI; tests/test_usage_ledger.py existing subprocess fixture pattern
- D6: docs/specs/multi-tier-orchestration.md:31 and :253-276; S9: docs/specs/multi-tier-orchestration-criteria.md:33; existing owner week decision: docs/TODO.md:2252-2255
- Accepted Tier 2 decisions: Claude codecast stamp sampling only; cc, google API and deepseek included; parameterized baseline dates; one week rather than one day; no global hook changes or owner-unit installation by implementer
- Standard library only; local source reads only; never query credentials, transcript content, titles, previews, account names or Orca stores; retain manual Antigravity/Jev recording
- U1-U4 each planned below 400 authored additions plus deletions including tests/docs; split out helpers only for actual clarity, not a 600-line threshold; if a proposed unit exceeds the budget, return to Planner for a smaller coherent unit rather than omitting tests
- Tests first: CLI-level observed RED, implementation GREEN, focused suite; every negative/absence assertion paired with a successful positive fixture/control; existing CLI behavior retained except explicitly documented stage correction

## U1 — schema v2, bounded incremental sync and V2 ingestion
Surfaces: scripts/usage_ledger.py; tests/test_usage_ledger.py
Budget: approximately 160 implementation + 210 test lines

### Database contract
- Existing usage table and PRIMARY KEY(source,key) retained; nullable additions only: agent TEXT, cost_usd REAL; no reasoning column
- Existing columns/keys/timestamps retained, manual rows untouched; cost_usd NULL means unavailable, numeric 0 means observed free/zero cost
- PRAGMA user_version=2 only after a successful atomic, idempotent migration; inspect table_info before each ALTER; refusal on future user_version>2 before mutation; rollback migration on error
- One-time migration for source='opencode': agent=COALESCE(agent,stage), stage=NULL; do not touch manual stage or other sources; new proxy rows have agent set and stage NULL
- Add cursor(source TEXT NOT NULL,path TEXT NOT NULL,mark TEXT NOT NULL,PRIMARY KEY(source,path)); mark is allow-listed JSON with schema_version=2
- File cursor mark: size,mtime_ns,since_floor; DB cursor mark: watermark,since_floor,pending_ids; source-status cursor uses path='' and mark {schema_version,status,last_attempt,last_seen,rows_seen,rejected}
- status enum: ok,empty,missing,error; last_seen nullable UTC timestamp; rows_seen from last attempted source scan, not provider-wide completeness; source errors keep last successful data cursor unchanged
- Source names: claude,codex,opencode for existing proxy rows,opencode-v2 for new V2 rows; quota-only source names established in U2; cursor contains private source paths locally, never exported
- Keep existing put helper as sole usage upsert path; track actual inserted versus changed versus unchanged rows, not sqlite total_changes on INSERT OR REPLACE; data rows and their cursor advance committed together per successful source
- No raw JSON, raw line, error repr, account or content column in any ledger table or diagnostic

### CLI
- Add sync [--since YYYY-MM-DD] [--claude-root PATH] [--codex-root PATH] [--proxy PATH] [--opencode-db PATH] [--statusline-root PATH] [--json]
- --since is an inclusive Europe/London calendar-date lower bound; omitted initial floor is 14 local days ago; existing successful cursors continue from their stored floor, never silently slide away unprocessed data
- Explicit --since forces a bounded replay from that date, ignoring skip cursors for this invocation; this is also the repair/backfill mechanism; no arbitrary historical full scan on a routine timer tick
- Defaults: existing Claude/Codex/proxy paths; V2 ~/.local/share/opencode-v2/data/opencode/opencode.db; stamps ~/.codecast/statusline
- Existing ingest-* commands and explicit --root/--proxy/--opencode-db remain usable; switch stale default opencode-db to V2, retain session-directory lookup compatibility for explicitly supplied legacy session table; missing optional directory metadata leaves project NULL, never prevents token ingestion
- New sync default TSV: source,status,inserted,updated,unchanged,last_seen; --json: {schema_version:2,sources:[{source,status,inserted,updated,unchanged,last_seen,rejected}]}; stable ordering, no paths/IDs in output
- Missing source: visible status, exit 0; unreadable existing source/incompatible schema: redacted error status and exit 3, other sources still attempted; successful empty source differs from missing/error
- Preserve existing report/check output, flags and check exit codes; for legacy report --stage matching of proxy rows, use agent as the historical compatibility alias only for source=opencode, including migrated rows; do not fabricate stage values in storage or new rollup
- Preserve existing record/report/check JSON-free interfaces and threshold numbers; update command help for new flags and stage compatibility

### Incrementality and parser allow lists
- JSONL: fingerprint unchanged files with size+mtime_ns AND requested floor; changed files reread whole in file order; filtering by timestamp occurs after replaying metadata and cumulative counters, never before Codex session_meta/turn_context
- Malformed/trailing incomplete JSONL line: skip with bounded rejected count, never echo text; fingerprint change on later append permits reread; unchanged-file replay emits unchanged/skip evidence, not invented inserted counts
- Claude allowed extraction: timestamp,uuid,requestId,sessionId,cwd,agentId,message.id,message.model,message.usage.{input_tokens,output_tokens,cache_read_input_tokens,cache_creation_input_tokens,iterations}; within iterations only type,model and the four token fields
- Claude key message.id:requestId, fallback uuid:requestId only where required by current parser; missing both identifiers rejects; last partial wins; advisor_message iteration gets existing :advN key, kind=advisor, separate tokens/call; synthetic models skipped; agentId may populate agent metadata without implied tier
- Across main/subagent files, collect keys for changed files then re-resolve those keys against overlapping files so an old duplicate cannot replace a final richer observation; deterministic timestamp ordering with final file/line tie-break, same result on full and incremental replay; do not store unrelated conversation fields
- Codex allowed extraction: timestamp,type; payload session_meta.id/cwd, turn_context.model; token_count.info.total_token_usage and last_token_usage input_tokens,cached_input_tokens,output_tokens,cache_write_input_tokens; preserve existing cumulative-total repeat suppression and file-basename:line key
- Codex fresh input=input_tokens-cached_input_tokens; output unchanged; do not add reasoning again to output; reject impossible negative counts rather than publishing negative usage
- Proxy requests SQL selects only id,started_at,session_key,agent,COALESCE(logical_model,requested_model),backend,fresh_in,cache_read,cache_write,output,cost_usd when available; never SELECT *; old schemas without cost_usd yield NULL
- Proxy keys remain source=opencode,key=str(id), subscription=opencode-go or opencode-cc, explicit tier=5 retained; other backend rejected; no account/key_type/endpoint/error text/pool_share
- V2 schema supplied by Tier 2: session_message(id,session_id,type,seq,time_created,time_updated,data), time_created/time_updated epoch milliseconds; indexed time_created and primary-key id
- V2 SQL projects scalar id,session_id,time_created and json_extract(data,'$.model.id'), '$.model.providerID', '$.agent', '$.tokens.input', '$.tokens.output', '$.tokens.cache.read', '$.tokens.cache.write', '$.cost', '$.time.completed'; no data/content/snapshot/rawFinish selection; guard malformed JSON with json_valid
- V2 select type='assistant'; finalized usage requires valid tokens and completion marker; unfinished ids tracked in cursor pending_ids and retried by indexed id until finalized, even when older than six-hour overlap; a missing/deleted pending row is counted as unavailable, not fabricated usage
- V2 key=id; subscription openai/google/deepseek mapped exactly from providerID; unknown providers counted as rejected/unmapped coverage, never silently mislabeled as a known subscription
- Mandatory double-count exclusion: providerID='opencode-go' contributes no V2 usage row; proxy is authoritative for BOTH go and cc; no other model-name/seat heuristic deduplication
- V2 tier unset unless explicitly known; reuse config first-match tier_map, allowing agent matches through the existing row-matching helper; no model-to-tier guess; project NULL when no schema-confirmed allow-listed directory mapping exists
- SQL sources opened URI mode=ro, parameterized bounds; normalize selected epoch-ms/ISO timestamps to UTC for new rows
- Proxy requests creation watermark with six-hour overlap; V2 creation watermark with six-hour overlap PLUS pending-id retries; bounded replay --since repairs older revisions; disclose that arbitrary amendments to already-completed older rows are not a full CDC guarantee
- SQL cursors only advance to observed maxima; never advance to wall clock after an empty/error scan; fixed --since scope cannot be narrowed by accidental future timestamps

### Tests
- v1 fixture DB with a proxy stage=planner row and a manual stage=build row; migration leaves original keys/counts, moves only proxy metadata, version=2; second migration identical; rollback and future-version refusal leave data unchanged
- Synthetic V2 table with completed openai,google,deepseek assistants, an opencode-go assistant, a user row, unfinished assistant, malformed data and SECRET in content/snapshot; positive expected numeric row for each accepted provider and exact skipped/rejected counts
- Example openai tokens input=10,output=4,cache.read=3,cache.write=2,cost=0.25 => exactly those four counts and cost; no reasoning addition; proxy go duplicate with matching session => exactly one go usage call from proxy and no V2 duplicate
- Run sync twice: identical usage/quota keys/totals, second inserted=0; append a JSONL event and update a pending V2 row after simulated >6h => exactly one new finalized V2 row plus appended event, not a lost call
- Unchanged JSONL cursor skip with another changed file as positive processed control; explicit older --since imports older known fixture row; malformed final line repaired by append becomes visible
- Claude main/subagent duplicate m1:r1, streamed partial and final, advisor iteration => one main call with final counts plus one advisor; reprocess only older duplicate file => unchanged final result
- DB-bytes privacy: assert SECRET exists in actual source fixture content/snapshot/account/problematical fields; assert expected positive usage/quota rows and numeric counts exist; assert SECRET absent from ledger.sqlite bytes, any ledger WAL/journal sidecar, stdout AND stderr; test all source formats, not an empty fixture
- Source immutability fixture: capture input SQLite bytes before/after successful sync with positive row count; missing-source and incompatible-schema tests each paired with healthy-source insertion; no leak from malformed-source diagnostics
- Legacy regression controls: existing ingest-* numeric results, manual record, tier_map, report filters/windows and all check states; proxy stage compatibility report still returns prior output after migration

### Executable done means
- Implementer runs python3 -m unittest tests.test_usage_ledger -v and reports actual result, not this document as proof
- Host executor creates TMP=$(mktemp -d) outside worktree and exports USAGE_LEDGER_DB="$TMP/ledger.sqlite"; runs python3 scripts/usage_ledger.py sync --since "$FROM" --json twice against default REAL host roots
- Execute a local readback using sqlite3 in Python: SELECT count(*) FROM usage WHERE source='opencode-v2' AND subscription='openai' must be >0; second sync inserted=0 absent genuine new host activity; otherwise compare captured keys rather than pretend a concurrent host is static
- Record elapsed time, source statuses, counts and redacted coverage only; no full paths/content in committed evidence; source unavailable is a failed/pending host check, not PASS

## U2 — quota snapshots and owner-installed timer
Surfaces: scripts/usage_ledger.py; tests/test_usage_ledger.py; docs/systemd/usage-ledger-sync.service.template; docs/systemd/usage-ledger-sync.timer.template
Budget: approximately 120 implementation + 180 tests + 45 template lines

### Schema and source contracts
- CREATE TABLE quota(source TEXT NOT NULL,subscription TEXT NOT NULL,window TEXT NOT NULL CHECK(window IN ('5h','7d','month')),ts TEXT NOT NULL,used_pct REAL NOT NULL CHECK(used_pct>=0 AND used_pct<=100),resets_at TEXT,cap_usd REAL,PRIMARY KEY(source,subscription,window,ts))
- Idempotent creation in schema v2; cap_usd optional nonnegative observed cap; resets_at exact normalized UTC or NULL; no relative-reset text, account or title stored
- Proxy usage_polls exact columns from Tier 2: id,backend,polled_at,ok,windows,problems,schema_signature,error; select only id,backend,polled_at,ok and json_extract of windows.fiveHour/weekly/monthly.{usedPct,resetsAt,capUsd}; do not select windows wholesale or problems/error
- ok=1 and valid numeric usedPct including 0 required per accepted window; fiveHour->5h,weekly->7d,monthly->month; subscription opencode-go/opencode-cc; source=proxy-polls; polled_at is sample ts; failed polls update coverage, not zero samples
- Indexed proxy backend+polled_at watermark/overlap; explicitly process both backends; missing/malformed optional window rejects only that window while recording rejection
- Codex token_count.payload.rate_limits.primary/secondary: allow only used_percent,window_minutes,resets_at; source=codex-limits,subscription=openai; classify by actual window_minutes=300/10080, not primary/secondary names alone; epoch-seconds resets_at; timestamp from event
- Extract Codex quota independently of token usage acceptance: repeated totals, zero token usage or info=null may still contain valid quota; no token-row dedupe should suppress quota observation
- Claude: source=claude-statusline,subscription=claude; inspect last rendered line only; strict bounded regex for the documented session N%, resets in duration · week N%, resets in duration segment; percentages numeric 0..100; allow only documented duration components d/h/m and spacing, ignore all surrounding account/session labels without storing them
- Stamp timestamp=file mtime UTC; unchanged mtime/text yields same PK, not a new sample per timer tick; stamp filename/session id not exported; stale files stay stale in coverage
- IMPORTANT correction: rounded relative countdowns are NOT exact reset identities; Claude resets_at=NULL and consumed/peak-by-reset unavailable, rather than synthesizing a drifting timestamp and bogus consumption; retain daily observed maxima and explicit approximation gap
- Multiple Claude stamps/Codex sessions observe one configured account; never sum percentages across sessions; same-source/window/timestamp conflicts resolve to max used_pct with reset disagreement made unknown; report observed sample counts, not a claim of distinct account events

### Timer
- oneshot ExecStart=/usr/bin/python3 %h/ai-workspace/workflow_optimisation-main/scripts/usage_ledger.py sync
- Default ledger host-state path; OnBootSec=2min, OnUnitActiveSec=10min, Unit=usage-ledger-sync.service; restrictive UMask=0077; no install/start/restart actions in scripts
- Owner reviews stable checkout revision and installs/enables user units only after U1+U2 verified; template must not depend on or restart OpenCode server; no network calls or global hook modifications

### Tests
- Proxy fixture ok=1 go 5h=1%,7d=43%,month=64%; cc with 5h capUsd=14 and explicit 0%; assert exact subscriptions/windows/caps and timestamps; failed poll and malformed window absent with valid sibling rows as positive controls
- Codex primary 300m=20%,secondary 10080m=40%, epoch reset; fixture info=null/repeated-total event still produces quota but no additional usage row; unsupported duration skips with supported control
- Claude valid stamp session 2% and week 10%, account SECRET prefix; expect two rows at file mtime with resets_at NULL; repeat unchanged creates no row; malformed line skipped alongside valid file; 0% accepted, out-of-range rejected
- Repeat db-bytes/output privacy checks with successful quota rows from all three formats; source fixture includes SECRET in ignored windows keys, problems/error, account label
- Template structural checks assert stable checkout, sync, ten-minute cadence and restrictive mode; inspect parsed active directives, not just a comment mentioning correct path

### Executable done means
- Repeat real-host disposable sync from U1; execute GROUP BY source,subscription,window over quota and require observed 7d rows for claude,openai,opencode-go,opencode-cc; report counts, last_seen and age
- If any source has no current valid observation, mark that source check pending and arrange owner activity/source availability; never seed manual rows to manufacture success
- Owner installation is a recorded prerequisite, not an implementer PASS; U1+U2 ready plus owner timer activation starts measurement, not the eventual completed-baseline claim

## U3 — D6 daily/interval rollup, TSV and JSON
Surfaces: scripts/usage_ledger.py; tests/test_usage_ledger.py
Budget: approximately 150 implementation + 200 test lines

### CLI and output schema
- rollup --from YYYY-MM-DD --to YYYY-MM-DD [--config PATH] [--json]; both dates required, inclusive local days, Europe/London fixed and stated; invalid/reversed dates exit 2 before creating/migrating DB; report/check semantics unaffected
- Interpret [local midnight FROM, local midnight day-after TO) with zoneinfo, including 23h/25h days; never use startswith(date) for rollup; no --md,seat filter,weekly mode or new threshold flags
- One JSON document schema_version=2,timezone,from,to,days,period,coverage; days contains every requested date; period aggregates exactly the selected interval, called a baseline week only for seven local dates
- Per day/period subscriptions list includes claude,openai,opencode-go,opencode-cc,google-api,deepseek,antigravity,typesafe plus any explicitly manual subscription; known absent groups have totals=null/status=no_rows, not fabricated zero provider use
- Storage google V2 rows map to report label google-api; legacy manual subscription=google,kind=antigravity maps to antigravity; leave other ambiguous manual google rows separately labeled, not silently rewrite history
- totals fields calls,input,output,cache_read,cache_write,cost_usd; costs sum observed values but NULL if none, with cost_observed_calls to expose partial coverage; preserve observed zero; tiers list same fields grouped by explicit/config tier or unattributed; no seat split
- Quota per subscription/window: sample_count,max_used_pct,observed_increase_pct,reset_peaks; missing samples => count=0, percentages NULL; observed zero sample => count>0,max=0
- Account-wide quota remains subscription-only, NEVER attached fractionally to tiers or summed across seats; daily max of one shared account, not sum of session stamps
- observed_increase_pct is a sampled LOWER BOUND, never labeled actual daily consumption: sum max(0,current-previous) only within exact matching non-NULL resets_at, including nearest preceding sample before interval/day as anchor; first observation without comparable anchor contributes unknown, not its full value
- Unknown-reset samples (Claude) cannot produce increases; no comparable deltas => NULL; comparable equal readings => numeric 0; expose comparable_delta_count
- No bridging different resets; reset_peaks contains reset identity and highest observed 7d percentage for that reset among selected samples; label incomplete groups/observed peak, never claim true pre-reset peak without observation
- coverage list: source,status,last_attempt,last_seen,rejected and missing quota/usage capabilities; all times UTC; no source paths/session IDs/project paths/raw agent labels; source last_seen is freshness, not evidence of continuous capture
- Stable TSV with header and row_type usage|quota|coverage; union columns for date,subscription,tier,calls,input,output,cache_read,cache_write,cost_usd,cost_observed_calls,window,sample_count,max_used_pct,observed_increase_pct,comparable_delta_count,source,status,last_seen; NULL printed unknown, observed zero printed 0
- Limits: API cost-only with unknown budget until owner approval; Antigravity/Jev calls and ceiling unknown; historical Claude pseudo-windows remain legacy report proxies, not provider quotas

### Exact fixtures/expected checks
- Day A go usage two rows (10,4,3,2,cost NULL) and (5,6,1,0,cost NULL) => calls=2,input=15,output=10,cache_read=4,cache_write=2,cost=NULL; tiers separately sum to same totals
- Google API cost 0.25 and 0 => cost=0.25,observed_calls=2; adjacent missing-cost row => unchanged observed sum with observed_calls=2 of 3; manual google Antigravity calls=3 stays a distinct report subscription
- Quota anchor before A: reset R used=10; A samples R=20,R=18,R=25 => max=25,count=3,increase=17,comparable_delta_count=3; B first new reset R2=3 => increase=NULL until R2=8 gives increase=5; no artificial 25-to-3 bridge
- Day with explicit quota 0 => count=1,max=0 versus adjacent no-sample day => count=0,max=NULL; if no matching anchor, zero sample does not magically establish consumed=0
- All days and period totals golden JSON using exact fields, NULL handling and deterministic sort; cross-reset observed peaks R=25,R2=8; Claude reset/increase NULL while daily max remains measured
- London DST boundary fixture and UTC-midnight neighbor prove correct day inclusion, positive in-range and explicit out-of-range control; invalid date/range leaves existing DB bytes unchanged
- Redaction control expected numeric rollup and coverage rows present while full fixture path,session ID,SECRET absent from TSV/JSON and ledger bytes; existing report/check regression output pinned

### Executable done means
- Against the disposable DB populated from real sources, EXECUTE rollup --from "$FROM" --to "$TO" --json and TSV for a retrospective seven-day interval; parse JSON, assert schema_version=2, exactly seven days and tier sums equal subscription totals
- Independently query real proxy usage_polls with mode=ro and scalar JSON projection for ONE known backend/window/day; compare numeric max and an exact recorded sample to ledger/rollup, not two views of the same ledger
- Inspect coverage/freshness and explain absent historical Claude samples; retrospective output validates pipeline but does NOT substitute for a live Claude-sampled week

## U4 — one-week procedure, drift fixes and owner-readable evidence
Surfaces: docs/brainstorms/usage-ledger-design.md; docs/specs/multi-tier-orchestration-criteria.md; docs/specs/multi-tier-orchestration.md; docs/TODO.md; scripts/usage-ledger.example.json note only; tests/test_usage_ledger.py documentation contract checks
Budget: approximately 210 docs + 70 tests lines; no new renderer code

### Required documentation changes
- S9 requirement/verification: representative one-week per-subscription feasibility and weekday spread; align S3/S4 verification wording so they no longer promise contradictory one-day baseline artifacts
- Main spec section 10 representative day and stale V1/OAuth metering claims, section 12 item 3 one-day; Q120 description and nearby current Track A scope bullet; brainstorm sections 1/2/3/4/5/6/7 including stage semantics, quota observability, OAuth coverage and baseline-duration choices
- Example config ONLY _note: one-week baseline; thresholds/numbers/units unchanged and still placeholders
- Update actual T1 tracker locator after confirming it; if unavailable, say so to Tier 2, do not invent a tracker or mark baseline done
- Procedure parameters FROM/TO are dates, TO inclusive; require exactly seven consecutive local dates for baseline; Monday-Sunday recommended only, not hard-coded dates or an enforced product constraint
- Preconditions merged U1/U2, owner-active timer and selected representative week; U3 can land during sampling; capture timer activation/revision, source freshness, missing intervals and owner manual records with explicit timestamps
- Produce docs/usage/baseline-<FROM>.json from rollup plus a HAND-WRITTEN .md summary; renderer unnecessary; include weekday totals, tier attribution/unattributed, reset-window maxima, sampled-increase caveat, source ages/sample gaps, measured API spend, unknown ceilings and owner-review status
- Counts and sanitized metadata only; omit full paths, session/account identifiers and raw source text; repo basenames only if genuinely needed; never commit ledger/cursor DB or raw TSV containing identifiers
- Owner reviews evidence and approves any thresholds in daily review; no threshold calibration or Q103/Q112 implementation in this change; real live baseline artifacts are a later commit after the week, not generated fake fixtures now

### Tests and executable done means
- Structural contract test checks active target S9/section-12/Q120/brainstorm procedure now say one week with selected parameters and owner threshold authority; positive one-week text checks accompany absence checks for obsolete one-day requirements; preserve historical quotations
- JSON config before/after equality excluding _note proves no limit changed
- Implementer runs prescribed rollup against the SAME real-source disposable ledger, prepares retrospective draft JSON/Markdown outside repository, and executes a privacy check with positive leak-detection control: an injected-secret copy MUST fail, clean positive numeric output MUST pass; check known HOME prefix, source paths, account/session labels, and content canary, not a blind grep with empty files
- Record review of actual seven-day date count, numeric totals, gaps and weekday coverage; draft is marked retrospective and not a completed live baseline
- Owner can follow procedure and installs timer themselves; after selected week, rerun both rollup formats and produce privacy-reviewed artifacts; any missing subscription measurement gets explicit not-measurable/coverage explanation and confidence, not invented zeros

## Corrections and deliberate cuts
- KEEP cost_usd: direct API google/deepseek have no quota percentage, so measured spend is essential D6 feasibility evidence; no pricing engine, reasoning pricing or proxy pool-share arithmetic
- CUT reasoning metric/column: unnecessary for subscription feasibility and risks counting already-included output again
- KEEP agent metadata for corrected proxy semantics and configurable tier attribution; CUT seat analytics/split until Q103/Q112 actually needs it
- CUT --md renderer; hand-written reviewed summary over schema-versioned JSON sufficient
- KEEP Claude stamp sampling: otherwise the live-week requirement loses its only accepted automatic Claude percentage source; no global hook modification
- REJECT creation watermark plus six-hour overlap as sufficient by itself: V2 pending rows update in place after long runs; pending-ID retry and explicit --since repair required
- REJECT INSERT OR REPLACE as proof of new-row counts, freshness or cursor correctness; it supplies only key idempotence
- REJECT inferred exact resets from rounded statusline countdowns, percentages summed across sessions, and last-row-seen labeled continuous coverage
- REJECT dropping all incrementality for routine whole-source rereads of the 9.7GB DB; bounded indexed scans retained, no host source index changes
- REJECT conflating manual Antigravity google rows with direct google API; keep history unchanged, distinguish in new rollup
- No parser split triggered by arbitrary file length, automatic Antigravity discovery, Orca join, account/seat multi-tenancy, spending caps or new threshold enforcement

## Handoff status
- Specification complete; implementation and every listed executable acceptance check NOT RUN in this read-only dispatch
- Schema facts for V2 and usage_polls supplied by Tier 2 via blocking ask; missing optional V2 directory schema is not guessed and attribution may remain unknown
- Risk for implementation: item 1 persisted schema/migration; item 3 shared legacy ingest/report behavior; item 5 user-unit templates; privacy allow-list boundary independently verified before delivery

