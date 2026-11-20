# Q164 Codex spec (msg_c2efd57646dc, dispatch ctx_9e661cbde5d3, sandbox master 0be992d, 2026-11-20)

I inspected Q164 at master 0be992d without editing files or running tests. The core hypothesis is confirmed: a successful initial export proof skips the export-only state transition, although the idle releaseProofOnly optimization itself applies only to RESULT_READY records. The specification below is complete; implementation, observed RED/GREEN evidence, and user-owned security review remain outstanding.

Acceptance criteria

1. Confirmed cause and scope: sweepIdle routes stale SANDBOX_ACTIVE records to finishOrReleaseActive (broker/src/reaper.ts:460-467); removeWorkerVerified checks proof first and only exports/transitions when that proof fails (broker/src/service.ts:5709-5737). A clean worker already at its durable exported tip therefore reaches releaseWorker without transitioning (service.ts:5751-5761), and successful reaper cleanup writes workerName, workerState and reapedAt but not state (reaper.ts:698-704). The RESULT_READY-only optimization at reaper.ts:687-691 is not necessary to trigger this ACTIVE defect.

2. After a confirmed reaper release of a SANDBOX_ACTIVE session with an existing durable resultRef, the persisted record is RESULT_READY, workerName is cleared, workerState is DESTROYED, and reapedAt is set. Apply this invariant to successful reaper releases sharing finishOrReleaseGuarded, not just a specially patched idle entry point. Preserve the existing lifecycle claim and fresh-record/identity checks; never overwrite a different concurrent lifecycle state.

3. The clean-at-exported-tip path remains export-free: no prepare/export invocation, no new result commit or rewritten resultRef/resultBaseline, no baseline substitution, and no changes to unrelated session metadata. Release still requires the existing clean-tree, matching worker HEAD/exported commit and confirmed removal proofs. Use the existing legal SANDBOX_ACTIVE -> RESULT_READY transition semantics (broker/src/state.ts:50), not consumer-side acceptance of SANDBOX_ACTIVE.

4. Exercise the full causal regression through sweepIdle and then buildSandboxResultInstallOp/the host_sandbox_result_install dispatch. Seed a stale active session, live named worker, same approved project, valid canonical resultRef, pinned resultBaseline, clean worker HEAD matching the exported result commit, and a nonempty safe result diff. Before the fix, the release succeeds but install rejects with "cannot install result: sandbox session <id> has no B→C result" (service.ts:4368-4372); after the fix, the persisted record is RESULT_READY and an otherwise properly authorized, approved install using the matching expectedResultCommit succeeds. Assert the intended result files are installed, unrelated files and index are unchanged, no worker is reactivated, and no prepare/export occurs. A test that manually changes the state before calling install does not satisfy this criterion.

5. No result is invented: a session with no resultRef is not promoted or given synthetic refs/baselines merely because cleanup is attempted. If proof/export fails and no new durable result is produced, preserve its active state, worker ownership and allocation and refuse install. This does not prohibit the existing successful export path from creating a genuine result for an initially result-less session.

6. Preserve the export path: when initial proof fails for exportable dirty/new-tip work and prepare succeeds, persist the newly exported resultRef and pinned resultBaseline, transition to RESULT_READY, re-prove, and release as before. If export succeeds but removal fails, keep its genuine readable result and the live worker/allocation; do not falsely stamp DESTROYED or successful reaping.

7. Preserve established RESULT_READY/RETAINED/APPLIED behavior and repeated-sweep idempotence: no state downgrade, duplicate removal, repeated export or duplicate allocation release. Keep existing successful-release action/count semantics unless correcting the session state itself inherently requires otherwise.

Required negative tests (each with a positive control)

N1. State-gate boundary: an active result record that has not undergone the qualifying release still refuses install with the existing no-B→C state error; positive control: the same valid fixture after sweepIdle is RESULT_READY and installs under AC4. This prevents widening RESULT_READABLE_STATES (service.ts:4194-4198).

N2. Absent result: active session with no resultRef and a failing prepare remains active, uninstalled and unreleased, with unchanged worker/allocation and no invented resultBaseline; positive control: successful prepare creates a real result and transitions/releases under AC6.

N3. Unsafe release: unreadable worker status, failed export, or failed post-export proof must not destroy the worker or clear its allocation; positive control: readable clean status and matching exported HEAD permit release. A dirty or mismatched HEAD must not take the no-export shortcut; positive control: successful export followed by matching re-proof transitions and releases.

N4. Removal failure: valid existing result plus failed worker removal must not produce successful-reap cleanup fields or drop ownership/allocation; positive control: successful removal clears worker identity, records destruction/reapedAt and leaves RESULT_READY. For a newly exported result, failure must retain its already-earned RESULT_READY state rather than rolling it back.

N5. Lifecycle contention/identity: a held lifecycle claim or changed worker identity skips cleanup without rewriting the record; positive control: the uncontended unchanged identity performs the qualifying transition and release.

N6. Consumer guards: after promotion, wrong project, out-of-namespace resultRef, malformed pinned baseline, or mismatched expectedResultCommit still refuse install without host worktree/index mutation; positive control for each: correct that one field in the otherwise identical authorized fixture and installation succeeds. No test may bypass authorization or approval to obtain the positive control.

N7. Idempotence/state preservation: a second sweep of the released workerless record performs no further removal/export/allocation decrement; positive control: the first qualifying sweep releases once. Existing already-readable states must not regress; positive control: their existing permitted result consumption remains available.

SECURITY

Risk: high, broker lifecycle (security and concurrency boundaries). Preserve S13 session isolation, S14 fail-closed proof/export/removal handling, S15 controlled result integration, and existing S7/S16/protected-path checks and install approval boundaries; result readability is not permission to install, apply or commit. Preserve namespace/project binding, expected-result identity, pinned-baseline validation and atomic validated state persistence; do not relax result consumers to compensate for a lifecycle error. broker/src/** is S17-protected: this is a specification only, and any implementation requires explicit owner review before application; Gates 0–10 remain user-owned and are not certified here. Never log credentials, change live configuration, install anything, or execute project code on the host as part of this fix.

Non-goals

No repair/migration of records already reaped before this change, no global reconciliation, new lifecycle states, new APIs, telemetry framework, ref/baseline redesign, consumer allowlist expansion, automatic install/apply/commit, or unrelated reaper-count cleanup. No changes to host_review_materialize are required to fix the demonstrated lifecycle defect.

Assumptions

The supplied incident record and successful materialization are reported evidence, not independently replayed observations; the causal path above is verified statically at 0be992d. The result is an existing broker-produced durable export with a valid pinned baseline, and all unrelated install authorization, approval, path, and commit-identity prerequisites are satisfied in the success fixture. "No result is unchanged" means no synthetic promotion in the absence of an existing or newly successfully exported result, not disabling legitimate export. The implementer must run and report deterministic RED then GREEN using the existing broker bun:test seams (broker/tests/reaper.test.ts and broker/tests/service-sandbox-result-install.test.ts); no tests or builds were run by this specification worker.
