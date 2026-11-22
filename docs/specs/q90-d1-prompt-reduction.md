
# Q90-D1 — gentle-orchestrator prompt reduction

Status: implementation specification, not implementation approval or review consent.
Destination: `docs/specs/q90-d1-prompt-reduction.md`.
Authority: the Tier 2 plan as amended by A1–A14; amendments prevail (`specs-staging/q90-d1-opus-check.md:5-10,111-177`).

## Goal

Reduce the assembled always-on prompt to **at most 45,000 Unicode characters**, with 30,000 a stretch, without losing rules; make subsequent one-rule changes line-granular and demonstrate native budget compliance rather than relying on assessment alone (`specs-staging/q90-d1-opus-check.md:113-126,160-171`).

Use the existing base/overlay assembler; change storage to the exact literal `{file:./prompts/gentle-orchestrator/assembled.md}` only after U0 proves runtime resolution (`specs-staging/q90-d1-tier2-plan.md:54-61`; `specs-staging/q90-d1-opus-check.md:131-138`). Order: **U0 → U1a → U1b → U2 → U3 → U4 → T**; U0 failure stops implementation pending an owner-agreed re-plan, not Lever A under repeated exceptions (`specs-staging/q90-d1-opus-check.md:116-126`).

## Invariants

1. Always-on: Read-only Boundary; Always-Delegate and Triggers; Technical-Lead; Project Registration; Route Loading with `skill({name:"workflow-route"})`; ODD core and exactly one canonical coordinator rule; `pm-unit-brief/v1` and `docs/specs/pm-handoff.md`; Fixed Host Tools; Safety; Magic Context headings; **Daily Review Pre-Approval and the complete CONSENT_* paragraph**; the core Lossless Blocking Prompts relay, representability, fallback and stop rules (`specs-staging/q90-d1-opus-check.md:43-53,144-154`; `global-config/prompts/gentle-orchestrator/base.md:49-56`; `global-config/prompts/gentle-orchestrator/overlay.md:249-253`).
2. Consent belongs to the owner: a refusal or uncovered consent envelope stops and reports to Tier 2; no answering, granting, recording, acknowledging consent, balance checks, automatic re-arm or RDD toggling; ordinary approved-review acknowledgement is distinct; review success never authorizes host apply, commit or final sign-off (`global-config/prompts/gentle-orchestrator/overlay.md:251-253`).
3. Every externalized procedure leaves a 1–3-line fail-closed trigger: “Before <event> load <skill>; if it cannot be loaded, do not <act>, STOP and report to Tier 2.” Across these stubs retain: no GitHub operation without consent plus final privacy scan; never synthesize decline; never `review capture-result --input`, `recover` or transport substitution; never toggle RDD; unchanged `provider_task.prompt`, foreground only (`specs-staging/q90-d1-opus-check.md:147-154`).
4. No new routing-guard enforcement, no new SDD/V1-only dependency, no third copy of review procedure; preserve current permissions and provider-owned review transport (`specs-staging/q90-d1-opus-check.md:69-73,139-159`; `specs-staging/q90-d1-tier2-plan.md:90-94`).
5. U1a is behavior-neutral and inline; U1b changes representation only: resolved UTF-8 bytes and CURRENT_PROMPT_SHA256 remain unchanged (`specs-staging/q90-d1-opus-check.md:118-126`). U2–U4 may change this digest only alongside reviewed source, generated output and ledger updates (`specs-staging/q90-d1-opus-check.md:160-176`).
6. U2–U4 account for **every removed sentence**, diff-derived, including “Do not”, “only” and “refuse”, not just keyword-extracted ledger rows; use existing `moved` with `skill:<name>#<heading>`, verify destination text, zero unclassified rows and no rule loss (`specs-staging/q90-d1-opus-check.md:80-82,160-168`; `global-config/prompts/gentle-orchestrator/normative-ledger.md:3-8`).
7. Preserve upstream base and vendored sources; remove their sections only through sha-declared overlay remove blocks; record upstream re-sync duty for every forked skill on each gentle-ai update (`specs-staging/q90-d1-opus-check.md:172-176`; `global-config/prompts/gentle-orchestrator/assemble-orchestrator-prompt.py:8-20,166-175,272-282`).

