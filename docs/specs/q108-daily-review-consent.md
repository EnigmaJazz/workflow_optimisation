# Q108 — Daily pre-approved review flow for staged work

## Authority and evidence

**Decision:** per-label morning consent with a per-label review-start budget; no repository-wide blanket.
The owner pre-approves scheduled changes; native review may run on their staged candidates throughout the day; host apply and commit require owner input.

Authority, highest first:
- Owner-approved `specs-staging/q108-judgement.md` (2026-11-21).
- `specs-staging/q108-opus-check.md`: LOCK WITH AMENDMENTS; Q1 invariants and all eight Q4 points are requirements here.
- D37 amendment of 2026-11-21 and lifecycle phase 6 in `docs/specs/multi-tier-orchestration.md:62,117-120`; Q108 and Q173 in `docs/TODO.md:2373-2376,2591-2596`.
- Tier 2 dispatch defaults, changeable by the owner: absent flag means 1; ceiling 20; mid-day top-up while active means revoke then record a fresh full N, not an increment command.
- Tier 2 clarification during this dispatch: add separate S0, “staged START consent binding”; keep S1 budget-only. Both follow Q167 and Q173; T1 waits for both.
- Tier 2 clarification corrected its initial fallback wording: failed S0 binding returns NO reservation; the post-Q173 caller emits its typed CONSENT_* refusal. S0 never restores the interactive path.
- Initial Tier 2 and Antigravity plans are context, not competing authority after the judgement.

Read-only evidence:
- Sandbox `master` at `096549b`: `review-consent.ts:11-26,94-105,225-229` defines labels, disjoint candidate records and single-shot arms; `:684-777` reload invariants; `:813-865` record/re-arm; `:926-965` synchronous reserve; `:1029-1080` terminal lookup; `:1117-1162` proof construction/record operation.
- `sdd-service.ts:486-520` resolves only approved canonical project roots and stored chain labels; `:736-850` reserves before dispatch and currently forwards caller consent without a reservation.
- `staging-chain.ts:82-88,256-259`: immutable chain label, binding returns only projectID/label; `:143,199,457-458`: stage refs use `refs/opencode-sandbox/chain/<chainID>/stage/<N>` for attempt 1 and `<N>.<M>` thereafter.
- `owner-auth.ts:124-141, ownerProofBinding`: optional candidate in the existing v3 HMAC preimage; absent optional fields must not change signed bytes.
- `types.ts:560-579`: explicit baseRef required; chainID broker-side, caller label forbidden. `role-policy.ts:183`: chainCreate is an agent mutation.
- `cli/sandboxctl:153-207,234-258,486-512`: variadic note parser, owner confirmation, list summary. Current implementation treats unrecognized tokens, including --max-reviews, as note text despite its stricter grammar comment.
- Workflow checkout at `6700b9e`; specified prompt SOURCE checkout `~/ai-workspace/workflow_optimisation-main` at `5ada176`. This is not proof of the running derived V2 configuration.
- `roles/tier-2.md` step 9 already forbids brief-as-consent; `roles/tier-5.md` flow 3 still forbids START and must change.
- Current runtime clone-aware resolver is assess/status-only (`sdd-runtime.ts:600-606`); `runReview` uses ordinary root resolution (`:889-897`). Lineage recording/capture gates also resolve ordinary projectDir (`sdd-service.ts:382,425`). These are real seams, not functionality the spec may assume exists.

### Ordering and delivery

1. Land Q167, then Q173, on the shared sandbox consent path; record their actual commits before implementation.
2. S0 and S1 are independent capabilities after those dependencies; implement/review as separate coherent units, serialized if their shared files would collide.
3. W1 can be prepared separately but must not activate the new daily flow before S0, S1 and Q173 are installed.
4. T1 is blocked on S0 + S1 + W1 deployment and required owner restarts.

Each unit below budgets fewer than 400 authored additions plus deletions, tests/docs included; generated pins are identified separately. These are estimates, not permission to omit tests: if actual scope cannot fit, return to Tier 2 for a coherent subdivision. Sandbox units use the OpenCode route and owner-protected commit/install procedure, not D40. Advice is evidence, never consent. Tier 4 supplies independent specification/security review, not a native review lens; native reviews stay on the configured in-OpenCode lanes.

