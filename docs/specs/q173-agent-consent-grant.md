# Q173 Codex D1 spec: owner-authenticated consent

Dispatch ctx_2a26fbdee24b, message msg_fd41589b615c (seq 770). Supersedes the r1 summary (seq 768).

# Q173 — Broker-enforced owner review consent (D1 specification)

I re-verified the consent path at master 704078bc43f8aee62c324210a031d8c1c306fad1 on fix/q173-agent-consent-grant without editing files or running tests/builds. The broker currently forwards an agent-supplied granted value when no owner reservation exists, and neither the host permission ask nor provider continuation authenticates the owner to the broker. The specification below closes that boundary with existing Q162 reservations or an owner-authenticated, broker-held single-use answer request; implementation, SECURITY review, owner commit/install and deployed verification remain outstanding.

## 1. Authority, scope and evidence

Read first: workflow docs/TODO.md:2602-2607 (Q173); docs/specs/q108-daily-review-consent.md S0/S1; docs/specs/q167-consent-commit-identity.md including the owner-authorized mitigation addendum.

Owner rule, verbatim: "consent comes only from (a) an owner pre-approval that covers the exact candidate (the Q162 day-scoped consent record, broker-resolved), or (b) the owner's own answer to the consent prompt. Neither a Tier 2 brief nor the agent may stand in for it."

The Q120 U4b incident described in Q173 is the motivating evidence, not a new request to repeat that already-accepted review. This D1 is a proposed implementation contract, NOT an implementation or an approval of manual gates. No live configuration or credential was inspected.

Verified current path:
- opencode/plugins/lib/tool-runtime.ts:196 defines relay|granted|declined. opencode/plugins/lib/tool-specs-review-capture.ts:77 admits caller consent; :83 awaits ctx.ask; :85-89 sends the caller arguments to reviewStart.
- broker/src/validation.ts:1219-1228 allowlists reviewStart.consent; :1669-1674 validates its enum, not who supplied it. There is no broker-authenticated owner answer in that value.
- broker/src/sdd-service.ts:737-745 authorizes dispatch and requires explicit baseRef; :765-792 obtains direct/chain reservations. :773-789 currently burns a moved-head reservation but falls back. :813 copies caller consent; :818-823 overrides it ONLY when a reservation exists. Thus no reservation + agent consent:"granted" reaches the runtime as granted.
- broker/src/review-consent.ts:985-1026 reserves a matching server-resolved direct candidate synchronously and writes RESERVED; reserveReviewConsent is the corresponding stored-chain-label path. Existing record/list/revoke operations authenticate ownerProof, not session-name absence (:1144-1162 shows record).
- broker/src/sdd-runtime.ts:1295-1319 maps reviewStart to provider review start and consent to --consent; :885-923 performs pinned preflight, START and Q167 post-START HEAD check. The provider gets the string granted, not the identity of the person who chose it.
- broker/src/sdd-service.ts:951-964 gates acknowledge-approved through gateCapture, then forwards lineage/target/expectedRevision/token. gateCapture at :373-406 and recordEstablishedLineage at :414-442 implement existing lineage ownership. These gates do not independently prove who answered START consent.
- Host ask is not an owner receipt: tool-runtime.ts:23 types it as Promise<unknown>; the start handler discards its result. opencode/plugins-v2/lib/v2-adapter.ts:86-106 adapts it to assertPermission; neither adapter adds an owner-authenticated broker payload. A permitted host tool invocation is not proof that the owner answered this candidate's native-review consent.
- broker/src/owner-auth.ts:10-43 documents the existing credential isolation and bounded proof replay window; :415-435 signs operation/payload/timestamp; :439-473 verifies it. Credential access, not a TTY or session spelling, is the existing positive owner boundary.
- broker/src/server.ts:294-310 exempts owner consent operations from session touching; :1003-1008 dispatches them. role-policy.ts:201 classifies those operations HOST_ADMIN_STRUCTURED.

## 2. Mechanism and exact rule