## Shared implementation and test contract

**Resolvers.** Exactly one Python test helper at `tests/orchestrator_prompt.py`, one embedded Python resolver in `verify/20-helpers.sh`, and one JavaScript resolver in `verify/checkers/check-runtime-agents.cjs`; route all production-content readers through them, including helper functions and extracted-JavaScript test harnesses, not just top-level digest checks (`specs-staging/q90-d1-opus-check.md:23-36,118-130`; `verify/checkers/check-runtime-agents.cjs:1461-1462,2285-2298`).

U1a permits inline or the one canonical include; U1b switches deployed/source validation to include-required. The final validator rejects non-string/empty values, inline overwrite, prefix/suffix around an include, alternate include targets, absolute/traversing paths including lexical `..`, missing/unreadable targets, resolved escapes (including symlinks), and bytes unequal to assembler output; never fallback to empty text or live V1 content. Resolve relative to the actual config root, not cwd; validate source and deployed roots separately against trusted assembly. Compare bytes before decoding/normalization; never strip whitespace or normalize newlines (`specs-staging/q90-d1-opus-check.md:127-138,172-176`). Keep synthetic invalid-contract tests able to test their intended clause rather than failing every fixture at the earlier representation gate (`tests/test_pm_layer_prompts.py:438-468`; `tests/test_review_pipeline_permissions.py:296-299`).

**RED → GREEN.** Before each behavior change, implementer records a failing deterministic test against that unit's baseline, then the same test passing after implementation; run focused tests and applicable suite. U0/T are evidence probes with deliberate broken-fixture controls, not fabricated RED/GREEN source changes (`WORKFLOW.md:78`; `specs-staging/q90-d1-opus-check.md:127-138,155-171`).

**Non-vacuity.** Every negative/absence assertion first proves the consumer resolved a nonempty prompt containing boundary and consent markers. Plant the forbidden fragment in that resolved consumer or exact destination file and prove the intended checker fails; assert the mutation actually changed bytes and the expected rule-specific failure occurred. Missing targets/includes must produce resolution failure, never a clean “fragment absent”. Repeat independently for every forbidden needle, retired fragment, missing-load event, zero-unclassified assertion and removed upstream section; do not count a generic broken-assembly error as proof of a phrase detector. Test absence of an event with a matching synthetic event as positive control (`specs-staging/q90-d1-opus-check.md:29-39,127-130`; `tests/test_pm_layer_prompts.py:438-468`; `tests/test_review_pipeline_permissions.js:188-190`).

**Bounds.** Forecasts below are authored additions plus deletions, including test, needle, manifest, pin and tracking changes; generated assembled output is listed separately, never hidden from native admission. Before commit record actual authored lines, raw patch bytes and generated paths. About 400 authored lines is the per-unit planning ceiling, not a reason to omit tests; oversize indivisible work needs the repository's recorded review-size exception and owner decision, not silent budget inflation (`WORKFLOW.md:94-98`; `specs-staging/q90-d1-opus-check.md:88-96,169-171`).

## Units and exact edit surfaces

Paths listed here are the only implementation surfaces for each unit; all are repository-relative. Proposed new paths are identified explicitly. Coordinator-owned tracking surfaces for each unit: `docs/TODO.md`, `odd/tasks/q90-d1-prompt-reduction.md` (new), `ROUTER-LOG.md`; final spec landing: `docs/specs/q90-d1-prompt-reduction.md` (new). These records do not authorize source mutation or owner-only delivery steps (`WORKFLOW.md:78,94-98`; `specs-staging/q90-d1-tier2-plan.md:63-94`). This read-only specification delivery creates none of them.

### U0 — prove include behavior and binding budget

**Source edit surfaces:** none; coordinator records only the tracking evidence above.
**Forecast:** 20–40 authored tracking lines; zero code lines.
**Prerequisites:** separately authorized runtime probe and destination/config session; no ambient credential reuse or live configuration mutation.