All tests below are implementer obligations, NOT executed in this D1 dispatch. Observe behavior-level RED before implementation, then GREEN, including observable error/result, provider invocation count and persisted events. A missing import, empty fixture or failed setup is not RED.

## S0 — Staged START consent binding

**Surfaces (sandbox):** `broker/src/sdd-service.ts`, `broker/src/sdd-runtime.ts`, narrowly scoped identity helpers in `broker/src/review-clone.ts` / `broker/src/staging-chain.ts`, stage audit fields in `broker/src/review-consent.ts`; `broker/tests/review-consent.test.ts`, `broker/tests/sdd-runtime.test.ts`, `broker/tests/review-clone.test.ts`, narrowly affected lineage tests; `docs/config-manifest-host-tools.md`.
**Budget:** about 155 implementation + 195 tests + 25 documentation = 375 authored lines.
**Risk:** items 2 and 3: clone/root security guard and review/consent contract. Separate Tier 4 review with SECURITY required before owner commit/install.

### Contract

- Accept a staged START only through the configured broker-owned review-clone identity, reconstructed using the existing `reviewClonePathFor(stateDir, projectID, chainID, N, M)` rules.
- Prefix-committed means an input inside, aliasing or purporting to be inside that namespace either validates as that exact canonical clone or fails; it never falls back to ordinary approved-root resolution. Preserve traversal, symlink/canonical spelling and containment checks. Do not register the clone as a general project or broaden sandbox read roots.
- Resolve the backing project through the trusted project configuration and the stored chain. Clone project and clone chain must agree with that binding and the request chainID. Read the label only from the chain; never from an agent-provided label or arbitrary path basename.
- Resolve the exact pinned stage attempt and result commit from broker staging state/refs. Require a completed reviewable staged candidate and verify that the clone represents that result, not host HEAD or a different attempt. Reuse the existing stage/clone mechanisms; no “latest stage” guess.
- Add broker-derived reservation audit identity: stage number N, attempt M, full stage ref and full result commit SHA. Echo this immutable identity on the terminal CONSUMED event (and CONSUME_FAILED for diagnosability), alongside existing projectID, label, chainID, arm and timestamp. Existing audit events without stage metadata remain readable; never fabricate metadata for old events.
- Keep stage identity frozen in the reservation; a later correction/new attempt does not rewrite an earlier spend. No new caller-settable audit stageRef/commit bypass.
- Complete clone/stage resolution before the synchronous consent reserve section. S1's budget check, slot assignment and durable write remain await-free and use fresh store state.
- A failed binding supplies no reservation; post-Q173 emits the existing typed CONSENT_* refusal before provider START. Missing/unlabelled, foreign or malformed identities must not revive an interactive prompt. Store corruption/unwritable state remains fail-closed, not “no consent”.
- Preserve explicit baseRef and Q168 checks, plus the installed Q167 provenance behavior and its documented residual. Do not claim the stage audit fields solve provider commit-freeze guarantees.
- Enable only the review lifecycle access necessary to finish this same clone-bound review. Reuse the verified clone identity for START, bound STATUS/capture and lineage-owner lookup/recording; do not globally replace ordinary project authorization or admit unrelated operations into clones. Keep owning session, lineage and expected-revision checks intact. An accepted START followed by an unresolvable ownership record is not success.
- Ordinary project/direct review behavior remains unchanged except Q173's already-authorized refusal semantics. No consumption is refunded after an actual reservation.

### Exact behavior tests

S0.1 Positive integration: create a real staged result and derived clone under isolated fixture state, record owner consent for its stored label, then invoke the real broker START with explicit baseRef and chainID. Assert provider cwd is the exact clone; one reservation/CONSUMED audit carries the correct project, label, chain, N.M, actual ref and commit. Complete a bound STATUS and capture through the real ownership gate under the same session; an unrelated owner/session remains refused.

S0.2 Table of foreign project, foreign chain, unlabelled chain, missing chain, malformed stage component, traversal, noncanonical/symlink alias and nonexistent stage/attempt: each yields typed CONSENT_* refusal, no provider START and unchanged consent event bytes, including no CONSUMED. Pair each case with S0.1 using the same fixture harness and a corrected identity; Q173 supplies the typed refusal/no interactive path assertion.

