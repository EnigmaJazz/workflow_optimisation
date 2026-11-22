# Q178 D1 design specification — background reviewer capture and gentle-ai 5 compatibility

Status: read-only design, not implementation or deployment approval. No files changed, tests/builds run, authority operations executed, or manual gates certified.
Evidence: current worktree, odd/tasks/q178-relay-background-capture.md, and local gentle-ai tags v4.5.0/v5.0.0. References U4:path:line and U5:path:line mean those tags in ~/ai-workspace/review-src/gentle-ai, not its working checkout.

## 1. Decision and scope

Implement a host-owned, one-shot background-result rendezvous while leaving the provider transport frame protocol unchanged. The relay Task after-hook must cease treating the immediate 2.3.2 response as reviewer output. Preferred delivery is to hold ONLY recognized relay Tasks at their asynchronous after-hook until the bound background child finishes, then replace the tool result with the existing provider-returned opaque output. Non-relay subagents retain normal background behavior.

This is conditional on host proof that an awaited after-hook neither blocks the child nor blocks the event/message delivery needed to finish it. If that is false, do not fake synchronous completion: a separately proven notification-replacement delivery path is required before implementation can ship. A pending marker alone does not solve delivery or authorization.

The required edit surface includes opencode/plugins/lib/reviewer-relay-core.ts AND opencode/plugins-v2/lib/relay-v2.ts AND opencode/plugins-v2/reviewer-relay-transport.ts. The similarly named opencode/plugins/reviewer-relay-transport.ts is the V1 entry and does not wire the running V2 hooks: it only supplies the V1 client/config (30–44). Preserve V1 behavior, rather than putting a V2 event handler only in that file. Actual installer mapping: scripts/secure-launcher-v2.conf:48,51,56.

## 2. Existing flow and security boundary

- Core starts one provider subprocess from tool.execute.before, registers owner/parent/call/agent identity, awaits materialization, and replaces the Task prompt (core:1697–1764). Registry is process-global with instance ownership (1186–1224).
- Child prompt/system isolation is delivered by core:1614–1690, with V2 context conversion in plugins-v2/lib/relay-v2.ts:99–119. Binding currently scans the first eligible parent/agent registration, allowing absent parent identity (core:1541–1564). This is NOT sufficient proof for a newly asynchronous completion; ambiguity must refuse instead of reusing first-match selection.
- V2 after maps subagent output into core completion immediately (relay-v2.ts:81–97). Core claims completing and sends complete(output) at 1809–1831, then deletes/closes the registration. This explains why a background launch stub is wrongly consumed.
- V2 entry subscribes only to created/deleted (plugins-v2/reviewer-relay-transport.ts:74–83); relay-v2.ts:121–129 likewise maps only these events. Neither supplies background completion today.
- startRelay already owns nonce echo, one complete call, finite deadline, frame byte limits, subprocess disposal, and waits for EOF before returning provider result (core:949–1180). Preserve it, not a second raw-input route.
- Complete frame is built at core:791–801; binary/argv/schema at 59–68. Agent alias substitution stays exactly as currently implemented at 778–783: host asi-review-* maps to provider review-* only at the boundary. No provider lineage/target/context/revision/order/lens/subject/materialize/execute token may be rewritten.

## 3. Background lifecycle specification

### 3.1 Registration and identity
Extend each owned registration with explicit launch/bound/waiting/claiming/settled state, a settlement Promise, exact child session identity, and the host-proven initial invocation/turn identity (if host provides one). All mutations remain owner-only. Duplicate plugin instances observe the shared registration, never spawn or claim another provider child.

Bind the child to the originating parent session + tool call + agent using host-owned correlation evidence. Compare launch-result childSessionID against any earlier session.created/context binding. Never correlate by prompt prose, title, nearest timestamp, or unverified child ID from model output. Where the host has no call correlation, permit binding only when exactly one eligible registration exists for the proven parent/agent; otherwise refuse. Do not retain the existing first-match/absent-parent fallback for asynchronous result admission.

Install the completion observation before dispatch or retain bounded observations until the launch child ID is bound, so child completion preceding the after-hook cannot be lost. A context arriving before binding must wait boundedly for authoritative correlation, not bind to an arbitrary sibling. The child must receive the same provider materialization before inference.