- On a throwaway V2 derived root, capture runtime agent dump of gentle-orchestrator and assembler output; compare exact byte length and SHA-256, including quotes, backslashes and newlines; no inference from parsed config or a successful launch. Deliberately alter one fixture byte to prove mismatch detection; remove the include target to prove marker/equality failure (`specs-staging/q90-d1-opus-check.md:131-138`).
- Record per-file realized patch lines/UTF-8 bytes, with caps 1,500 lines and 46,080 bytes, and total serialized review input against 200 KiB; identify which binds. Prove a one-rule candidate via authorized native preflight/START admission or measured actual serialized input, **not assessment**, not just a sum of source-file bytes. If serialized envelope evidence is unavailable, record budget proof unavailable and stop that acceptance path (`specs-staging/q90-d1-opus-check.md:14-22,113-115`; `WORKFLOW.md:94`).
- Owner/Tier 2 records V1 retirement for this orchestrator or continued V1 support; no assumed retirement. Continued support selects the V1 mirror/check branch below (`specs-staging/q90-d1-opus-check.md:135-138`).
- An uncovered consent envelope/prompt stops the probe and reports to Tier 2; this spec grants no consent (`global-config/prompts/gentle-orchestrator/overlay.md:251-253`).

**Acceptance:** byte-equality evidence, broken-fixture evidence, V1 decision and valid budget evidence recorded; failure means no U1a.
**Risk: item 3** — shared prompt/runtime contract; read-only probes do not authorize deployment.

### U1a — migrate readers before changing representation

**Exact edit surfaces:**
- `tests/orchestrator_prompt.py` (new); `tests/test_orchestrator_prompt_resolution.py` (new).
- `tests/test_orchestrator_prompt_source.py`, `tests/test_tiny_fix_route.py`, `tests/test_pm_layer_prompts.py`, `tests/test_pm_handoff_spec.py`, `tests/test_q108_daily_review_consent.py`, `tests/test_review_pipeline_permissions.py`, `tests/test_review_pipeline_permissions.js`.
- `verify/20-helpers.sh`, `verify/checkers/check-runtime-agents.cjs`, `verify/59-section-8-9-config-runtime.sh` (only if needed to pass explicit config-root context).
- `verify-workflow.sh` and `global-config/plugins/workflow-health-check.ts` (generated manifest/pin changes only).
- No `opencode.json`, prompt-source or derive behavior change in this unit.

Reader inventory is anchored in `specs-staging/q90-d1-opus-check.md:23-36`; additional PM handoff reader must be inventoried before dispatch, not silently omitted. Existing JavaScript assertions mutate orchestrator.prompt directly and must receive resolved text (`tests/test_review_pipeline_permissions.js:188-190`).

**Forecast:** 330–390 authored lines including controls and manifest.
**RED:** helper/reader tests with valid include fixtures fail on baseline; existing inline fixture passes. Add parity cases across all three resolvers: canonical inline/include; changed cwd; missing, empty, non-string, malformed/extra text, traversal, symlink escape, stale file and assembler failure; final include-required policy rejects inline while migration policy accepts it (`specs-staging/q90-d1-opus-check.md:118-130`).
**GREEN:** all content consumers use resolved text; equality/digest/host clauses/brief pointers/consent checks still run on inline production config; mutation detectors operate after resolution, proving their intended failures.
**Acceptance:** existing inline output and digest unchanged; no reader receives a bare include for a content assertion; source-site inventory and mutation results attached. Manifest steps below mandatory.
**Risk: items 2 and 3** — fail-closed boundary/consent checks and shared reader contract.

### U1b — generate file and activate strict include

**Exact edit surfaces:**
- `global-config/prompts/gentle-orchestrator/assemble-orchestrator-prompt.py`.
- `global-config/prompts/gentle-orchestrator/assembled.md` (new generated file).
- `global-config/opencode.json` (only gentle-orchestrator.prompt).
- `tests/orchestrator_prompt.py`, `tests/test_orchestrator_prompt_resolution.py`, `tests/test_orchestrator_prompt_source.py`, `tests/test_derive_v2_config.py`.
- `verify/20-helpers.sh`, `verify/checkers/check-runtime-agents.cjs` (include-required and deployed markers).
- `verify/31-recover-skills-agents.sh` (V1 include-file recovery if V1 retained).
- `verify-workflow.sh`, `global-config/plugins/workflow-health-check.ts` (manifest/pin only).

**Forecast:** 220–340 authored lines; generated file about 431 lines/67.6K bytes before cuts, separately declared; one large inline JSON deletion. U1b requires the **one explicit owner exception**, never implied by this spec (`specs-staging/q90-d1-opus-check.md:118-126`).