S0.3 Clone at a different commit from its pinned stage, and an input under the clone namespace that resembles an approved project: refuse; a correctly materialized clone succeeds. Demonstrate no ordinary-root fallback by positively exercising an ordinary approved project separately.

S0.4 Review stage N.1, then a rebuilt N.2: each successful start audits its own exact ref/commit; delayed finalize for the older reservation does not adopt N.2. With S1 installed, repeat on one arm with N=2; before S1 use separately owner-armed reservations.

S0.5 Preserve plain-root direct START, explicit-base refusal before reserve, Q168 mismatch and installed Q167 tests. The direct positive control still invokes the provider on its approved root, not a clone.

### Executable done-means

Implementer runs affected tests, then `bun test` from `broker/` (including real clone/git fixture tests), and reports commands/results. Tier 4 checks the unapplied diff against S0, with SECURITY covering prefix commitment, project/chain binding, immutable stage audit and ownership continuity. Owner commits/installs and restarts the broker through the repository's established procedure; T1 must prove the deployed clone lifecycle, not merely a mocked runtime return.

## S1 — Per-label consent budget

**Surfaces (sandbox):** `broker/src/review-consent.ts`, `broker/src/owner-auth.ts`, `broker/src/validation.ts`, relevant payload types in `broker/src/types.ts`, consumption wiring in `broker/src/sdd-service.ts`, `cli/sandboxctl`; `broker/tests/review-consent.test.ts`, `broker/tests/review-consent-transport.test.ts`, `broker/tests/sandboxctl-consent-args.test.ts`, `broker/tests/sandboxctl-consent-e2e.test.ts`; `docs/config-manifest-host-tools.md`.
**Budget:** about 165 store/proof/wiring + 45 CLI + 160 tests + 20 docs = 390 authored lines, reusing existing fixtures/helpers.
**Risk:** items 1, 2, 3 and 4: persisted audit format, owner proof/consent boundary, CLI contract and last-slot ordering. Separate Tier 4 review with SECURITY required.

### Record, proof and CLI contract

- Owner command: `sandboxctl consent-record <projectDir> <label,label,...> "<note>" --max-reviews <N>`.
- One command may list several scheduled labels; EACH receives N slots, not a shared pool. No repository/lane/wildcard consent kind, no prefix matching.
- Add optional maxReviews to label-only recording payload and its RECORDED event. Each arm's authoritative capacity is its own RECORDED.maxReviews; absent means 1. Re-arm appends a new RECORDED with that arm's new capacity; history is immutable.
- Only integers 1..20 accepted. CLI uses strict decimal integer parsing, no parseInt truncation/coercion of fractions, exponent forms, signs, missing values or overflow. Reject duplicate --max-reviews. Give malformed/out-of-range values typed `CONSENT_MAX_REVIEWS_INVALID`; reject combination with --commit/--branch as `CONSENT_MAX_REVIEWS_CANDIDATE_UNSUPPORTED`.
- Grammar: label list, variadic nonempty note, then final `--max-reviews N`; no trailing token after its value. Recognize the flag explicitly, never incorporate it into the note. Candidate selectors retain their existing grammar; reject budget/selector combinations in either order. Revoke/list do not accept this new flag.
- Validate at CLI before broker contact and independently in the broker before state mutation. Admit maxReviews only on reviewConsentRecord, not consumption or caller reviewStart. Preserve other payload allowlists.
- Confirmation shows N PER LABEL, the labels, broker-local day/end-of-day scope, and that review consent does not authorize host apply or commit. Explicit-budget request signs and sends the same validated integer the owner saw. Update --help and operator documentation.
- Bind maxReviews into the owner-proof payload via a distinct optional extension when explicitly supplied; do not change the existing v3 prefix or legacy/candidate preimage when the field is absent. Explicit 1 is still an explicit authenticated extension; removing it or changing it to 2 must invalidate the proof. No field is silently defaulted into an absent-budget signed preimage.
- Preserve owner-only record/list/revoke, credential isolation, operation/project/label-order/note binding and current freshness/replay-window contract. No new proof-replay guarantee is claimed.
- Q162 --commit/--branch records, branch pinning and reserveDirectReviewConsent remain single-shot. Budget records never fund direct commits; candidate records never fund staged chains. No candidate scope is inferred from a label.