### 3.2 Launch stub and parent-visible result
For recognized V2 relay subagents, after(event):
1. Validate parent/call/agent and structured launch child identity against the live registration.
2. Never pass reviewerText(event.result) from the immediate launch stub to relay.complete.
3. Await the registration settlement without holding a mutex or serial event-loop callback needed by the child.
4. On success, replace BOTH result.content and result.output.output with the provider-returned string, as existing relay-v2.ts:94–96 does. On failure project the existing typed relay refusal, never the raw stub, raw child prose, or a success-shaped pending value.
5. Ordinary subagents and V1 synchronous Tasks remain byte-for-byte compatible.

Thus the parent sees either the existing opaque provider capture result/continuation, or a typed refusal. It never sees a claimed capture based on the launch stub. Do not invent a new gentle-ai frame or change provider capture arguments.

OpenCode also sends later <subagent> reports. For these relay-owned sessions the host adapter must prevent raw reviewer text from being independently delivered to the parent. If 2.3.2 offers no verified suppression/replacement point, this remains a shipping blocker: the after-hook replacement alone cannot establish the existing no-raw-result boundary. Ordinary subagent notifications must remain unchanged.

### 3.3 Trusted final capture
Use a verified child lifecycle completion signal only as a trigger to read the bound child's final initial-run assistant response through a host API. An idle event by itself is not final-result evidence. The host adapter must establish completed initial run, correct child/parent/invocation, terminal assistant message identity, persisted complete content, no unfinished tool call/stream, and no cancellation/error before returning raw output to the core.

Do not choose the last text part from an arbitrary message list. Preserve ordered final text bytes without trimming, reformatting JSON, selecting a JSON-looking substring, adding markdown, or merging historical assistant/reasoning/tool messages. Unknown shapes or incomplete pagination/parts refuse. Bound host read/output sizes and operation timeouts before allocation; never log content or bearer-like nonce/context material.

Core synchronously claims the registration before asynchronous reads/completion so parallel notifications cannot both submit. Send exactly one complete frame with the original subprocess's nonce. Only Go admits schema/subject/binding/inspection and stores authority. A structurally complete host message is not an independently approved review.

Repeated idle must NEVER collect later work. The first eligible terminal initial-run observation claims once; a second competing completion before settlement fails closed, not overwrite or retry. After settlement, retain bounded session/invocation tombstone identity so later idle cannot attach to another registration. A duplicate notification after a result has already been delivered cannot undo that capture; it is refused for new admission and cannot produce a second result. Distinguish duplicate plugin delivery of one event (dedup by verified event/message identity) from a new child run; neither may resubmit.

If an intervening user message, new run, ambiguous terminal response, or generation mismatch is observed before capture, refuse. Never wait for a later idle hoping it repairs an invalid first run.

### 3.4 Failure and cleanup
Keep the original 2,700,000 ms total relay deadline (core:126), measured from launch, without extending it for repeated idle/read retries. Every waiter must settle with a typed refusal on deadline, child failure/deletion, parent deletion, cancellation, stream loss, disposal, provider crash or malformed output. Cleanup clears bounded pending observations, ownership references, timers and provider process exactly once. Current session.deleted cleanup keys on parent prefix (core:1523–1536,1607–1611); extend it to explicitly find registrations bound to a deleted child, not merely delete keys beginning with the child's ID.

Do not block the global event subscription while awaiting capture; route short event callbacks into owned bounded work and continue consuming events, with explicit error handling. Stream failure must close affected outstanding registrations, not only log as current V2 entry:81–82 does. No fallback to host_review_capture_result, --input, parent pasted JSON, shell, or alternate reviewer agent.

## 4. gentle-ai compatibility inventory

### 4.1 Unchanged supported ordinary surfaces
The broker command inventory is sdd-runtime.ts:259–591,1455–1610; sdd-service.ts dispatch sites 91–230,1277,1369–1545. There is no capabilities CLI call in those command builders; capability discovery is an operator/native adapter responsibility, not a broker-cached schema.