Add mutually exclusive `--write` and `--check` assembler modes for the canonical assembled file; default stdout remains byte-identical, `--check` is read-only/nonzero on missing or drift, and failed assembly never replaces a valid output. Update CLI help and obsolete include-status documentation; preserve base/overlay behavior (`global-config/prompts/gentle-orchestrator/assemble-orchestrator-prompt.py:300-327`; `specs-staging/q90-d1-opus-check.md:122-130`).

**RED:** stale/missing output fails check; write/check roundtrip, unchanged default stdout and strict config overwrite tests fail before implementation. Plant Unicode/quote/backslash/newline changes and prove byte mismatch; mutate unrelated config field and prove nonprompt pin catches it.
**GREEN/acceptance:** literal include exact; generated bytes equal pre-U1b assembler bytes; CURRENT_PROMPT_SHA256 unchanged; nonprompt digest recomputed and verified as described under amendment concern below. No new derive copying implementation: existing COPY_DIRS/build already copies prompts and skills; fixture derivation must prove canonical target present and drift reported for modified/missing file (`scripts/derive-v2-config.py:35,430-437,445-459`). Reject missing canonical source even if live V1 fallback has a file; the verifier must gate deployment because generic derive currently permits that fallback (`scripts/derive-v2-config.py:166-182`).
If V1 retained: recover only reviewed prompt files with backup and unsafe-path refusal, validate effective prompt markers; fixture overwrite/missing/symlink cases prove repair/refusal. V2 never self-heals drift: report and require reviewed derive --apply plus owner restart (`specs-staging/q90-d1-opus-check.md:135-138,175-176`; `scripts/derive-v2-config.py:445-459`).
**Risk: items 2, 3 and 5** — new effective-prompt file, include contract and deployment/recovery behavior.

### U2 — externalize only orchestrator-specific review procedure

**Exact edit surfaces:**
- `global-config/skills/orchestrator-native-review/SKILL.md` (new).
- `global-config/prompts/gentle-orchestrator/overlay.md`, `global-config/prompts/gentle-orchestrator/normative-ledger.md`, `global-config/prompts/gentle-orchestrator/assembled.md` (generated).
- `global-config/skills/workflow-odd-secure/references/odd-and-review.md` (only replace duplicated procedure with an explicit reference if semantic inventory proves necessary).
- `verify/checkers/check-runtime-agents.cjs`, `verify/58-section-7-recipe.sh`, `verify/checkers/check-prompt-references.py`, `verify/31-recover-skills-agents.sh`.
- `tests/test_orchestrator_prompt_source.py`, `tests/test_orchestrator_prompt_resolution.py`, `tests/test_q108_daily_review_consent.py`, `tests/test_review_pipeline_permissions.py`, `tests/test_review_pipeline_permissions.js`, `tests/test_prompt_references.py`, `tests/test_derive_v2_config.py`.
- `verify-workflow.sh`, `global-config/plugins/workflow-health-check.ts` (manifest/pin only).

**Forecast:** 300–390 authored lines; generated file diff separate.
**Before writing:** sentence-level semantic comparison against WORKFLOW.md and odd-and-review.md; inventory destination for each review sentence. Existing reference already owns native relay/4R details, including foreground unchanged provider tasks; do not fork them (`specs-staging/q90-d1-opus-check.md:55-60,139-143`; `global-config/skills/workflow-odd-secure/references/odd-and-review.md:69-80`).
**RED:** destination, moved-row, stub and always-on coverage tests fail before move; remove each retained boundary/consent marker independently to prove checks fail. For procedure absence checks plant removed text back into resolved prompt; for destination checks delete its sentence in the skill/reference and prove failure.
**GREEN:** move route-independent orchestrator review procedure and answer-validation detail only; preserve core lossless relay and entire Daily Review/CONSENT_* unchanged. Add fail-closed stub with all relevant hard prohibitions. Move REQUIRED_IDS/SIGNATURES ownership and verifier needles in this commit, not by dropping assertions. Required-skills and V1 recovery manifest include new skill; fixture missing/tampered skill is reported/recovered and derive drift includes it (`specs-staging/q90-d1-opus-check.md:144-162,169-176`).
**Acceptance:** every moved sentence resolves to its destination; no third copy; consent checks still target always-on resolved prompt; permission tree unchanged; manifest/pin and focused suites pass.
**Risk: items 2 and 3** — consent, review transport and shared prompt contract.