### Reserve, finalize and reload contract

- Add slot to new chain RESERVED and terminal events/reservations. Number slots 1..N per arm. Legacy events without slot mean slot 1; legacy armless handling stays as today.
- One synchronous reserve transaction performs fresh read, active check, capacity check, next-slot assignment, RESERVED append and atomic write before provider dispatch. Count RESERVED slots, including failed/pending ones, not only successful CONSUMED events.
- Set consumedAt only when the LAST slot is reserved. Until then consentActive remains true and an active duplicate record still refuses CONSENT_DUPLICATE_ACTIVE. After exhaustion or expiry, existing explicit record/re-arm behavior remains available.
- One terminal event per (arm, slot), matching its exact reservation, chain and optional stage identity; never locate by (arm, chainID) alone. This supports several starts on the same chain/lineage and out-of-order completions.
- Reload validates slot range against THAT arm's capacity, duplicate reservations, duplicate/conflicting terminal events, terminal/reservation identity agreement and references to arms already opened. Preserve admitted legacy fixtures, including historical event forms; do not rewrite them merely to add slot.
- Each successful start appends CONSUMED with label, chainID, stage evidence when S0 supplied it, time, arm, slot and provider lineage. Terminal replay returns the existing no-op/false result, never appends a second event or alters remaining capacity. A new START/re-review, even on the same lineage, is a NEW paid reservation, not a free replay.
- CONSUME_FAILED, missing usable lineage, ownership-record failure and moved-HEAD/post-START failure retain their reserved slot. Crash-pending reservations also stay used. No automatic refunds.
- Race on the last slot: exactly one request reserves/dispatches; the loser follows Q173 typed refusal. Do not place an await between the final budget read and RESERVED write.
- Day is the broker's local calendar day using localDayKey/endOfLocalDay, inclusive existing validUntil. Unused capacity expires at day end; no carry-forward. A just-before-midnight reservation finalizes with its reservation.day/arm/slot after midnight. Next morning records a new arm, with its new N; late old-arm finalize remains attached to the old arm.
- Mid-day replacement while active is intentionally revoke then record a NEW arm with full N. No top-up/increment command and no automatic re-arm. Old in-flight spends finalize in their old arm even after revoke/re-record.
- Owner-only consent-list shows every arm's capacity, used slots (reserved, including pending/failed), remaining count, status/expiry and each spend's slot, chainID, time, terminal outcome and stage audit when available. Expired/revoked capacity is clearly not spendable even if unused count is nonzero. Raw audit JSON remains available; no agent list privilege is added.

### Exact behavior tests

S1.1 N=2, labels q108,q173: two chains with q108 each start successfully, using slots 1 and 2; third q108 start refuses with Q173's typed exhausted-consent outcome. q173 still has its OWN two units and succeeds. Assert provider counts, event identities, consumedAt absent after first reserve/present after second, and byte-identical state on refused third start. A same-chain same-lineage re-review also spends a fresh slot; no free-continuation special case.

S1.2 Last-unit race: hold the first provider return pending, submit two real broker starts against one remaining slot, and settle both. Exactly one reaches provider dispatch; the other gets Q173 typed refusal; one slot RESERVED, at most one terminal. First prove both valid requests can succeed against N=2 as a positive concurrency control.

S1.3 Failure table: runtime throw/nonzero, unusable lineage, ownership-write failure, and the installed moved-HEAD/Q167 failure path. Assert one RESERVED plus CONSUME_FAILED and capacity reduced once; a later permitted start succeeds if capacity remains. No-match, other project, expired day, revoked and unlabelled-chain refusals assert typed CONSENT_*, zero provider grant/START and unchanged audit bytes; pair each with a valid funded start in the same harness. The refusal/no-interactive assertions depend on Q173; stage metadata assertions depend on S0.

