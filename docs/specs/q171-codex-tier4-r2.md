I re-reviewed the nine-file unapplied Q171 diff against 6ad0009 and the installed Orca CLI/runtime sources without edits, tests, or builds.
The controlled-clock regression and documentation corrections resolve r1 F2/F3, but r1 F1 remains HIGH because the complete transport result adds mutation metadata missing from the parser allowlist; nested unknown scalar keys are also blanket-accepted.
VERDICT: CHANGES (FLAWS_FOUND); correct the schemas and fixtures before owner-only integration acceptance.

## Numbered findings

1. HIGH — broker/src/orca.ts:350-354,523; broker/tests/orca-report.test.ts:588-608 — real ordinary receipts are still rejected.
   The corrected fixtures now include the real envelope but still omit the transport-added result.mutation object. Installed cli/runtime/client.js:50-61,82-88 generates and forwards orchestrationRequestId for durable mutations; shared/orchestration-rpc-contract.js:34,48-61,76-77 explicitly includes orchestration.ask. In main/chunks/orcad-migration-source-retention-CC5d8zdU.js:2677, CX returns {...result,mutation:{requestId,replayed}}, and :2712 applies CX to completed/replayed mutation results. question-handler.js:46-47 prints that full envelope, through cli/format.js:64-69 and computer-format.js:42-47 without stripping mutation.
   Thus a genuine pending or answered receipt reaches assertAllowedKeys and throws "unexpected result key 'mutation'"; the service returns unconfirmed rather than awaiting_reply/answered. This is a source-traced production failure, not a test execution claim.
   Correct the full transport key set, explicitly validate mutation.requestId and mutation.replayed, reject unknown nested keys, and use full producer-plus-transport pending/answered fixtures. My r1 extraction was incomplete: it described inner handler results, not the durable wrapper.

2. MEDIUM — broker/src/orca.ts:443-472; broker/tests/orca-report.test.ts:593,756-766 — nested key validation violates the requested default-deny contract.
   Top-level and result keys are allowlisted, but assertAskMeta accepts ANY additional scalar-valued key, and parseLegacyCompatibility does the same except for resumeRequired. Consequently _meta.unknownFlag=true or legacyCompatibility.unknownFlag=true is accepted, and an ordinary-shaped receipt can still classify as pending/answered. Scalar validation is not a key allowlist.
   Installed shared/runtime-rpc-envelope.js:8-12 defines _meta.runtimeId; it does not establish the fixture's runtimeVersion/transport fields. Installed question-handler.js:49-68 consumes resumeRequired/resumeCommand and answerAcknowledgement; the runtime legacy producer at main/chunks/orcad-migration-source-retention-CC5d8zdU.js:2715 emits replayed, answerAcknowledgement objects, or ackMessageIds arrays. The candidate instead accepts fabricated transport/retries scalar keys while rejecting those real nested objects/arrays.
   Use explicit source-derived nested key/type schemas for supported variants, or explicitly refuse unsupported compatibility variants. Preserve resumeRequired:true as unconfirmed and pin unknown nested-key refusals. Do not classify this as an execution exploit: it is a security-contract/validation defect.

## r1 disposition

- F1 NOT RESOLVED: the nonexistent wire outcome was removed and the outer envelope corrected, but finding 1 still rejects complete production receipts.
- F2 RESOLVED: broker/tests/broker-client.test.ts:175-237 advances virtual time to 60,000 ms, verifies no settlement, releases one response before 130,000 ms, checks one settlement/frame and cleared timers; no real long sleep.
- F3 RESOLVED for the requested wording and unsupported verification claim: docs/config-manifest-host-tools.md:425-445 includes the complete instructions and attributes the extraction instead of claiming Tier 2 verified it. Its key-set assertion remains inaccurate until findings 1-2 are fixed.

## AC1-AC7

- AC1 NOT_MET: the synthetic pending fixture passes by inspection, with exactly one probe plus one ask, but the real transport receipt cannot yield awaiting_reply.
- AC2 NOT_MET end-to-end because of finding 1. V1 pending-data/no-approval coverage exists at broker/tests/sandbox-tool-contract.test.ts:651-722. V2 shares the spec (opencode/plugins-v2/sandbox-tools.ts:19,25-32,64-65) and preserves returned text (lib/v2-adapter.ts:78-81,98-104), so static passthrough is sound; no dedicated Q171 V2 pending execution assertion was added. Exact shared description is pinned.
- AC3 MET by code and reported suite: only orcaReport gains 130,000 ms; it exceeds 15,000 + 90,000 ms; the controlled-clock regression now exercises timer selection.
- AC4 NOT_MET for real inline answers (finding 1); empty-string synthetic answers, fixed ask options/--json, unchanged worker_done/heartbeat argv and broker process deadlines are covered or unchanged.
- AC5 NOT_MET in full: malformed/missing fields, null/array envelopes, stderr-only timeout, truncation, exit mismatches and process timeout fail closed by parser/classifier inspection, but the unknown nested-key requirement fails (finding 2).
- AC6 MET: empty stdout on status 0 or 1 is unconfirmed at broker/tests/orca-report.test.ts:394-412.
- AC7 MET by static preservation and Tier 2's reported checks: liveness, validation, admission and fixed argv remain; parsing has no resend path.

## SECURITY

- cancelled:true and connectionLost:true explicitly refuse at broker/src/orca.ts:566-571; legacyCompatibility.resumeRequired:true refuses at :573-574. service.ts:5359-5366 rejects process timeout, unexpected status including 75, and truncated capture; none becomes pending, delivered:true or answered:true.
- question-handler.js:56-59 establishes legacy exit 75; :69-94 establishes timeout exit 1; :95-101 establishes cancellation exit 1. Exit 1 alone never proves a pending question.
- Receipt/answer/stderr strings remain data, never executable continuations; --json is fixed broker-owned argv. Existing identity/liveness/admission checks, capture caps and answer redaction remain.
- Unknown keys are denied at the outer/result levels but not nested metadata levels: finding 2 is the explicit exception.
- No new operation, automatic retry/resume, permission widening, live installation, or manual-gate certification. Existing ownership/TOCTOU residuals remain unchanged.
- Risk: items 2/3 — security-sensitive broker classification and shared client/tool contract.

## Verification and splitting

No tests/builds were run by this reviewer and no files were changed. Tier 2 reports 2484 passing tests, zero failures, build green, and worktree equal to writer result f53aea57; these are supplied results, not independent execution.
The reviewed diff is +1113/-15 (1128 authored changed lines), mostly tests. Recommend separating the independent client-deadline change and its tests from receipt classification, tool-contract tests and documentation; keep each behavior with its tests. Do not slice the parser away from its classifier or negative regressions merely to hit a line cap; obtain the owner size exception or coherent additional review slices where required.
Owner-only delayed-answer acceptance remains pending.