### U3 — externalize defect handoff; relocate only already-duplicated advisory budget

**Exact edit surfaces:**
- `global-config/skills/orchestrator-defect-handoff/SKILL.md` (new).
- `global-config/prompts/gentle-orchestrator/overlay.md`, `global-config/prompts/gentle-orchestrator/normative-ledger.md`, `global-config/prompts/gentle-orchestrator/assembled.md` (generated).
- `verify/checkers/check-runtime-agents.cjs`, `verify/58-section-7-recipe.sh`, `verify/checkers/check-prompt-references.py`, `verify/31-recover-skills-agents.sh`.
- `tests/test_orchestrator_prompt_source.py`, `tests/test_orchestrator_prompt_resolution.py`, `tests/test_prompt_references.py`, `tests/test_derive_v2_config.py`, `tests/test_q108_daily_review_consent.py`.
- `verify-workflow.sh`, `global-config/plugins/workflow-health-check.ts` (manifest/pin only).
- Existing PM/Planner prompts and pm-handoff skill are **read-only destinations in this unit**, not authorized new policy edits.

**Forecast:** 270–390 authored lines; generated diff separate.
**RED:** defect-skill text, destination row and stub tests fail before move; mutate consent/privacy/exact-decline prohibitions to prove detection. Ledger coverage tests must detect an intentionally unclassified removed sentence lacking MUST/NEVER/ALWAYS.
**GREEN:** move Provider Defect Handoff verbatim with upstream origin/re-sync note; remove upstream section via hash-bound overlay remove, not base edit. Preserve provenance classification, explicit owner reporting choice, privacy scan before first GitHub operation and exact captured decline semantics (`global-config/prompts/gentle-orchestrator/base.md:58-64`; `specs-staging/q90-d1-opus-check.md:147-154,172-176`).
Move Finite-budget/fix-cycle text only after proving **verbatim existing** PM/Planner/pm-handoff destination; otherwise leave it always-on and report the unresolved reduction. Retarget ADVISORY_BUDGET_TERMS and cycle-gate tests to that exact consumer, never joined prompts; keep orchestrator post-code → commit → assess order, advice-as-evidence, external-lane and structured test-request bullets (`specs-staging/q90-d1-opus-check.md:62-67,165-168`).
**Acceptance:** new skill deployed/self-healed/drift-checked; every removed sentence accounted for; destination and forbidden-residue mutation controls pass; needles and pins move together; no new actual GitHub operation is part of testing.
**Risk: items 2 and 3** — privacy, GitHub mutation consent and exact provider continuation.

### U4 — deduplicate without weakening policy; meet hard target

**Exact edit surfaces:**
- `global-config/prompts/gentle-orchestrator/overlay.md`, `global-config/prompts/gentle-orchestrator/normative-ledger.md`, `global-config/prompts/gentle-orchestrator/assembled.md` (generated).
- `tests/test_orchestrator_prompt_source.py`, `tests/test_orchestrator_prompt_resolution.py`.
- `verify/checkers/check-runtime-agents.cjs`, `verify/58-section-7-recipe.sh` (only ownership retargeting for actually moved needles).
- `verify-workflow.sh`, `global-config/plugins/workflow-health-check.ts` (manifest/pin only).

**Forecast:** 180–300 authored lines; generated diff separate.
**RED:** explicit 45,000-character assertion, complete deletion-ledger coverage and invariant tests; over-limit fixture must fail at 45,001 and pass at 45,000. If size already passes, record no meaningful size RED rather than claiming one; ledger mutation tests still require observed RED.
**GREEN:** remove only proven duplicate restatements in Cost/Context Balance, Work Routing Ladder and Delegation Rules; hash-bound overlay operations for base sections; retain canonical force, exceptions and triggering conditions. Every removed sentence maps to retained equivalent or explicit authorized classification/reason; `moved` rows require exact destination text. No size-driven rule deletion (`specs-staging/q90-d1-tier2-plan.md:76-77`; `specs-staging/q90-d1-opus-check.md:160-174`).
**Acceptance:** resolved character count ≤45,000; UTF-8 byte count/hash also recorded; zero unclassified removed sentences; invariant controls catch each rule loss. Measure one-rule follow-up realized per-file patch and total serialized budget as U0 specifies, without committing the throwaway edit or treating assessment as admission (`specs-staging/q90-d1-opus-check.md:113-115,163-164`).
**Risk: items 2 and 3** — deduplication of always-on shared control rules.