S1.4 Same arm two reservations on the same chain, completed in reverse order: each terminal matches its own slot/lineage. Duplicate finalize and finalize-after-failure append nothing; first finalize is the positive write control. Revoke/re-record during pending starts, consume the new arm, then finish old slots; reload preserves all identities and independent capacities.

S1.5 Local day fixture: reserve at validUntil, finalize after local midnight, reject a new reservation after expiry without an event, re-record next morning and succeed on new arm. Assert broker local day, not UTC-date slicing; include a local/UTC date mismatch and a DST-length local day where supported by the test TZ seam.

S1.6 Reload legacy absent-budget/absent-slot fixtures unchanged, including candidate direct records; reload an N=2 record with two consumed slots successfully. Mutate copies to duplicate slot, exceed N, terminal wrong slot/chain/stage, conflicting terminals or unopened arm: each must fail closed. Each corrupt fixture derives from a passing valid fixture.

S1.7 Real CLI/parser: accepted --max-reviews 2 sends integer 2, note unchanged, owner banner says per-label 2; absent flag preserves previous request/proof bytes and capacity 1. Boundary values 1/20 succeed. Missing, 0, 21, negative, fraction, exponent, nonnumeric, duplicate and trailing-token forms refuse before socket use, with a valid invocation proving the socket/request spy works. Test --commit/--branch conflicts both orders and broker-direct invalid payloads; no silent note swallowing.

S1.8 HMAC: valid explicit-budget proof records successfully; changing, removing or adding maxReviews invalidates it with no store write. Existing absent-budget legacy and candidate proof vectors remain byte-identical and verify. Proof for another operation/project/label order/note still fails; known owner proof success is the positive control. Do not print credentials/proofs.

S1.9 List/transport: run record -> reserve -> finalize -> list -> revoke -> refusal through existing real broker/CLI harness. List shows both labels, historical/new arms, distinct slot chain IDs, pending/failed/success outcomes and correct remaining arithmetic. Owner credential success proves nonempty list; missing/agent proof cannot list or record. Existing direct --commit and --branch end-to-end tests retain their original one-shot behavior.

### Executable done-means and rollback

Implementer runs `bun test tests/review-consent.test.ts tests/review-consent-transport.test.ts tests/sandboxctl-consent-args.test.ts tests/sandboxctl-consent-e2e.test.ts` from broker/, then `bun test`; report actual results and retained Q167/Q173 tests, not a parser/build-only claim. Tier 4 reviews the unapplied diff with SECURITY. Owner installs matched broker and CLI together and restarts the broker; the owner exercises new flag, list and revoke against the deployed consumer before claiming activation.

Rollback is NOT transparently backward-compatible: an older broker rejects multiple CONSUMED events in one arm and may misinterpret a partially spent budget as unspent. Do not downgrade against a budget-bearing live store. Retain the new broker or have the owner quiesce starts and preserve the current audit store outside active state before an explicit compatible-state recovery; do not silently restore an older snapshot that can resurrect spent/revoked consent. Broker and CLI version pairing plus retained audit history are required. No automatic migration, audit deletion or rollback script is introduced here.

## W1 — Daily workflow, roles and deployed prompt contract

**Surfaces (workflow):** `roles/tier-1.md`, `roles/tier-2.md`, `roles/tier-5.md`; `global-config/opencode.json` only the prompts for gentle-orchestrator, pm-odd, pm-systematic; current D37/lifecycle wording in `docs/specs/multi-tier-orchestration.md`; Q108 prerequisites/evidence in `docs/TODO.md`; new `tests/test_q108_daily_review_consent.py`. Update the active Q108 tracker/router row through their existing mechanisms, not an unrelated policy rewrite.
**Budget:** about 170 roles/prompts/contract text + 150 contract tests + 45 queue/tracker evidence = 365 authored lines.
**Risk:** item 3, mirrored operational prompts/contracts; Tier 4 checks the actual three parsed prompts, not escaped JSON needles.

### Contract

