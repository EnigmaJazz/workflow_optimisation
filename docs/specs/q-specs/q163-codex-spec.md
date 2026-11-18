I re-derived the Q163 specification from clean HEAD 44825b18 on fix/q163-install-guard-untracked using the Codex search agent running gpt-6-luna and a parent source spot-check, without edits, tests, builds, or commits. The queue evidence matches the code: the temporary-index snapshot includes unrelated untracked files, and exactly two production callers exist, with the staging-chain import not constituting a third caller. Implementation, executed validation, and security review remain outstanding; this specification deliberately limits the exception to stageApply and leaves plain applyResult strict.

SPECIFICATION — Q163

Current behaviour anchors
- broker/src/service.ts:3114-3158: hostDivergence snapshots through a separate temporary index with git add -A, then compares host entries with the baseline
- broker/src/gitops.ts:298-310: computeDivergence compares the union of baseline/current paths and reports missing or different OIDs
- broker/src/staging-chain.ts:806-820,827-839: predecessor-baseline and approval/protection checks, S16 refusal, then pinned baseline-to-result patch application
- broker/src/service.ts:2962-2972: other production caller, applyResultOp, refuses divergence against the worker baseline

Acceptance criteria
AC1 — Given an otherwise applicable approved stage, a non-ignored host path genuinely untracked in the real host index, absent from that stage's pinned baseline AND untouched by its pinned B->C delta, does not cause S16 refusal; stageApply returns applied:true and state:APPLIED, records APPLIED, installs the expected stage changes, and preserves the scratch path's contents; host HEAD and real index remain unchanged
Current anchors: service.ts:3135-3158; staging-chain.ts:819-820,827-841

AC2 — An untracked host path the stage would create or write is NOT exempt, even if its contents match the proposed result; application refuses with the existing stage-specific S16 error, including the conflicting path, before host mutation; APPLY_REFUSED is recorded, with no APPLIED event for that attempt
Current anchors: staging-chain.ts:819-820,840-843; gitops.ts:302-310

AC3 — Existing tracked host divergence still refuses even outside the stage delta, including modified/deleted baseline files and real-index tracked additions absent from the baseline; the new exception never treats all baseline-absent paths as untracked
Current anchors: service.ts:3146-3158; gitops.ts:302-310; staging-chain.ts:819-820

AC4 — Baseline membership remains authoritative for guarding earlier stage output: a prior-stage addition can remain untracked in the real index because apply changes only the working tree, but modifying or deleting it before the next stage must still refuse; its unchanged baseline-matching form must permit the next otherwise valid stage
Current anchors: staging-chain.ts:806-810,827-841; service.ts:3150-3158

AC5 — Caller scope is explicit: stageApply receives AC1-AC4 semantics; applyResultOp deliberately retains its current strict treatment of unrelated untracked divergence, its S16 refusal, retained result, and return to RESULT_READY; clean plain applyResult still succeeds
Current anchors: staging-chain.ts:819; service.ts:2963-2972,3084-3087

Required negative tests and positive controls
- Actual broker stageApply path with real Git fixture: create unrelated untracked scratch AFTER pinning baseline/result; prove success via applied:true, APPLIED history, and expected stage-written bytes, while preserving scratch bytes, HEAD and index
- Same fixture with untracked file at a stage-added destination, including identical-result bytes: prove S16 rejection and preserved host bytes/index/HEAD; remove only the obstruction and prove successful apply
- Tracked edit, deletion, and staged addition outside the stage delta: prove refusal and unchanged host; restore the tracked baseline/remove the staged addition and prove successful apply
- Two-stage fixture: change or delete the first stage's added baseline-present file before applying stage two; prove refusal, then restore its baseline bytes and prove stage two applies
- Plain applyResult caller regression: unrelated untracked file still refuses, preserves host and result ref, and restores RESULT_READY; without divergence, prove the result actually applies
- Every refusal assertion includes the expected error and recorded refusal/state, not merely absence of writes; stage history may legitimately gain APPLYING/APPLY_REFUSED, so do not assert unchanged event storage
Existing fixture/control anchors: broker/tests/staging-stage-decisions.test.ts:72-88,130-135,411-421

SECURITY
Risk: high — item 2, broker S16 host-mutation guard; shared-helper changes also require AC5 compatibility proof
- Exception requires ALL three predicates: genuinely host-untracked, absent pinned baseline, outside pinned stage delta; no filename allowlist, blanket untracked suppression, or tracking classification from the temporary index
- Preserve approval/result binding, predecessor linkage, S7/S17/plan-root and unsafe-path guards, preview and git apply --check; no new bypass of an existing refusal
- Required implementation evidence: executed focused tests, full broker bun test, and prescribed compilation check; independent security review before Gate 2; none executed or certified by this specification worker

Non-goals
- Relaxing plain applyResult or generic S16 semantics; automatic reconciliation, force apply, scratch deletion or staging, new configuration/CLI, ignore-policy changes, unrelated guard fixes
- Host installation, broker restart, commits/merge, or agent certification of manual gates

Assumptions
- Stage-only exception is the narrow interpretation of the owner-approved staging scope; deliberately strict applyResult satisfies the explicit permission to leave other callers alone
- Core regression fixtures use non-ignored regular files and otherwise valid approvals; no new ignored-path semantics requested
- roles/tier-4.md is absent at the supplied repository-relative path; specification follows the explicit dispatched D1 constraints instead