The broker, never the plugin or model, chooses whether a START is authorized:
1. Preserve existing dispatch authorization, payload allowlists, canonical project resolution, explicit baseRef, Q168 base matching and Q162 direct/chain candidate resolution.
2. First attempt the existing broker-resolved Q162 reservation. Do not take a label, candidate, approval boolean or proof from an agent to replace this resolution. A valid reservation is sufficient without an interactive answer.
3. Otherwise, a granted dispatch requires a matching broker-held owner-answer request in answered-granted state. No such answer means typed CONSENT_OWNER_REQUIRED; never forward the caller's granted value, and never silently fall back to an unconsented START.
4. A request is issued by the broker after read-only candidate/preflight resolution. It contains a random opaque public request ID, originating session and host-bound role, canonical project identity/root, exact resolved candidate identity, resolved base commit, provider target/targetEvidence/projection and other applicable preflight evidence, and the complete validated START options. Include chain/stage identity when broker-resolved and supported. Hash a deterministic canonical representation; never normalize opaque provider tokens or construct target evidence.
5. A caller changing any bound semantic field must not match that request. Resolve/check live candidate evidence again before dispatch and retain provider target/evidence at freeze; never bless a changed candidate by rewriting an answered request.
6. Pending requests are broker-memory-only, scoped to the broker instance, bounded in count and lifetime (proposed 10 minutes), and deduplicated for the same session plus exact binding while pending. Restart invalidates them. IDs are not bearer grants. Keep terminal state until expiry so an answer/proof replay cannot resurrect an answered, declined, consumed or invalidated request.
7. Owner answer authenticates the request ID, its binding digest and answer through a distinct operation-bound HMAC using the existing isolated owner credential. Use a separate answer-proof preimage/domain; do not change legacy Q162 record/list/revoke signed bytes. The owner reads and sees the broker-held binding before signing the answer.
8. Agent-start resumption uses the same validated arguments and session. The broker finds the matching answered request internally; no new caller ownerProof, owner boolean or bearer capability field is needed on reviewStart. Accepting consent:"granted" syntactically is not authorization; it only reaches provider argv when the broker supplies an authenticated source.
9. Consume the answered request synchronously before the first provider-granted dispatch await. Two concurrent resumes cannot spend it twice. Provider failure, ownership-write failure or candidate movement after consumption does not refund it. Do not debit Q162 consent as well as the owner answer for one START.
10. A declined answer never grants. Caller decline may continue through the existing non-grant path; a decline cannot be treated as permission to perform an otherwise unauthorized START. Read-only status/assessment remains available.
11. No ownership registration, external-lens marker, CONSUMED success or usable acknowledgement continuation may result from a refused start. Preserve gateCapture's session/lineage/revision checks and exact provider acknowledgement forwarding. A request ID or owner proof must never substitute for a provider acknowledgement token.

The owner prompt here is a broker consent prompt about the exact preflight-bound START, not an invented provider consent envelope. Obtain evidence through existing read-only provider status/preflight; do not call provider START merely to manufacture an interactive fallback. If exact binding cannot be established, refuse with CONSENT_CANDIDATE_MISMATCH and no grant/START; do not invent a provider field. This preserves Q108's no-reservation/no-START requirement.

## 3. Owner UX and typed refusal

New owner CLI grammar:
  sandboxctl consent-answer <absolute-projectDir> <requestID> granted
  sandboxctl consent-answer <absolute-projectDir> <requestID> declined

These are PROPOSED commands, not commands available on the baseline. The command authenticates an owner-only read of the pending request, displays canonical project, originating session, exact candidate/base, scope/options and evidence digest, then asks for confirmation of the displayed answer. It signs the answer only after confirmation and sends it to a new owner-only reviewConsentAnswer operation. A separate reviewConsentRequestRead operation authenticates the initial read with an operation-bound proof; its result contains no credential or proof. Both stay outside session-touch processing, and neither is an agent tool. The CLI exits nonzero on malformed IDs, mismatch, expiry or replay. No --yes/agent bypass is introduced.

The master meanwhile receives:
  code: "policy"
  message: "Native review requires the owner's answer (CONSENT_OWNER_REQUIRED). Run: sandboxctl consent-answer <projectDir> <requestID> granted"

The actual response substitutes validated, shell-quoted projectDir and the generated ID; never execute this rendered command through a shell. The master reports the refusal and command to the owner, then waits; it must not interpret Tier 2 advice as an answer or retry in a loop. The owner can instead use the same command with declined. After owner confirmation, the owner tells the master to resume, and the master repeats the identical START once. The broker supplies granted from its private answer state, consumes it and returns the ordinary provider result/continuation; native lifecycle and acknowledgement remain unchanged.

