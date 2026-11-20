# Q172 — Require an explicit review-start base
Static specification against 607f736c, branch fix/q172-review-start-base.
No files changed; no tests, builds, commits, or manual gates run. The referenced tracker q171 spec is absent from this checkout; this report uses the requested section headings. The production incident is supplied context, not independently reproduced.

Source: Codex D1 `ctx_3c0db0921f07`, worker_done msg 739 (`msg_2719642c9ddd`), run `run_4a65894b5aa7`.

## Recommendation
Refuse omission; do not derive a base from session state, HEAD, a parent, a merge-base, or provider output. Require baseRef in the shared host_review_start schema and enforce the same requirement at the broker and runtime boundaries. Preserve Q168 unchanged.

## Verified behavior
- opencode/plugins/lib/tool-specs-review-capture.ts:44-83: start currently declares baseRef optional (:66), asks for host approval before sending the broker request (:76-78), and forwards args. The description omits baseRef from its committed-range call guidance (:48-52).
- broker/src/sdd-service.ts:736-761: start authorizes and validates projectDir/trace, then can reserve consent before dispatch. Optional baseRef is copied to the runtime at :790-817. A missing-base guard only inside the runtime would run too late to prevent reservation/burn (:821-824).
- broker/src/sdd-runtime.ts:1108-1116: both ordinary and broker-internal pinned starts enter reviewStart. Ordinary starts go directly through runReview (:891-910); only pinned starts negotiate through bindPinnedReviewStart (:914-1030). The command table currently makes baseRef optional (:1267); buildReviewStartArgv delegates to the common builder (:1593).
- broker/src/sdd-runtime.ts:934,998-1028: pinned preflight accepts an omitted caller base, obtains provider base-ref, and checks Q168 only when caller baseRef is present. Differing spellings resolve as commits at the canonical root; different commits throw SddRuntimeError("negotiated START base does not match the requested base"); resolution failure throws SddRuntimeError("cannot resolve review base").
- broker/src/types.ts:904-924: SessionRecord has worker/export baselineRef, resultBaseline, and chain.baseline, but no per-session native-review base or last-reviewed-boundary record. resultBaseline specifically belongs to the export B->C pair. These records do not establish the caller's intended native-review range, especially for a host-only session. broker/src/review-run.ts:104-116 records materialized run baseObjectId, not a session-wide default; broker/src/advisor-lineages.ts:137-154 records lineage ownership without a review base. Conclusion: no trustworthy general-purpose recorded review base to bind automatically.
- broker/src/sdd-service.ts:120-135 and :152-171, broker/src/sdd-runtime.ts:737-771 and :783-828: assess/status are read-only optional-base passthroughs, do not save a review base, and do not execute their returned next_transition. The broker's only reviewStart invocation is sdd-service.ts:790; the pinned runtime itself reads provider review.start at :992.
- broker/src/validation.ts:1764-1771 delegates to assertReviewToken (:1749-1757): missing/empty/non-string baseRef throws ValidationError("baseRef must be a non-empty string"). ValidationError.code is "validation" (:19-24), serialized as that code and message by broker/src/server.ts:1199-1202. SddRuntimeError.code is "internal" (sdd-runtime.ts:176-183); do not use it for missing user input.
- broker/tests/sdd-runtime.test.ts:1644-1669 and :1864-1872 explicitly expect omitted-base starts to succeed; :1780-1831 already cover Q168 mismatch, resolver failure, and equal/alias-equal bases. Q170's granted continuation fixture already contains baseRef (broker/tests/q170-review-start-target-evidence.test.ts:36-46).
- broker/tests/sandbox-tools-surface.test.ts:19-31 snapshots descriptions and argument names, not requiredness. broker/tests/fixtures/sandbox-tools-surface.json:483-497 already lists baseRef.

## Rule
1. After normal request authorization and projectDir validation, call existing assertReviewBaseRef(payload.baseRef) in buildReviewStartOp BEFORE trace/consent reservation, git candidate work, runtime dispatch, or lineage writes. Missing base returns broker error code "validation", exact message "baseRef must be a non-empty string"; no new error class/code, provider call, consent event, or review lineage.
2. Independently require/validate baseRef at SddRuntimeExecutor.reviewStart entry BEFORE runReview and any pinned-head/git/preflight spawn. Guard the reviewStart branch of buildReviewArgv as well, so the exported argv builder cannot accept omission. Reuse the existing validator; do not change assess/status/recover validation globally.
3. Keep the Q168 evidence/token/commit comparison intact on pinned starts. Explicit ordinary starts continue forwarding --base-ref verbatim; do not add a new negotiation mechanism or claim that ordinary starts already receive the pinned mismatch check.
4. Every re-entry into START, including grant/decline re-entry or a START named by a provider continuation, must supply baseRef. Never fill it from targetEvidence or a provider-selected default. Forward explicit provider tokens unchanged; if a continuation omits base-ref, refuse the START and obtain a corrected explicit-base preflight rather than synthesizing tokens.
5. Leave host_review_assess, selectorless host_review_status, bound status/capture/acknowledgement/recover calls optional/unchanged: they are not themselves START. For the intended committed range, callers should supply their chosen base to assess/status too; read-only omission must not become a new unrelated break.
6. Change only host_review_start's schema to baseRef: reviewBaseRefArg (remove optional), and ReviewStartPayload.baseRef to required. Retain optionality of shared approval-metadata types used to format partial asks; broker validation remains mandatory for direct clients. Update the tool description to name the explicit base requirement and include it in the example.

