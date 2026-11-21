# Q167 — commit identity at the advance-consent boundary

Source: Codex D1 `ctx_c2bdad35bf35`, worker_done msg 752 (`msg_4024b803dd80`), run `run_4a65894b5aa7`, 2026-11-21.
Baseline: 096549b390cd711355728e56167de2b8092bfbbc; branch fix/q167-consent-commit-identity. Read-only D1 specification; no implementation or test execution.

## Recommendation
Require provider-owned commit binding at START, or a provider-authenticated frozen-commit readback immediately after START. Do NOT treat a second HEAD read as a complete Q167 fix: it detects a persistent A→B move but cannot detect A→B→A across the provider freeze. With the presently verified surface there is no demonstrated sound successful broker-only path. The narrow sound fallback is to refuse advance-granted pinned starts when frozen commit identity cannot be established; retaining an ordinary interactive review as a separately consented operation is possible, but is a product decision, not a transparent substitute.

The requested D1 investigation is complete. Implementation cannot be specified against an invented provider flag or JSON field: first obtain a published provider contract that binds/exposes the frozen HEAD commit. No provider repository change or upstream report is authorized by this task.

## Verified behavior (file:line)
1. Consent DOES already record A. broker/src/review-consent.ts:205-229 stores candidate on the day-scoped ConsentRecord; :159-193 gives consumption events candidate plus lineage; :237-254 gives the reservation its candidate and arm. Branch selectors become {kind:"commit",sha} at :588-593 and :1160-1161; branchName is annotation only. Legacy branch-shaped records remain accepted for compatibility (:52-57).
2. broker/src/review-consent.ts:985-1030 matches server-resolved identities, burns consumedAt and appends RESERVED with candidate. :1084-1105 appends CONSUMED with lineage or CONSUME_FAILED without refund. Thus A and the provider lineage are associated in the audit store, but that association is not proof that the provider froze A.
3. broker/src/sdd-service.ts:601-626 resolves HEAD^{commit} and clean tracked state at the canonical root; :644-665 reserves the matching record and returns resolved.head. :769-823 checks the head again and passes internal pinnedHead plus consent:"granted". If it moved at that early checkpoint the existing path records failure and proceeds interactively (:773-791).
4. broker/src/sdd-runtime.ts:885-907 checks HEAD before preflight, then dispatches START. :924-930 resolves pinned^{tree}; :987-1005 checks provider target/evidence against that tree. The code explicitly documents equal-tree indistinguishability at :910-912. Q168 checks requested versus negotiated base commit at :1007-1029. Internal pinnedHead is removed before argv construction at :1108-1121. No post-START commit check exists in this flow.
5. broker/src/sdd-service.ts:825-880 handles runtime exceptions before ownership recording; ownership recording precedes terminal consent completion. broker/src/advisor-lineages.ts:59-64 and :126-146 store session, agent and project, NOT the reviewed commit. Capture ownership/revision checks are in sdd-service.ts:290-366; all capture operations use gateCapture, including acknowledge at :951-960.
6. Installed executable is the stripped ELF at /home/linuxbrew/.linuxbrew/Cellar/gentle-ai/4.5.0/bin/gentle-ai (Homebrew receipt identifies stable 4.5.0). Its read-only start/status/inspect-authority --help showed no expected-head/commit binding flag. START advertises target-evidence as v1:kind:projection:base_tree:candidate_tree:paths_digest. Status offers base-ref/base-tree, not a frozen candidate commit selector. A base commit is NOT the candidate commit.
7. Actual inspect-authority returned schema gentle-ai.review-authority-inspection/v1 with complete:false, valid:false, 32 unreadable_compact_state diagnostics and zero loaded entries. That is unavailable evidence, not proof that every current provider output lacks a commit field. No START was run and no fresh status/authority was created.
8. Read-only historical frozen-state inspection supports the tree-only limitation, but is NOT current authenticated provider truth. In <git-common-dir>/gentle-ai/review-transactions/v2/review-28aa9db51cce58a1/review-state.json:9-16, snapshot kind base-diff carries base_tree/candidate_tree/digest; :156-165 has worktree_identity, target_identity and selector.base_ref, with no candidate HEAD commit. Other inspected base-diff records likewise had no commit/head/provenance scalar path. The installed provider could not validate these records, and its implementation source was not available in the installed package. Therefore an exhaustive assertion about every 4.5.0 output is NOT established.
9. Existing test broker/tests/sdd-runtime.test.ts:1592-1665 documents and tests tree pinning; :1719-1754 models a content-changing move, not equal-tree different commits. broker/tests/review-consent.test.ts:2230-2252 covers movement before dispatch. Neither establishes Q167.