Use typed PolicyError with code "policy" and stable machine reason in the message, consistent with policy.ts:53-58 and server.ts:1197-1211, rather than pretending uppercase codes already exist in the wire union. Required reasons:
- CONSENT_OWNER_REQUIRED: no valid matching pre-approval or owner answer.
- CONSENT_REQUEST_INVALID: unknown/malformed ID, wrong project/session, invalid binding.
- CONSENT_REQUEST_EXPIRED: expired or previous-broker request.
- CONSENT_REQUEST_USED: answered/consumed/declined request replay.
- CONSENT_CANDIDATE_MISMATCH: candidate/base/options/preflight binding changed.
Existing OWNER_PROOF_REQUIRED/INVALID/STALE remain for failed owner authentication. Never echo proofs or secrets. Refusal must precede provider grant/acknowledge; unauthorized START must also not be dispatched as an interactive fallback.

## 4. Why not the alternatives?

- Host-tool approval ask: can enforce host permission but currently produces no broker-verifiable owner identity/candidate receipt. Treating successful return as native consent trusts the plugin/agent path and conflates permission with consent; a new authenticated host protocol would be a larger change.
- Caller consent/granted, owner:true, sessionID:"sandboxctl", Tier 2 instruction or a TTY: all agent-suppliable or not positive owner evidence. None meets the rule.
- Public random challenge alone, bearer approval token returned to the agent, or reusable signed granted boolean: copying/replaying it authorizes another dispatch unless bound and consumed server-side. The existing 120-second HMAC freshness window alone is explicitly not single-use.
- New credential/token issuer: unnecessary secret lifecycle and deployment burden; reuse existing owner credential isolation and constant-time verification.
- Provider-only fix: the verified provider argv exposes consent choices, not an authenticated owner-answer channel. There is no demonstrated provider contract that distinguishes an agent selecting granted from an owner selecting it. Do not invent one or modify gentle-ai from this task.
- Reusing consent-record for every interactive answer: broadens an immediate exact-candidate answer into a day-scoped label/record operation and inherits its replay semantics; preserve Q162 separately.

## 5. Compatibility and residuals

Q162 pre-approval semantics, local-day expiry, canonical worktree project IDs, arm/event history and failed-reservation no-refund remain unchanged. Remove the current no-match/moved-head interactive fallback: no valid reservation or answer means typed refusal. Preserve explicit-base refusal before spending, Q168 negotiated-base check and Q167 installed pre/post START checks. Q167 A→B→A identical-tree provenance remains a documented provider-contract residual, not solved by this work.

Q108 S0 and S1 follow Q173. S0 must resolve exact broker clone/project/chain/stage attempt before reserve and must return no reservation on failure, never revive an interactive fallback. S1's fresh-store synchronous budget/slot reservation plugs into the same broker authorization decision; exhausted/unmatched budget does not grant or START. This change neither implements staged clone binding nor adds review budgets, and adds no agent-settable stage metadata.

Threat boundary remains the sandbox confinement and inaccessible owner credential. An unconfined same-UID process that can read that credential is outside this protection; mode 0600 alone is not isolation. Existing credential-root checks must remain. Existing Q162 proof replay residual is not silently claimed fixed. Pending request flooding is bounded; restart/expiry may require a new owner answer. A human can still approve the wrong displayed candidate; the broker authenticates the act and exact technical binding, not semantic understanding. No host apply/commit authority is granted.

## 6. Two implementation slices / exact allowed edit surfaces

A — broker enforcement and owner-answer protocol, approximately 385 authored additions+deletions: 200 implementation, 165 regression tests, 20 docs, reusing existing transport/consent fixtures.
- broker/src/review-consent.ts
- broker/src/owner-auth.ts
- broker/src/sdd-service.ts
- broker/src/types.ts
- broker/src/validation.ts
- broker/src/server.ts
- broker/src/role-policy.ts
- broker/tests/review-consent.test.ts
- broker/tests/review-consent-transport.test.ts
- docs/config-manifest-host-tools.md

B — owner CLI and complete owner/master workflow, approximately 360 authored additions+deletions: 100 CLI, 220 parser/transport/end-to-end tests, 40 docs.
- cli/sandboxctl
- broker/tests/sandboxctl-consent-args.test.ts
- broker/tests/sandboxctl-consent-e2e.test.ts
- docs/config-manifest-host-tools.md

Serialized slices: shared docs have one owner; B depends on A's protocol. No new source files or broader surfaces are implicitly authorized. Runtime argv construction and provider are unchanged; enforcement occurs before the existing runtime seam. Estimates are forecasts, not permission to omit binding checks/tests; return to Tier 2 if reuse cannot keep each coherent slice below approximately 400 authored lines.

