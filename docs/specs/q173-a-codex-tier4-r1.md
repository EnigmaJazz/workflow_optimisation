# Q173 slice A Codex Tier 4 r1

Dispatch ctx_a9f5612ff3b9, message msg_ad4ebee99ba3 (seq 781).

CHANGES — I reviewed all eight tracked diffs against HEAD 704078b, the full new broker/tests/q173-host-review-consent.test.ts, and the slice-A specification without editing files or running tests/builds.
I found an incomplete candidate-content binding and early-refusal paths that preserve reusable approval IDs.
Both need correction and regression coverage before approval; slice-B host/model-filtering proof and owner manual gates remain outstanding.

FINDINGS

F1 — HIGH — broker/src/sdd-service.ts:852-876,1109-1114,1136
HEAD/base commits are not an exact candidate identity for workspace/staged reviews
Static witness: request an ordinary start with projection=workspace or staged, no target/targetEvidence, and obtain a pending ID; modify a tracked working file or index while the owner prompt is open without moving HEAD; submit the identical saved arguments plus that ID
The approval comparison still passes because it reads only HEAD and base, and dispatch adds consent=granted with no pinnedHead or broker-established content evidence
The provider executor accepts optional target/targetEvidence and only runs content-binding negotiation on the separate pinnedHead path (broker/src/sdd-runtime.ts:893-898,1303-1305)
Consequences: approvalContext labels HEAD as the candidate even for different workspace/staged bytes; S2 D/H exact-candidate guarantees not met
Fix: establish the selected candidate content through a read-only exact preflight, bind its immutable target/evidence and relevant content identity into the pending record, revalidate before dispatch, and refuse unsupported/unresolvable scope rather than substitute HEAD; preserve provider-issued tokens and the explicitly acknowledged Q167 provenance residual
Regression: mutate workspace/index content during a pending approval with unchanged HEAD and args, require typed refusal and zero START/ownership, plus unchanged-content success control

F2 — MEDIUM — broker/src/sdd-service.ts:1049-1109
Supplied approval IDs are claimed only after several terminal refusal paths
Static witness: mint an ordinary pending ID; submit it with an unknown chainID; the branch at 1096-1101 refuses before claimHostApproval; resubmit original arguments with the same ID and it remains eligible to START
Equivalent gaps: missing/invalid base, invalid trace, contradictory direct scope, externalLenses validation, and pre-reservation failures
Consequences: a changed/refused request does not end approval utility as S2 G/H and docs/config-manifest-host-tools.md promise; current F03 only covers identity failure reached after the claim
Fix: after authorization, synchronously invalidate a recognizable same-origin pending ID before any request validation/reservation/await that can fail, preserving foreign-session/agent non-consumption; then verify bound arguments and fresh identity before allowing either authority to dispatch; retain terminal audit handling for any already-burned reservation
Regression: unknown-chain and direct-scope early refusal followed by original-argument replay must reject, with no START/ownership; fresh-ID positive controls

SECURITY

- Positive: raw consent excluded from provider forwarding; grants selected only after reservation or pending-ID checks; full forwarded-key snapshot includes targetEvidence, base, projection, untracked selection, runtime agent and externalLenses; session/agent checked against broker store
- Positive: synchronous map deletion prevents duplicate claims once reached; provider failure does not restore IDs; expiry/restart invalidate IDs; malformed/missing chain consent and moved pinned HEAD fail closed; audit compensation retained for failures after reservation
- Boundary: validation.ts:1227 explicitly admits hostApproval on the broker wire, intentionally matching the accepted trusted-plugin specification; this is NOT an agent-excluding broker authentication boundary and does not prove requested check (6) literally
- Slice-B prerequisite: actual model-schema omission plus explicit execute-input filtering must prevent an agent injecting hostApproval; existing shared handler is not changed in this slice, so no end-to-end owner-button security approval claimed
- Test review: existing test edits retain consumption, namespace, pinning and ownership assertions, replacing obsolete unfunded-dispatch expectations with the requested refusals; advisor/ownership/forwarding fixtures add real chain funding rather than bypassing policy
- Coverage limits: new tests exercise changed argument/HEAD binding, concurrency, failure, expiry and restart, but not F1 or F2; no explicit wrong-agent or 256-entry overflow test found
- Documentation: trust-boundary qualification accurate; unconditional changed-scope/retry invalidation claims overstated until F1/F2 fixed
- Evidence: Tier 2 reports 2538 total / 2529 pass / 9 skip / 0 fail, successful build and clean diff check; reviewer did not independently execute those commands
- Risk: item 2 (consent/authorization boundary), item 4 (single-use concurrent claims)

## Key Learnings
1) Workspace and staged candidate identity requires more than a HEAD commit comparison
2) Single-use approval invalidation must cover early refusal paths as well as provider dispatch