### T — runtime trial and deployment completion

**Exact edit surfaces:** `verify/61-section-10-behavioural.sh`, `tests/test_orchestrator_prompt_resolution.py`, `verify-workflow.sh`, `global-config/plugins/workflow-health-check.ts` (manifest/pin only), plus coordinator tracking surfaces.
**Forecast:** 100–200 authored lines.
**RED:** event-validator fixtures reject missing workflow-route, missing required external skill-load, action-before-load and forbidden mutation; positive controls insert matching events and forbidden actions to prove each absence detector works. Follow existing ODD_ROUTER_SKILL event-probe model (`specs-staging/q90-d1-opus-check.md:155-159`).
**Live evidence:** authorized OpenCode 2 task performs workflow-route → PM handoff → applicable native review path; observe actual event stream, not self-reported loading. Exercise both externalized procedures with bounded synthetic envelopes: loaded skill before action; unavailable skill stops/reports with no downstream action; no real GitHub mutation or synthetic decline. Confirm unchanged provider task prompt and foreground relay for an available authorized native lane (`specs-staging/q90-d1-tier2-plan.md:78`; `specs-staging/q90-d1-opus-check.md:147-159`).
**Availability gate:** existing reference explicitly says V2 native review unavailable/fail-closed; do not claim this spec fixes it. If still unavailable, record T incomplete/blocked with exact refusal and required owner decision; a stop proves safety but not successful end-to-end review (`global-config/skills/workflow-odd-secure/references/odd-and-review.md:69`).
**Completion:** reviewed source → authorized V2 derive --apply → owner restart → deployed verifier and runtime marker/hash checks; V1 retained branch separately mirror/checks. No direct live edits or worker restart (`specs-staging/q90-d1-tier2-plan.md:90-94`; `specs-staging/q90-d1-opus-check.md:135-138,175-176`).
**Risk: items 2, 3 and 5** — runtime authority boundaries, review contract and activation.

## Verification and manifest sequence

For every unit, implementer records commands, exit status, intended mutation failure and artifact hashes; this spec author ran **no tests/builds/probes** and made **no file changes**.

1. Run relevant named tests RED, then GREEN; full Python suite at unit closure: `python3 -m unittest discover -s tests`. Focus on `tests.test_orchestrator_prompt_source`, `tests.test_orchestrator_prompt_resolution`, `tests.test_tiny_fix_route`, `tests.test_pm_layer_prompts`, `tests.test_pm_handoff_spec`, `tests.test_q108_daily_review_consent`, `tests.test_review_pipeline_permissions`, `tests.test_prompt_references` and `tests.test_derive_v2_config`; run JavaScript permission checks with the existing authorized runner. Keep scratch roots outside the checkout; do not run the mutating real-home verifier as a “unit test” (`specs-staging/q90-d1-opus-check.md:23-36,127-138,169-171`).
2. After U1b and every later prompt move: assembler `--write`, then `--check`; update CURRENT_PROMPT_SHA256 only for actual U2–U4 content changes; verify nonprompt hash unchanged; run source/destination/ledger and strict resolver controls (`specs-staging/q90-d1-opus-check.md:122-130,160-171`).
3. For any verify/ edit: `python3 scripts/verifier_manifest.py update` → `python3 scripts/verifier_manifest.py check`; include manifest plus health plugin digest in that unit and count their authored lines. Do not hand-edit digests (`scripts/verifier_manifest.py:2-8,61-80`).
4. Execute changed verifier shell/checker paths on fixtures, not just lint/parse. Resolve source and deployed prompts, and require boundary plus consent markers. V2 currently skips the broad V1 runtime agent checker, so the deployed marker/hash test must execute through the shared helper and not live only in that skipped branch (`verify/20-helpers.sh:12-59`; `verify/59-section-8-9-config-runtime.sh:173-175`; `specs-staging/q90-d1-opus-check.md:137-138`).
5. Run routing-guard regression suite using an isolated throwaway HOME and unchanged guard; authorized plugin-load verifier checks after manifest update; no new guard code. Deployment/runtime checks are separate, explicitly authorized operations (`specs-staging/q90-d1-tier2-plan.md:26-28`; `specs-staging/q90-d1-opus-check.md:155-159`).
6. Per work-unit committed candidate, assess with last reviewed boundary and --committed-only; native review remains on in-OpenCode asi-review lanes and owner consent applies. An exception is not consent. Preserve refused/unavailable results and stop uncovered consent; do not review the whole accumulated branch or substitute Codex for native lanes (`WORKFLOW.md:94-98`; `global-config/skills/workflow-odd-secure/references/odd-and-review.md:69-80`; `global-config/prompts/gentle-orchestrator/overlay.md:251-253`).

