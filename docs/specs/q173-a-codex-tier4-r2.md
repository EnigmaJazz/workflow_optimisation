# Q173 slice A Codex Tier 4 r2

Dispatch ctx_3999c7c40467, message msg_1f9f9fbfd068 (seq 783).

I reviewed all nine tracked diffs against HEAD 704078b, the complete 1094-line untracked broker/tests/q173-host-review-consent.test.ts, the D1 r3 specification and the r1 review without editing files or running tests/builds. The original candidate-content witness and the named early-refusal witnesses are addressed, but a recognizable approval ID remains replayable after malformed internal-evidence refusal. Slice A needs the MEDIUM correction below; slices B/C and owner deployment/manual gates remain separate outstanding work.

CHANGES — Tier 4 r2, SECURITY

FINDINGS

F2 residual — MEDIUM — broker/src/sdd-service.ts:983-990,1015-1029
Exact-shape validation still precedes invalidation of a recognizable same-origin ID.
Static witness: obtain pending ID P for an ordinary candidate; submit the same authorized session and original arguments with hostApproval:{approvalID:P,extra:"invalid"}; parseHostApproval rejects at 989-990 before pendingApprovals.get/delete; resubmit the original arguments with hostApproval:{approvalID:P} and unchanged content and the request can still dispatch START.
This violates S2 G/H and the documented promise that a refused attempt ends the approval's utility, even though the malformed attempt itself safely dispatches nothing.
Fix: separate recognition of a bounded approvalID from exact-shape admission; synchronously locate and invalidate a recognizable same-origin pending entry before rejecting extra keys, while preserving foreign-session/agent non-consumption and still rejecting the malformed shape without START.
Regression: use a genuinely minted live ID, add an extra internal key, require CONSENT_APPROVAL_INVALID and zero START/ack/ownership, then require original-shape replay to refuse; add a fresh-ID success control and foreign-origin malformed-shape non-consumption control.
The current malformed-evidence test at broker/tests/q173-host-review-consent.test.ts:289 onward uses an unknown all-zero ID, so it cannot expose this retained-entry path.

R1 FINDING RECHECK

- F1 original HIGH witness: addressed by static inspection at sdd-service.ts:1048-1080,1173-1200,1227-1253 and sdd-runtime.ts:871-985; the broker now negotiates target/evidence/tree before minting, verifies the evidence base resolves to the approved base, compares fresh content on submission, and forwards the negotiated pair.
- F1 regression tests at q173-host-review-consent.test.ts:778 onward mutate tracked workspace/index bytes with unchanged HEAD and arguments, assert refusal/no START/no ownership/audit, and provide unchanged-content controls; these assertions would fail on r1, whose pending context lacked the negotiated pair and whose identity comparison ignored those byte changes.
- F2 original unknown-chain/direct-scope/missing-base/trace witnesses: addressed by the early synchronous burn at sdd-service.ts:1097-1105; tests at q173-host-review-consent.test.ts:1012-1094 require original-argument replay to refuse, which r1 did not do.
- F2 is NOT completely closed because of the malformed-shape witness above; no execution-based differential claim is made.

SECURITY

- Authority: caller consent is excluded from forwarding; provider granted is selected only after Q162 reservation or validated pending approval; this slice introduces no START/grant/acknowledgement path without one of those authorities.
- Binding: the forwarded-key allowlist matches the runtime START fields, excluding caller consent, and the approval snapshot also binds chainID/externalLenses plus broker session/agent; fresh HEAD/base/content identity is checked.
- Single use: deletion before awaited work prevents duplicate valid claims, including concurrent submissions; provider exceptions, identity failures and reservation-compensated failures do not restore IDs; the malformed-shape exception is the blocker above.
- Q162 priority: valid direct/labelled-chain funding bypasses pending-context negotiation on the ordinary first call and creates no owner continuation; bad chain binding, revoked/expired/exhausted chain records and moved pinned HEAD refuse rather than prompt.
- Audit/ownership: existing ownership-before-finalize ordering remains; moved pinned candidates and approval-binding failures after reservation append CONSUME_FAILED rather than CONSUMED; invalid IDs now refuse before reserving; audit-write failure handling remains the existing logged fail-closed/no-refund residual rather than a new guarantee of successful persistence.
- New preflight: bounded argv-vector STATUS only, checked exit/timeout/truncation/JSON, exact single target/evidence extraction, reported-tree/evidence consistency, projection check, and explicit base resolution; unsupported transitions and workspace overlays refuse rather than guessing HEAD; no additional blocking defect identified in this preflight.
- Existing test edits retain namespace, consumption, ownership, pinning and failure assertions; forwarding/advisor fixtures now use real chain funding instead of obsolete raw-consent authority, and requested no-authority behavior replaces unfunded-dispatch expectations rather than weakening them.
- Coverage follow-ups, non-blocking: no explicit wrong-agent or 256-entry-overflow regression located; the real executor preflight test covers success and non-start refusal, while most candidate-movement tests stub the provider boundary.
- Documentation accurately describes the trusted-plugin/no-cryptographic-button boundary and negotiated-content design, but the unconditional refusal/retry invalidation language at docs/config-manifest-host-tools.md:375-389 remains overstated until F2 residual is fixed.
- Deployment boundary: broker-wire hostApproval admission is intentional, NOT authentication against arbitrary same-user socket clients; slice B must still prove real model-input filtering, assertion ordering/rejection and no-prompt pre-approval behavior, and slice C/owner checks must prove effective ask policy and visible exact prompt identity; no partial-pair activation or manual-gate certification is approved here.
- Verification evidence is dispatcher-provided only: 2547 tests / 2538 pass / 9 skip / 0 fail, build exit 0, diff check clean; the Master's verifier EACCES failures and advisor-security-post result are supplied context, not independently executed proof.

Risk: item 2 (consent/security boundary), item 3 (broker/tool contract), item 4 (single-use concurrency).

## Key Learnings
1. Exact-shape rejection must not precede same-origin invalidation of a recognizable approval ID.
2. Candidate-content binding requires provider-negotiated evidence in addition to HEAD and base identity.