- review assess: broker 354–391; U4 internal/cli/review_assess.go:145–157 and U5:146–158 have IDENTICAL decision behavior. Medium already returned under_budget without a line threshold in 4.5.0; 5.0.0 corrects misleading comments/removes an unused reason constant, not a newly changed automatic-review threshold. Consume review_due/reason, never reimplement size policy.
- review mode status: broker 395–399; U4/U5 internal/cli/review_mode.go:46 onward; diff is imports only. Preserve raw text tolerant handling and process cwd (executor:806–815).
- review status --contract gentle-ai.review-integration/v2 --agent --next-transition, optional lineage/context/projection/base-ref/committed-only/lenses: broker 410–470; U4/U5 internal/cli/review_facade.go:800–834 and operation registry:115–117. Flags remain supported. Continue from returned next_transition, never infer authority from root action or old serialized repair fields.
- review start: broker 1456–1481; U4/U5 internal/cli/review_operation_contract.go:115. Existing target/evidence/projection/lens/consent/base/overlay arguments remain. Preserve candidate-bound owner consent in sdd-service.ts:1057–1307 and pinned-evidence checks in sdd-runtime.ts:872–990; no upgrade-carried consent.
- review capture-result: broker 1482–1499 and private input staging 1255–1293; U4/U5 operation registry:101. Agent/input/lens/order/target/lineage/expected-revision/repository-context/subject-hash/materialize/preflight sets unchanged. OpenCode provider-injected transport remains its own admission path; an unchanged generic --input flag is NOT permission to use it as fallback.
- capture-unachievable/capture-correction-plan: broker 1500–1514,1526–1538; U4/U5 registry:99,102. Same flags/request hashes/withdraw/correction-lines. No newly invented broker abandon verb.
- capture-refuter/capture-validation: broker 1539–1567; U4/U5 registry:100,103 and internal/cli/review_provider_role_capture.go:62–76. Provider-role parser/materialize/execute implementation diffs are imports only. Broker remains narrower than upstream: it does not expose these roles' raw --input; preserve that restriction.
- acknowledge-approved: broker 1515–1525,1296–1305; U4/U5 internal/cli/review_last_event_closure.go:60–85 unchanged except imports elsewhere. Exact lineage/target/revision/token and correct repository process cwd remain mandatory. Success is acknowledged/burned, not an inferred approval from an idle notification.
- review validate: broker 1568–1585; U4/U5 registry:117; preserve informational/unmanaged behavior, not a delivery gate.
- review recover: broker 1586–1610; U4 internal/cli/review_facade.go:1880 onward, U5:1877 onward; no semantic change in that function in tag diff. Never synthesize successor/recovery authorization.
- review lens-context: broker 505–548; U4/U5 internal/cli/review_lens_context.go:172,223–229, diff imports only. Diagnostic/immutable read primitive, not reviewer execution.

### 4.2 Relay/provider compatibility
U4 and U5 internal/cli/review_opencode_transport.go:23–43,200–225 define the same strict envelope, per-process nonce session and lifetime backstop. Their ENTIRE file diff is /v4 to /v5 imports. U4/U5 internal/cli/review_transport_capability.go:18–31,44–51,115–135 retain the exact gentle-ai.opencode-relay/v2-staged declaration, V2 runtime probe, and opencode_provider_injected transport. U4/U5 internal/reviewerprovider/contract.go:20 retain gentle-ai.provider-transport/v1; reviewer result schemas are unchanged (file diff imports only). Therefore do NOT bump the relay frame schema, add a background flag to it, or change relay env declaration.

Provider contract SEMVER does change from 1.5.0 to 1.6.0: U4/U5 contracts/review-provider-contract/CONTRACT_SEMVER:1. That directory's tag diff is ONLY this line. “Stays 1.6.0” applies across 4.6.0→5.0.0, not across the requested 4.5.0→5.0.0 comparison. No new frame fields follow from that semver bump. Correction-budget policy stays Go-owned: broker forwards correction-lines and provider-issued requests; no evidence in reviewed provider/correction file diffs warrants changing broker budget arithmetic.