## Rule
A = broker-resolved commit covered by the reserved consent arm. A granted direct START may be accepted only if the provider freezes that exact commit object, not merely A's tree. Continue using the existing server-resolved pin; never accept a client-supplied commit as proof.

Preferred provider contract: freeze one resolved HEAD commit, compare it with broker-supplied A, and derive candidate tree from that same resolved immutable object. Refuse before creating usable authority when different. Merely checking HEAD and then separately snapshotting HEAD inside the provider still races.

Alternative contract: the provider exposes the actual frozen commit in its bound START result or exact-lineage immutable authority readback. Before returning success, recording lineage ownership, marking external-lens lineage, or appending CONSUMED, the broker validates that authenticated value equals A. Missing, malformed, unreadable or mismatching frozen identity is a typed refusal, with CONSUME_FAILED for the original arm and no refund. Provider-side authority may already exist: broker refusal does not imply provider invalidation. Use only a documented provider-issued invalidation/abandon transition if one exists; do not invent cleanup commands or mutate provider state files.

A post-START HEAD^{commit} comparison is only a mitigation. Sequence A at precheck → B with identical tree at freeze → A before postcheck passes both checks. Rechecking at capture/acknowledge repeats the same weakness. A broker-local mutex or cooperative Git lock does not exclude an independent ref writer. Therefore this mitigation cannot satisfy the full provenance requirement without an explicitly accepted weaker threat model.

If immutable identity cannot be obtained, fail closed BEFORE sending advance-granted consent rather than knowingly creating unbound authority. This safely prevents automatic consumption but does not satisfy the requested same-commit success control; Q167 remains open until the provider prerequisite exists.

Error: use existing SddRuntimeError, code "internal" (broker/src/sdd-runtime.ts:176-183), for runtime identity mismatch/unavailability; proposed fixed messages: "frozen review commit does not match the consented commit" and "cannot establish frozen review commit identity". Keep ValidationError for malformed caller/internal pin inputs. Do not repurpose capture_revision_mismatch: provider revision is not a Git commit.

## Edit surface
For the eventual supported provider contract:
- broker/src/sdd-runtime.ts — runReview/bindPinnedReviewStart/reviewStart and, only if needed, one private provider readback helper. Preserve argv-vector spawning and negotiated tokens.
- broker/tests/sdd-runtime.test.ts — identity-aware provider seam and controls.
- broker/tests/review-consent.test.ts — service-level reservation, ownership and audit assertions using a real executor seam rather than a fabricated success-only runtime.
- docs/config-manifest-host-tools.md — concise statement of direct-consent commit identity, refusal, and provider prerequisite.

No consent-store or ownership-store schema change is needed for START-time rejection. Existing service catch ordering already prevents ownership and CONSUMED on a thrown runtime refusal; modify broker/src/sdd-service.ts only if the final verified provider API requires the check at that layer instead.
No plugin, wire flag, scripts, staging chain, profile or installed configuration change. Provider implementation paths cannot be named without authorized source access and a separate provider task.

