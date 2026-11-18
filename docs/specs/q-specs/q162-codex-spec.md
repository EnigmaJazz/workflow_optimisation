I completed the read-only Q162 specification against clean feat/q162-direct-commit-consent at 44825b18, using a gpt-6-luna search explorer and one parent source spot-check.
Current P1e only matches stored chain labels, and its existing reservation burns before dispatch even when the provider subsequently fails.
Implementation, executed validation, the later Tier 4 SECURITY review and all owner-controlled gates remain outstanding; no files changed and no tests or builds ran.

## Acceptance criteria

AC1 — Record an exact host candidate
The owner can record, list and revoke day-scoped consent for an approved repository plus commit without creating a staging chain; selecting a branch records its resolved tip commit AT RECORDING, not a floating authorization for that branch; listing exposes enough repository/candidate/day/status information to distinguish and revoke the intended consent; existing confirmation and owner-note requirements remain
Current anchors: cli/sandboxctl:278-333; broker/src/review-consent.ts:193-221,370-438; broker/src/types.ts:726-743

AC2 — Preserve owner authorization
Reuse the existing P1e credential and owner-proof path and its approved canonical repository identity; every caller-supplied authorization field, including candidate selection, is authenticated; missing/forged proof or tampered repository/candidate/note fails without recording, revoking or consuming consent; credentials are not exposed
Current anchors: broker/src/owner-auth.ts:123-129,417-448; broker/src/review-consent.ts:564-623; cli/sandboxctl:296,306,330

AC3 — Match the candidate actually reviewed
An otherwise authorized reviewStart without chainID automatically receives consent: "granted" only for its exact recorded repository and pinned committed candidate while that consent is active; a moved branch tip, different commit, different project or candidate assertion inconsistent with the actual reviewed content cannot qualify; granting against one commit must not cover additional unconsented workspace content; retain ordinary native consent handling on a miss without consuming the unrelated record
Current anchors: broker/src/sdd-service.ts:495-520,573-620; broker/src/sdd-runtime.ts:885-895,951-953
Important distinction: provider target is opaque, not a Git commit; equality with that token or trusting a request label alone is not proof of host-candidate identity

AC4 — Preserve the P1e store and audit semantics
Use the existing store, append-only RECORDED/REVOKED/CONSUMED history, owner proof and end-of-local-day expiry; retain existing RESERVED and CONSUME_FAILED events rather than replacing them with a three-event-only model; direct entries remain distinguishable from chain entries and existing stored chain consent remains usable; rejection or nonmatching starts do not append a consumption event or alter the unrelated consent
Current anchors: broker/src/review-consent.ts:84-115,229-269,370-438,455-529; broker/src/sdd-service.ts:486-493

AC5 — Preserve one-use reservation and failure behavior
Only one start can automatically use one active consent arm, including overlapping starts and reload/restart; reserve durably before runtime dispatch; success with usable lineage records CONSUMED and links that lineage to the reserved candidate; provider exception, failure or unusable lineage records CONSUME_FAILED and never restores the spent consent; a subsequent explicit owner recording is a new arm, not reuse of the old one; late completion must not consume a newer arm
Current anchors: broker/src/review-consent.ts:455-529; broker/src/sdd-service.ts:523-569,589-638
Existing controls: broker/tests/review-consent.test.ts:499-517,646-654,804-827

AC6 — Executed tests and compatibility evidence
Tests exercise owner CLI/broker recording and the reviewStart runtime boundary, asserting result/error, dispatched consent and durable audit/state as applicable; every absence assertion includes a positive control showing the fixture really can grant, persist or dispatch; existing chain-label consent, list/revoke, explicit caller-consent forwarding and nonmatching native consent behavior retain their current behavior; changed command help/documentation describes actual supported selectors and branch pinning
Required eventual validation: broker bun test and bun build --target=bun src/main.ts, with observed results; gated suites only on supported environments, never a fabricated pass
Current anchors: cli/sandboxctl:15-17,162-167; broker/src/sdd-service.ts:595-620; broker/tests/review-consent.test.ts:499-517,611-623,804-827,834-859

## Required negative tests and positive controls

- Wrong commit B after recording A: no automatic grant/no burn of A; control: same repository A grants and consumes
- Branch moved A to B after recording: B does not match; control: unchanged pinned A matches, including before the move
- Other project with the same commit/branch spelling: no automatic grant/no burn of original; control: original canonical project matches
- Revoked consent: no automatic grant/no consumption; control: otherwise equivalent live consent grants
- Expired local day: no automatic grant/no consumption after boundary; control: same fixture just before the local-day boundary grants
- Replay: second start, reload/restart replay and overlapping second start do not automatically grant again; control: first authorized start grants once with one reservation and terminal event
- Missing/forged owner proof and tampered authorization fields: reject with store unchanged; control: valid proof for the same operation succeeds
- Provider failure after reservation: no rollback or automatic retry grant; control: successful start records CONSUMED while failed start records CONSUME_FAILED, each retaining its burn
- Candidate-scope spoof/additional workspace content: cannot obtain automatic grant using an unrelated approved commit selector; control: actual exact committed candidate grants
Existing regression-control anchors: broker/tests/review-consent.test.ts:270-305,499-517,611-623,646-654,804-827,834-859

## SECURITY

Risk: high — item 2 (consent authorization surface) and item 4 (single-use reservation/async completion)
No new trust root, no caller-controlled self-grant, no weakening host-dispatch/canonical-project checks, no credential disclosure, no manual-gate certification

## Non-goals

Q160 ownership-before-outcome ordering; staging-chain creation for direct commits; floating branch-wide authorization; arbitrary workspace/diff consent; a second consent store or trust root; redesigning provider review lifecycle or owner-proof replay policy; host installation, restart, merge, commit or gate approval

## Assumptions and code corrections

- Assumption: "day" retains P1e local calendar-day semantics, not a rolling 24-hour TTL
- Tier 2 ruling, not assumption: branch-label consent pins tip at recording and moved tip cannot match
- Queue describes requested direct-candidate behavior, not existing capability: current types expose labels only and no-chain starts return no reservation
- Current start already forwards explicit caller consent when no reservation exists; a failed automatic match must not be specified as a blanket rejection of separately authorized native consent
- Current audit has five event kinds, and failed dispatch burns consent rather than rolling back
- roles/tier-4.md was unavailable at the repository root; this specification follows the explicit dispatched D1 brief without claiming verification of that missing document