## Edit surface
Production:
- broker/src/sdd-service.ts — early guard, before consent reservation.
- broker/src/sdd-runtime.ts — runtime-entry and start-builder guards; preserve Q168.
- broker/src/types.ts — ReviewStartPayload.baseRef required.
- opencode/plugins/lib/tool-specs-review-capture.ts — required start schema and description.

Tests/docs:
- broker/tests/sdd-runtime.test.ts — omission and explicit/pinned regression tests.
- broker/tests/review-consent.test.ts — no-consent-burn refusal through the real operation handler.
- broker/tests/q170-review-start-target-evidence.test.ts — shared schema/adapter regression coverage; reuse its isolated schema harness, do not replace wire assertions with reconstructed objects.
- broker/tests/fixtures/sandbox-tools-surface.json — only host_review_start description changes; argument names/order and asks count remain unchanged.
- docs/config-manifest-host-tools.md section 5b — explicit-base rule, typed refusal, and read-only/continuation distinction.

Existing happy-path tests in advisor-relay.test.ts, q158-capture-binding.test.ts, review-lens-selection.test.ts, service-host-tools.test.ts, and session-agent-binding.test.ts may need an explicit base in starts; edit only fixtures that actually exercise the guarded path, not their behavioral assertions. No new persistence, provider/relay changes, host installation, or legacy-SDD rewrite.

## Tests
Write/observe RED first (this spec did not run tests):
1. Broker omission: invoke real buildReviewStartOp with an authorized valid project and an eligible armed consent record but no baseRef; assert ValidationError, code/message above, zero runtime calls, unchanged consent store/event bytes and lineage ownership state. Cover both chain and direct committed-only reservation paths.
2. Runtime/builder omission: ordinary start, pinned start, and buildReviewStartArgv must reject absent baseRef; runtime spawn spy stays empty, so neither provider preflight nor consent-envelope construction happens. Empty/non-string bases retain existing validator rejection.
3. Explicit base positive control: ordinary start forwards exactly one --base-ref with unchanged value; pinned starts accept identical and alias-equal bases. Retain Q168 mismatch and unresolvable/rejected resolver cases, all refusing before provider START.
4. Shared tool schema: missing baseRef rejected, valid baseRef accepted through V1/V2 adapters; granted continuation's explicit base and all existing tokens reach the wire unchanged. Requiredness needs this test because the surface fixture does not encode it.
5. Preserve omitted-base assess/status and existing bound continuation behavior; update omission-based successful-start fixtures to use an explicit base so unrelated pinning/lens/consent tests still test their original rule.

Implementer verification: focused affected tests, then cd broker && bun test and bun build --target=bun src/main.ts, subject to its command permissions. No gated suites or manual-gate certification.

## Risks
Intentional compatibility tightening: old host_review_start callers, including retries using only lineage/target/consent, now need baseRef. The verified Q170 continuation fixture already supplies it; external provider continuation versions are not proven by this repository and must not be assumed compatible. Legacy sddContinue invokes only the fixed sdd-continue command (broker/src/sdd-runtime.ts:689-698), and buildSddContinueOp is gated (broker/src/sdd-service.ts:95-103); it does not locally invoke reviewStart, so leave that dormant path unchanged and do not claim anything about provider-internal behavior. The reference to odd-and-review.md in the tool description points outside the tracked files found here; owner-installed prompt updates are separate manual work, not permission to edit live configuration.

## SECURITY
Fail closed before consuming consent, spawning the provider, or establishing a lineage; preserve authorization, canonical roots, argv-vector spawning, base-ref bounds, and Q168 checks. Never treat an export baseline, stored consent, target evidence, or provider default as authorization for a different review range. S17 applies to the implementation/plugin paths: owner manual review/install remains required, and no gates are self-certified. Risk: items 2 and 3 (security/consent boundary and intentional tightening of the public start input contract).