### 4.3 Genuine changes and non-required surfaces
- Capabilities contract identifier stays v2 and capabilities schema v2.6 (U4/U5 internal/cli/review_capabilities.go:19–20,45–46), but v2 compatibility.modes loses legacy-v1, legacy_window becomes omitted, and mandatory legacy_v1_target_scoped_read_only is removed. U4:133–143,343–345 versus U5:135–145,345–358. Any external adapter requiring the old fields must update; current broker/relay has no such parser, so do not widen this into an unnecessary broker capability cache. Discover explicitly with review capabilities --contract gentle-ai.review-integration/v2 (U4:154–158; U5:156–160); default is v1, so omission is wrong.
- Legacy review authority is removed, not migrated: U4 internal/cli/review.go:176–208,429–459 contain legacy review-step/review-start; U5 removes them (neighbor at 176 onward and 396 onward). U4 review_facade.go:2323–2332,2363–2385 checks/invalidates legacy; U5:2320 onward,2357 ends with compact load error. Never reinterpret old v1 state as v2, erase it, or automatically abandon Q176.
- Repair changes: U4 internal/cli/review_operation_contract.go:114 admits class/revision/cause/disposition/repository-binding/maintainer-authorization; U5:114 removes those from metadata. U4 internal/cli/review_next_transition.go:286–299,1079–1120 provides classified repair; U5:286–294,1074 onward retains closure-disposition route instead. Neither broker command table exposes repair, so leave unsupported paths fail-closed/operator-owned; do not replay a saved 4.5 classified-repair command on 5.
- Abandon is NOT a new 5.0 verb or newly added expected-revision/maintainer-authorization flags: U4 internal/cli/review_abandon.go:55–64 already has both. U5:62–71 expands semantics to terminal/unreadable/missing state and cascaded successors; U4:80–93 versus U5:87–100 changes output to optional cascaded records. The broker exposes no abandon operation; no addition is needed. Owner alone handles any audited abandonment after new read-only inventory and exact authorization.
- Unrelated/untracked STATUS validation broadens to permit intended_untracked_selection_required collect: U4 internal/cli/review_status_contract.go:517–519 versus U5:503–515. Treat this as a collection request, never default exclusion or fabricated START.
- Go module /v4→/v5 is source import identity only (U4/U5 go.mod:1); TypeScript subprocess consumers do not link it.
- Legacy SDD is ALREADY retired before either tag: broker legacy-sdd.ts:23–36,56–80 detects major<4 and fails closed. All five service operations are gated at sdd-service.ts:91,104,117,206,227. Preserve auto/off/on behavior, add major=5 regression coverage, do not enable SDD or rename SDD dormancy into legacy review compatibility. Their unused argv builders remain dormant (runtime:259–343,550–591). An explicit on with 5 continues to warn and fail at missing upstream commands; do not silently alter that documented override.

Conclusion: no demonstrated mandatory production argv change in these broker files for 5.0.0. Compatibility work is fixtures/regressions, updated operator documentation, and respecting changed native recovery/capability behavior. Do not “adapt” by accepting arbitrary provider operations or removing validators.

## 5. Host proof required before coding the V2 adapter

I cannot confirm 2.3.2 child-idle hook/event or message API names from the available TypeScript sources. Existing source comments describe probes against 2.2.0; installed @opencode/cli/package.json confirms 2.3.2, but contains a binary, not hook implementations. The task document's binary-derived report is useful evidence of background behavior, not a verified public plugin API signature.

The real host must provide sanitized source/type excerpts or a fixture proving:
1. Exact public child idle/status/job-report event name, payload fields, subscription API, ordering and error semantics; whether initial idle and later-work idle have distinct invocation IDs.
2. Exact structured subagent launch result shape and child/parent/tool-call/agent correlation, including created/context-before-after races and concurrent same-agent calls.
3. Exact child messages/final-response read API, pagination/part ordering, terminal finish/error/cancellation fields, and persistence-before-idle guarantee.
4. Awaiting execute.after keeps the child/events progressing and delays parent tool delivery without deadlock or parent timeout.
5. The specific supported interception point that suppresses/replaces raw <subagent> reports for only registered relay sessions, including late duplicate reports.
6. Child delete/cancel/stream-close/dispose propagation and subscription teardown behavior.
Do not invent session.idle/session.status hooks or ctx.session.messages signatures. If any of (1)–(5) is unavailable, keep the relay refusing and return an upstream integration gap, not a best-effort capture.

## 6. Verification plan (not executed here)

Implementation owner observes RED→GREEN for stub-before-result and repeated-idle tests before changing behavior. Use dependency-injected fake host events/read client/subprocess; no network, dependencies or real authority mutation in unit tests.

Extend broker/tests/v2-reviewer-relay.test.ts, reviewer-relay-transport.test.ts, reviewer-relay-prompt-delivery.test.ts and reviewer-relay-quiet.test.ts to assert:
- stub triggers zero complete frames; bound terminal message later triggers exactly one same-nonce frame; parent receives only provider output after EOF;
- event before after, context/created races, interleaved lenses and concurrent same-agent calls cannot cross-bind;
- initial partial/streaming/tool-only/nonterminal message cannot admit, and later idle cannot rescue it;
- duplicate notification/duplicate plugin/duplicate after, second run, wrong child/parent/call/generation and stale tombstone never resubmit;
- timeout, deleted child AND parent, stream failure/disposal/provider exit/malformed/oversize frames settle/refuse and leave no orphan registry/provider process;
- raw job report is suppressed for relay children but ordinary subagents remain unchanged;
- all current isolation, canonical-root/allowlist/env/argv/frame bounds, role mapping, refuter and validator tests remain intact.