No plugin-path change is necessary for this design: existing schema remains compatible and broker ignores caller granted as authority. V2 imports the shared tool table (opencode/plugins-v2/sandbox-tools.ts:17-18), rather than owning another consent schema. Therefore install-user-files-v2 is NOT a prerequisite for these slices. If implementation changes shared plugin descriptions/schema anyway, that is an explicit surface expansion requiring review and install-user-files-v2 before activation; do not silently include it. Deploy matched broker+CLI and restart broker by the owner-approved procedure; agents do not install or approve manual gates.

## 7. Required RED first, then GREEN evidence

Use real public broker/socket requests and existing fixture helpers; provider spies count exact operations and capture argv. RED is the behavioral assertion failing on baseline, not a missing symbol/fixture error. No tests/builds were run by this D1 worker.

A1. Registered orchestrator sends consent:"granted" with no matching owner record/answer: typed CONSENT_OWNER_REQUIRED, zero provider START/grant/acknowledge, no lineage ownership/CONSUMED. Repeat with ctx.ask-equivalent permission allowed and invented sandboxctl/unseen session names. Direct raw socket is the bypass regression; no plugin schema-only test suffices. Read-only preflight/status may run.

A2. Positive Q162 direct exact-commit and stored-chain-label pre-approvals reach provider with granted exactly once and retain reservation-before-dispatch, CONSUMED/CONSUME_FAILED and no-refund behavior. Cross-project, expired, revoked, wrong candidate, unlabelled/unknown chain and moved-head cases refuse without unconsented START. Test state/event bytes, not only result strings.

A3. Obtain pending request through refused START; authenticate request-read and answer using the fixture owner credential; same originating session repeats identical START and succeeds once with broker-supplied granted. Before the answer it must still refuse. Owner answer does not invoke provider itself. Ordinary provider ownership, bound status/capture and acknowledge continue for the accepted lineage.

A4. Replay exact signed answer, answer an already-answered/consumed request, and race two same-binding resumes: zero extra provider grant/START, exactly one spend. Pair with valid first answer/resume. Declined, expired, unknown and restart-invalidated requests never grant. Failed provider dispatch stays consumed; no accidental Q162 double debit.

A5. Change candidate commit, base, target/evidence, project, session, chain, lenses or untracked/scope options after owner answer: CONSENT_CANDIDATE_MISMATCH/REQUEST_INVALID, zero provider grant and no usable ownership. Valid unchanged request is the positive control. Preserve Q167 persistent same-tree different-commit refusal and its explicitly parked A→B→A test.

A6. Attempt acknowledge against the refused start's purported/foreign lineage: existing ownership gate refuses before runtime acknowledge; positive control completes the properly authorized lineage with exact provider tokens. No new general acknowledgement permission or manual-gate certification.

B1. Real CLI parser accepts exactly the proposed absolute-project/ID/answer grammar; rejects missing/extra/invalid arguments before socket use. Owner confirmation displays the broker-held binding and refusal/abort sends no answer. Proof binds operation, ID, digest and granted vs declined; tampering any field fails without changing state. Old absent-extension Q162 proof vectors remain byte-identical.

B2. Full owner command request-read → confirm → signed answer → master identical START flow through real broker transport. Verify owner operations do not touch the sandboxctl session store; agent credentials cannot read/answer. No credential/proof appears in stdout/stderr/logs. Repeat after broker restart and assert old request cannot authorize.

Implementer obligations: from broker/, run affected review-consent and sandboxctl-consent test files, the full bun test suite and the repository's compilation check, reporting actual results. Retain Q167/Q168/Q172 regressions and tests of unchanged existing commands. D1 and Tier 4 are read-only; Tier 4 with SECURITY reviews the unapplied diff before owner commit/install. Do not run gated suites on unsupported environments.

## 8. Delivery and risk

Done means broker refusal is demonstrated before any unauthorized provider grant/acknowledge; exact owner pre-approval and owner answer both work, with replay/wrong-candidate refusal proven. Gate 0–10 sign-off, owner commit, deployment and live verification are the owner's actions, not outcomes this D1 can certify. Keep the two slices on the stated feature branch and route through OpenCode implementation, Codex Tier 4 SECURITY and the normal owner/native-review procedure.

Risk: high — item 2 (S17 consent/security boundary), item 3 (broker/CLI consent contract), item 4 (single-use answer consumption ordering). No persisted Q162 format migration is proposed; pending answers disappear fail-closed on restart.

## Key Learnings
1. A successful host permission assertion is not a broker-verifiable owner consent receipt.
2. Single-use consent needs broker-side consumption in addition to authenticated fresh owner proofs.
3. Q108 must reuse Q173 refusals rather than restore unconsented interactive START fallback.