## Amendment concern and explicit interpretations

**A3 technical correction requiring Tier 2 acknowledgement:** A3 requests NONPROMPT_CONFIG_SHA256 re-pinning in U1b, but its implementation explicitly deletes gentle-orchestrator.prompt before hashing. Changing only that field cannot change the digest (`specs-staging/q90-d1-opus-check.md:122-124`; `tests/test_orchestrator_prompt_source.py:1056-1062`). Recompute and record it; **retain its value if unchanged**, never force a new pin to disguise unrelated edits. CURRENT_PROMPT_SHA256 also stays unchanged. No amendment is silently discarded.

**A4 phase interpretation:** migration acceptance of inline is confined to U1a; final production validation requires the exact include. Otherwise A3's inline-neutral migration and A4's inline-overwrite rejection would conflict (`specs-staging/q90-d1-opus-check.md:118-130`).

**A6 reference boundary:** distinguish orchestrator-specific and route-independent text before writing; shared native provider/4R procedure stays at its existing canonical reference, with explicit load/read links from the new skill, so Systematic does not inherit an ODD-only applicability gate (`specs-staging/q90-d1-opus-check.md:139-143`).

## SECURITY

1. **Dangling or overwritten include fails open:** strict exact-literal validation, containment, byte equality and deployed boundary/consent checks; V1 mirror or explicit retirement; missing/overwrite/escape mutations reject (`specs-staging/q90-d1-opus-check.md:101-102,127-138`).
2. **Absence checks pass on unresolved literal:** all readers resolve first; positive nonempty markers and per-needle planted forbidden text controls; missing target is an error (`specs-staging/q90-d1-opus-check.md:103,127-130`).
3. **Unloaded skill runs privileged procedure from memory:** fail-closed always-on stubs; required registry/recovery entries; observed load-before-action events; unavailable skill must stop; permissions unchanged (`specs-staging/q90-d1-opus-check.md:104-105,147-159`).
4. **Consent moved off prompt:** retain Daily Review Pre-Approval and full CONSENT_* paragraph always-on; per-consumer removal controls; no owner consent delegated to this spec or trial (`specs-staging/q90-d1-opus-check.md:106,144-146`; `global-config/prompts/gentle-orchestrator/overlay.md:251-253`).
5. **New tamper surface outside old digest:** assembled-byte equality plus reviewed destination coverage, source/deployed marker checks, V2 derive drift for file and skills, V1 backup/recovery if retained; mutate each artifact independently and detect mismatch (`specs-staging/q90-d1-opus-check.md:107-108,172-176`; `scripts/derive-v2-config.py:445-459`).
6. **Forked upstream text misses updates:** preserve vendored source/base, SHA-bound removals, origin and explicit re-sync duty per upstream-derived skill; upstream hash mutation must fail assembly until intentionally reconciled (`specs-staging/q90-d1-opus-check.md:109,172-174`; `global-config/prompts/gentle-orchestrator/assemble-orchestrator-prompt.py:272-278`).

## Key Learnings

1. The nonprompt config digest excludes the orchestrator prompt field entirely.
2. The V2 broad runtime agent checker is skipped, so deployed prompt checks need an independently executed path.
3. Existing derive copying covers prompt and skill trees but permits live V1 fallback for missing file references.