- Tier 1 morning routine with owner: select repositories and scheduled change labels; present one owner-run consent-record command per repository, with explicit N per label. Explain failed starts/re-reviews cost units, expiry uses broker local day and top-up requires revoke/re-record. Agents never execute/sign/record that owner statement.
- Tier 2 carries exact scheduled labels into chain creation briefs; split chains for the same item retain that item label and share its budget. Labels limit mistakes, not rogue agents: chainCreate is agent-authored. No promise that the broker proves semantic content belongs to a queue item.
- Preserve step 9's verbatim consent warning in every review dispatch/answer. A brief, “proceed”, required review or advisor acceptance never supplies consent.
- Tier 5 master/owning PM assesses the staged candidate and runs applicable native review through approved fixed tools when matching owner pre-approval exists, without waiting for the owner to be online. Preserve user-owned review mode, native eligibility, exact provider continuations, bounded corrections, owning PM and native lane rules. This feature does not make every passive/under-budget stage review-due.
- On ANY CONSENT_* refusal, or a consent prompt/envelope without covering pre-approval, stop and report to Tier 2. Never answer, grant, record or acknowledge consent, automatically re-arm, switch labels to find budget, retry to evade refusal, or toggle RDD. Do not promise agent-side balance checks: consent-list is owner-only.
- Distinguish consent acknowledgement from the provider's ordinary terminal approved-review acknowledgement; follow the installed native lifecycle without using that term to authorize self-consent.
- Report candidate stage/ref/result, scheduled label, review outcome and refusal code if present; owner views remaining budget using consent-list. No new agent-readable budget endpoint.
- Final stage sign-off, host apply and commit require owner input under existing S17/staging rules; a successful native review or paid reservation authorizes none of them.
- Remove active “never start a review”, “owner present for each review” or “relay consent live” requirements only where they contradict amended D37. Preserve historical quotations as history.
- Supplied main-source prompts presently contain no literal D37/owner-present/live-relay wording in the inspected three prompts. Add the explicit daily consent/stop contract rather than claiming to remove nonexistent text; inspect rebased source before editing. Do not touch actual live/derived config in place.
- Update Q108's dependency text: Q173 is no longer described as safely parallel with this consent-path work; S0/S1 wait for Q167/Q173. Existing advisor-trigger scope in Q108 is preserved, not silently marked implemented by this consent unit.

### Exact tests and executable done-means

- New Python unittest parses JSON and checks EACH of the three named prompt strings plus the three role files/active D37 lifecycle sections. Assert positive morning command/labels/per-label budget and expiry, allowed staged pre-approved review, refusal stop/report/no self-consent, and owner apply/commit boundaries in their relevant consumers.
- Absence checks for active per-stage owner-wait/never-start text operate on active contract sections, not historical records. Positive controls require the replacement permission and owner boundary, not just the absence of a phrase.
- Expose the same validator to an in-memory fixture set. Clean complete fixture passes. Independently mutate EACH named prompt/role consumer to remove a required boundary and to inject prohibited self-grant/live-wait wording: each mutation must produce a specific validation failure. Do not count invalid JSON, a missing file, or mutating an unvalidated file as the positive detection control.
- Check that changing one prompt cannot pass merely because another prompt contains the right text. Preserve unrelated tool permissions, model/agent settings and step 9 verbatim warning; JSON before/after equality outside the three allowed prompt fields is the positive scope check.
- Implementer runs `python3 -m unittest discover -s tests -p test_q108_daily_review_consent.py -v`, then applicable full Python tests. Report real failures/skips.
- Tier 2 integrates canonical source into its own checkout, observes the established verifier/derive consumer checks, and requests owner deployment/restart per V1/V2 policy. Read back the actual derived prompts after deployment. If source pins/manifests require regeneration under existing rules, do that through the established mechanism; do not invent a pin change for unrelated files.
- Source-only contract pass is not proof the running OpenCode consumed the prompts; owner restart and readback remain required and pending until observed.

## T1 — One real scheduled staged change

**Surfaces:** Q108 evidence in `docs/TODO.md` and the active Q108 tracker; sanitized trial evidence in those existing records, no new automation.
**Budget:** under 120 authored evidence lines; no implementation.
**Prerequisites:** S0/S1 installed after Q167/Q173, W1 deployed, owner-confirmed broker/OpenCode restarts, owner-selected real change and label. A synthetic fixture or the spec itself is not the trial.