Extend legacy-sdd-dormancy.test.ts and relevant sdd-runtime/review-start/ack/scoped-flags tests with major 5, U4/U5-compatible argv fixtures, changed capability fields as operator/native evidence, preserved consent/pinning, unchanged capture restrictions and exact acknowledgement. Add differential checks against old adapter behavior for V1 and non-relay V2 calls sharing edited functions (stdout/result/errors unchanged). Do not run tests from git history inside committed regression tests.

Implementer runs focused tests, full cd broker && bun test, and project-required bun build --target=bun src/main.ts; this review ran none. Gated host fixture must be explicitly enabled only on an authorized host and record actual executed/skipped results; exact new gated command belongs to implementation, not an invented runnable instruction here.

Owner cutover order:
1. Review S17 diffs; pause new native reviews and arrange a safe restart window; record Q176 binding/status without mutating it.
2. Run approved broker tests/build before live deployment. Owner upgrades shared binary with brew upgrade gentle-ai, confirms 5.0.0 and runs gentle-ai sync; do not run reviews in the mixed-version interval.
3. From the owner-approved checkout, bash scripts/install-user-files-v2 (dry run), then bash scripts/install-user-files-v2 --apply; verify deployed V2 entry, adapter and shared core exact bytes. Installer stages fragments, never merges/restarts (scripts/install-user-files-v2:3–10,64–85). Reconcile sync-installed transport versus asi-review transport and preserve disjoint agent sets and host_review_start ask.
4. If broker changed, deploy its reviewed build/config per existing procedure; restart sandbox-broker, then secure-opencode-v2.service (docs/upgrades/opencode-v2-install-checklist.md:105–108). Even unchanged broker should be restarted during this upgrade window to re-resolve startup version state.
5. Verify effective permissions and plugin loading after restarts; owner runs documented bun scripts/check-v2-stack.ts and the new 2.3.2+5.0 gated relay fixture. Manually reject then approve candidate-scoped consent; verify no admission before final child output, one capture per slot, provider result-only parent delivery and exact acknowledgement.
6. Re-query Q176 with its retained native binding on 5.0.0. Use only newly issued continuation; do not restart/abandon/recover/ack automatically. A transport code fix does not prove that earlier attempted slot remains reusable. Q176 merge remains held until actual native review outcome and owner policy permit it.
All live install/restart/consent/manual gates belong to the USER; this plan certifies none.

## 7. Ordered slices and Tier 4 SECURITY brief

One feature, ordered slices, not an all-at-once broker rewrite. Keep old frame compatibility with 4.5.0 throughout the source switchover (same transport implementation), but target deployment acceptance is 2.3.2+5.0.0; a binary downgrade alone cannot fix the background host semantics.

S0: owner/host read-only API proof, no source budget. Gate S2 on the six facts above; no invented hooks.
S1: provider-compatibility fixtures/legacy major-5 tests and upgrade notes, ~160–240 authored changed lines; no new broker runtime operations. Risk items 2/3/5 where operational security/contract/deployment guidance changes.
S2: one coherent background lifecycle unit: core rendezvous + V2 adapter/wiring + focused regression tests, ~300–400 authored changed lines forecast; if safe implementation exceeds it, split preparatory one-shot core abstraction (behavior-preserving, tested) from V2 activation, not code from tests. Risk items 2 (authority/relay boundary), 3 (shared host/provider contract), 4 (background ordering/dedup). V1 entry only changes if actually required.
S3: failure/notification/end-to-end host fixture and exact cutover docs, ~180–280 authored changed lines; tests/security or acceptance only if authorized. Risk items 2/3/4/5. Do not claim these can be independent parallel writers when they rely on S2 APIs.

Budgets count additions+deletions, not a reason to omit security tests. Total forecast ~640–920 lines; coordinator/owner must resolve reviewable delivery boundaries before commits; this worker commits nothing. SECURITY reviews each actual slice, especially all S17 changes, before manual commit/install. Required review concerns: cross-session capture, initial-vs-later-run provenance, nonce reuse, free-form host injection, partial output admission, duplicate/cancellation races, leaked raw notification text, bounded memory/process lifetime, authority preservation on upgrade, and no implicit recovery/consent. Independent verification follows implementation checks; reviewers do not replace user-owned gates.

## Key Learnings
1. The active V2 relay wiring lives under plugins-v2, not the similarly named V1 entry.
2. The provider transport wire implementation is unchanged between gentle-ai 4.5.0 and 5.0.0.
3. Both examined tags already disable automatic medium-risk review regardless of changed-line count.
4. Idle notifications alone cannot establish final initial-run reviewer-result provenance.