## Tests
Required future RED, then GREEN through public broker/runtime entry points; this worker ran neither:
1. Build A and B with DISTINCT commit IDs but IDENTICAL tree IDs, using an amended-message or different-parent commit fixture. Assert A!=B and tree(A)==tree(B) so the test cannot accidentally exercise the old content-change defense. Reserve consent for A, return A at all existing early probes, switch to B at provider freeze. Expect typed refusal, no accepted lineage result, no ownership/external marker, RESERVED then exactly one CONSUME_FAILED, consumedAt still set, no CONSUMED and no second spend.
2. Control: freeze A itself under identical inputs; exactly one START, unchanged negotiated target/evidence/base, ownership recorded, one CONSUMED naming the returned lineage and candidate A.
3. ABA adversarial control: freeze B, restore live HEAD to A before post-START reads; still refuse using frozen identity. This distinguishes a real fix from an extra HEAD probe.
4. Missing/malformed/unavailable frozen identity and readback timeout/truncation/nonzero exit refuse fail-closed without terminal success/audit duplication. Provider-side pre-freeze rejection must not create usable authority; post-freeze refusal must explicitly distinguish provider artifacts left behind from broker acceptance.
5. Preserve Q168 base mismatch refusal and alias-equal base control, Q172 omitted-base zero-spawn/zero-reservation refusal, existing content-changing target-evidence refusal, ordinary unpinned argv, no-match interactive path, and chain-path consent/staged review behavior. Do not add a global HEAD check to capture or acknowledge: an immutable review of A must not become a review of B merely because live HEAD later moves.
6. On a rejected lineage, capture-result, materialized capture, advisor relay and acknowledge must remain refused through existing ownership gates. Do not create an owner record first and try to revoke it afterward.

Use dependency-free bun:test fixtures and existing SpawnFn/git seams. Implementer runs focused tests plus the ordinary broker suite; no gated/manual suite is self-certified. Cross-process provider semantics require provider-owned tests as well; a mock alone cannot prove atomic freezing.

## Risks
Risk: item 2 (consent/security boundary), item 4 (HEAD/freezing race), and item 3 if a published provider contract is changed.
A tree hash cannot prove commit provenance. Historical raw authority is diagnostic only, not an acceptable new broker parser dependency. Current inspect-authority evidence is incomplete. Provider-side changes require separate authorization and published-contract verification; fail-closed automatic-consent refusal changes availability and needs owner agreement. A post-START check can stop broker acceptance but cannot undo provider side effects already performed.

## SECURITY
HIGH provenance gap remains; no implementation was performed and no manual gate was certified. Commit A is recorded today, but the frozen tree alone cannot attest A's history. Do not weaken owner-proof checks, single-shot burns, Q168, Q172 or staged-chain isolation; do not log credentials or alter live host configuration. No files, tests, builds, commits or external reports were produced.

## Tier 2 addendum (2026-11-21): owner decision — option 1, mitigation now, full fix parked

Owner, verbatim: "I agree with 1 unless gentle ai 4.6.0 has resolved this". Checked the v4.6.0 release notes: no commit binding, target-evidence or provenance change (only "the review provider contract advances to 1.6.0 … revised orchestration and routing guidance"). So option 1 applies.

**Scope of this unit (the accepted weaker threat model):**
- After the provider START returns on the advance-granted pinned path (`bindPinnedReviewStart` / `reviewStart`), re-resolve `HEAD^{commit}` at the canonical root with the existing git seam. If it differs from the pinned commit A, throw `SddRuntimeError` (code "internal") with the fixed message "frozen review commit does not match the consented commit". If the read fails, throw "cannot establish frozen review commit identity". Both happen BEFORE the service records lineage ownership, marks external lenses or appends CONSUMED; the existing catch ordering (`sdd-service.ts:825-880`) must then give exactly one CONSUME_FAILED, no refund, no ownership.
- Tests (RED first): spec Test 1 (distinct commits, identical trees: persistent A→B move at freeze; assert A!=B and tree(A)==tree(B)); Test 2 (same-commit control); Test 4 limited to a failing HEAD read; Test 5 preservation (Q168, Q172, content-change refusal, unpinned argv, no-match interactive path, chain path; NO HEAD check added to capture/acknowledge); Test 6 (refused lineage stays refused by the ownership gates).
- Spec Test 3 (A→B→A) is NOT required: it is the documented residual. Add one test that pins the residual explicitly (A→B→A is accepted by this mitigation) with a comment naming Q167's parked provider prerequisite, so a future provider fix flips it deliberately.
- Docs: `docs/config-manifest-host-tools.md` states the post-START commit check, its refusal, and the residual.
- No plugin, consent-store schema, staging-chain, scripts or config change. Provider-side authority left behind by a refused START is not cleaned up (no invented cleanup).

**Parked (residual):** a full fix needs a gentle-ai contract that freezes or reports the commit object. Raise upstream only with owner authorization.