### Trial and executable done-means

1. Record revision identities, broker local date/time zone and deployed prompt readback. Tier 1 and owner select ONE real scheduled change, its repository and label, and sufficient N including plausible failures/re-reviews.
2. Owner runs the actual consent-record command with explicit --max-reviews N and obtains consent-list showing full N for that label. Record sanitized label/budget/expiry evidence, not ownerProof/credential bytes.
3. Tier 5 creates the labelled chain, completes a real unapplied stage and invokes native review on its actual derived clone, with explicit baseRef and exact provider tokens. Record chain, N.M/ref/result, reservation arm/slot, provider lineage, outcome and post-run list count. Demonstrate no owner consent answer/prompt was needed during this successful pre-approved review.
4. Exercise a second legitimate review start under the SAME label/day (a genuine split chain or required correction re-review). It spends another slot; do not manufacture code changes to force a correction. If the selected work naturally needs only one start, record the single real E2E result honestly and keep multi-start deployment proof pending rather than treating unit fixtures as a real second start.
5. Show the stage remained unapplied and host HEAD unchanged during staged review, using before/after state plus positive evidence the staged result and review actually exist. A clean unchanged host alone is vacuous.
6. At sign-off owner inspects staged diff and review, then explicitly authorizes final apply and commit under existing protected-path rules. Record apply/commit outcome and actual commit, or mark pending if the owner withholds it. No agent action may substitute for owner sign-off.
7. A real refusal, if encountered, records its CONSENT_* code and stop/report response; do not force an additional paid real failure merely to repeat S0/S1 negative tests. Owner may replenish by revoke/re-record or defer. No automatic relabel/re-arm.
8. Q108 closes only with deployed proof and completed owner-authorized apply/commit, or a precise pending/blocker entry, never “done” from source commits alone.

## Corrections and deliberate cuts

- Correct initial Tier 2 plan: split chains share consent as well as correction re-reviews; sandbox budget unit is necessary, not conditional.
- Correct its label-security claim: agents CAN supply a chain's creation label; immutability prevents later relabelling but does not make the label an adversarial semantic boundary.
- Reject Antigravity repository-wide staged-repo-day scope, exact-chainID precedence claim and N-command premise: store identity is project/label/candidate, and one statement already lists labels.
- Correct current-code refusal claim: baseline returns undefined and can forward caller consent. Q108 refusal tests deliberately target POST-Q173; no interactive-fallback expectation may be copied from baseline tests.
- Keep all eight Opus Q4 amendments: synchronous last-unit race; no refunds; paid correction starts; broker-local midnight; intentional revoke/re-record replacement; default 1 / cap 20 per label; explicit downgrade hazard; per-arm owner-list visibility.
- Add S0 because current staged START/root/lineage and stage-audit seams are missing; a budget alone cannot make this trial succeed.
- No token/dollar metering, per-file scopes, naming-prefix allowlists, new consent kinds, dashboard, timer, automatic morning renewal, free-lineage continuation or top-up command.
- No rewriting Q162 direct-candidate behavior, relaxing Q167/Q168/Q172/Q173, or offering Codex as a native lens.
- No unrelated generic parser cleanup: fix the --max-reviews path and its explicit combination errors while retaining other existing note/selector behavior.
- Do not equate a source prompt inspection with deployed prompt validation; no service restart or host apply is authorized by this D1 specification.

## Handoff status

Specification complete for Tier 2 to save as `docs/specs/q108-daily-review-consent.md`; no repository files changed and no tests/builds/manual gates run by this worker.
S0 is separately authorized by Tier 2 during the dispatch, with its initial interactive-fallback wording explicitly corrected to post-Q173 typed refusal.
S0/S1 implementation, all specified RED/GREEN evidence, independent Tier 4 SECURITY checks, owner commits/install/restarts, W1 deployment and T1 remain NOT RUN / pending.
Tier 2 must register every unit once in docs/TODO.md with prerequisites, retain the shared-file serialization boundary, and route the sandbox units only after verified Q167/Q173 landing.
Risk: items 1, 2, 3 and 4 across sandbox implementation; item 3 for mirrored workflow prompts; no native review approval or deployment completion is asserted.
