# Q178 D1 specification r2 — plugin-owned execution of the real reviewer agents

Status: read-only design; statically supported Route A, NOT live-certified or deployment-approved. Supersedes r1's Task-after-hook rendezvous, not its authority/isolation requirements. No edits, tests, builds, servers, installs, review lifecycle operations, or manual gates were performed.

## 1. Decision

Implement Route A by replacing execution of recognized reviewer Task calls at the tool-definition boundary, before the built-in subagent executor can create a Job. The plugin creates one fresh child session using the exact requested asi-review-* agent, prompts that session through the host's ordinary session runner, obtains its terminal first-run assistant output, and completes the already-open one-shot Go relay. The built-in subagent executor is NEVER invoked for those calls.

Keep the parent's existing Task abstraction: OpenCode V2 calls it subagent with {agent,description,prompt}. Prefer wrapping that existing tool's execute function through ctx.tool.transform/editor.update rather than adding a differently named tool. This preserves provider-issued Task dispatch and ordinary task permissions without requiring parent orchestration to discover a new tool.

Verdict: the installed public operations and binary implementation make Route A a credible implementable route; it is NOT disproven by S0. Its production acceptance remains conditional on the small live probe in section 7. In particular, static evidence is not proof of no hidden reports, runner progress while the parent waits, final projection persistence, or effective configuration equality on this running host.

Non-negotiable: the real asi-review-risk/resilience/readability/reliability/refuter/validator definitions run the review. No ctx.aisdk/provider generate call, session.generate convenience call, copied agent configuration assembled as a standalone model request, generic agent, changed model, or reduced reviewer prompt is an acceptable substitute.

## 2. Evidence and API inventory

Path key:
A = ~/.local/share/opencode-v2/openchamber/node_modules/@opencode
D = A/client/dist/promise/generated
B = ~/.local/share/opencode-v2/prefix/node_modules/@opencode/cli-linux-x64/bin/opencode
C = opencode/plugins/lib/reviewer-relay-core.ts
V = opencode/plugins-v2/lib/relay-v2.ts
E = opencode/plugins-v2/reviewer-relay-transport.ts
U4/U5 = v4.5.0/v5.0.0 in ~/ai-workspace/review-src/gentle-ai

Binary citations below are exact embedded implementation labels/fragments, not execution evidence and not source-line claims.

### 2.1 Creating and running the real named agent

D/types.d.ts:4259-4287 declares SessionCreateInput with id?, parentID?, agent?, model? {id,providerID,variant?}, location?, metadata?, permissions?. D/client.d.ts:241 and :252 expose session.create and session.prompt. D/types.d.ts:4340 onward defines prompt input {sessionID,id?,text,files?,agents?,skills?,metadata?,delivery?,resume?}; the result is SessionInboxUser, NOT the final assistant response.

B's actual plugin Promise facade exposes:
session.create:r(k["session.create"],e.session.create)
session.prompt:r(k["session.prompt"],e.session.prompt)
session.get, session.context, session.wait, session.interrupt and session.remove through the same adapter.

B's host plugin facade routes create to IH.create({id,title,agent,model,metadata,permissions,...parentID-or-location}); this is not merely a signature from the HTTP client.

B label Session.create:
- looks up an existing supplied parentID and refuses a missing parent;
- takes the parent's location when parentID is supplied;
- publishes Session.Created with agent:y.agent and model:y.model;
- uses permissions:y.permissions??fH?.permissions and metadata:y.metadata??fH?.metadata;
- returns the resulting session.
There is no Job.start in this inspected create implementation.

B label Agent.select:
if(l!==void 0)return{id:l,info:L.get().agents.get(l)}
The named selection does not reject mode:"subagent" or replace it with the primary/default agent. SessionContext.select calls L.select(R.agent), refuses absent info, merges the selected agent's permissions with session permissions, and builds tools through g.snapshot(iH,P). SessionContext.load passes the selected agent into ordinary runner model/request preparation. Agent.Info exposes model, request settings, system, mode and permissions (A/schema/dist/agent.d.ts:12 onward).

B label SessionRunnerModel.select first honors explicit session.model, then the named agent's configured model/variant, then FALLS BACK to a default model if the agent model is unavailable. Consequently "agent:<name>" alone is insufficient for the owner's no-degradation guarantee. Pin the child's explicit session model to that resolved agent definition's configured model and variant, without substituting a different model; an unavailable explicit model throws rather than falling back. Verify effective model/variant immediately before inference and again on the completed assistant message. Account for experimental.model.resolve hooks: they can rewrite even the selected reference.

B label Session.prompt admits one user inbox item, then a.wake(sessionID) unless resume:false. It returns that admitted item; it does not await review completion and does not call Job.start in this implementation.

Important permission gotcha: do not omit permissions blindly. Direct child creation otherwise inherits parent session overrides, which may differ from the built-in reviewer policy. Use explicit empty session overrides only if owner probe proves the agent's full effective policy then equals the intended reviewer definition; otherwise supply the exact established reviewer session restrictions, never parent allow rules or a manufactured permissive policy. This is an equality/security gate, not permission to relax anything.

### 2.2 Exact proposed host calls

The following are the host operations, not an assertion that current in-repo narrow V2Context already types all of them:

1. await ctx.tool.transform(editor => editor.update("subagent", definition => { save original execute once; replace execute with selective owned executor; preserve input/options/description and non-relay output contract; }));
2. await ctx.agent.get({agentID:requestedAgent}) to resolve the real location-scoped agent definition. The Promise facade has get:r(E["agent.get"],e.agent.get). D/types.d.ts:4201 onward declares agentID and optional location; normalize/validate its actual facade return shape in the probe, rather than assuming the HTTP {location,data} envelope applies unchanged.
3. const child = await ctx.session.create({parentID:parentSessionID,agent:requestedAgent,model:resolvedAgentModel,permissions:verifiedReviewerSessionOverrides});
4. Bind child.id to the exact parent/tool context id and registration BEFORE waking it.
5. const input = await ctx.session.prompt({sessionID:child.id,text:providerMaterializedPrompt,resume:false});
6. After storing input.id and installing all state, call the same prompt with the same id and resume:true ONLY IF inbox reconciliation/idempotent wake semantics are proven; otherwise use the simpler single prompt call with default resume and preinstalled observation, binding the returned input.id before admission. Do not invent a ctx.session.resume method: it was not exposed in the inspected facade.
7. await ctx.session.wait({sessionID:child.id}) as a bounded wake/read trigger where its race behavior is proven; then await ctx.session.context({sessionID:child.id}) for persisted message projection. B Session.wait awaits a.awaitIdle; idle alone is not success.
8. On cancellation, await ctx.session.interrupt({sessionID:child.id,resume:false}) with bounded cleanup; do not use remove as an automatic substitute for interruption or delete audit history.

Implementation preference for step 5-6: ONE prompt call with default resume, preinstalled observation and an initially unadmittable response until returned input.id is bound. No two-call prompt protocol should be added merely to avoid writing a race-safe state machine.

The plugin facade exposes session.context:r(k["session.context"],e.session.context). D/types.d.ts:4468-4474 specifies input {sessionID} and SessionMessageInfo[]. It is NOT ctx.session.messages. The HTTP client additionally exposes message.list({sessionID,limit,order,cursor,type}) and session.message.get({sessionID,messageID}) (D/client.d.ts:138-140,276-278; types:4514 onward,4887 onward); this does not prove ctx.message.list exists. Prefer the actually exposed session.context facade, gated on proof it contains the persisted final response without compaction/truncation. If it cannot satisfy bounded exact final readback, extend the host through a documented supported read API; do not guess a plugin method or silently switch to unapproved HTTP access.

### 2.3 Why no Job/report should exist

B Job.prepareSubagentReport requires an existing entry Ce in r.jobs, Ce.isBackgrounded, a notificationID and Ce.recovery.kind==="subagent"; otherwise returns mode:"none". Job.recordSubagentReport stores that job/recovery-derived output. S0 established synthetic steer delivery is downstream of these paths.

Direct Session.create and Session.prompt above establish a child and wake its runner without registering the built-in subagent Job. Parent linkage alone is not job registration in those inspected implementations. This explains WHY Route A avoids the defective reporting path; it is not an attempted suppression race after delivery. Confirm initial and later-round no-report behavior live before claiming the boundary.

## 3. Parent Task dispatch and visible outcome

### 3.1 Replace executor, not after-hook

B's Promise tool facade exposes editor.list/get/add/update/remove through ctx.tool.transform; update wraps Promise execute back into the host effect implementation. Its fragment includes update:(t,i)=>s.update(t,(l)=>{let m={...l,execute:L(l.execute)};i(m);Object.assign(l,m,{output:m.output,freeform:m.freeform,options:m.options,execute:(P,W)=>Q(m,P,W)})}).

A/schema/dist/tool.d.ts:23-35 gives trusted context.sessionID, agent, messageID, id and optional cancel. Existing V2 plugin registration is demonstrated by opencode/plugins-v2/sandbox-tools.ts:39 onward and v2-adapter.ts:59-64.

Wrap only tool name subagent. For input.agent outside the six exact asi-review-* names, call the saved original executor with the ORIGINAL input/context and return its result unchanged. For those six names, validate provider binding and caller authorization, then run the owned executor; never call the original. Missing/malformed relay bindings refuse, not pass through.

A before-hook that rewrites prompt cannot prevent the built-in Job. Throwing there prevents launch but cannot safely turn the refusal into a successful provider result. No supported before-hook short-circuit/result-replacement facility was found. Therefore r2 does NOT propose intercepting by before-hook alone or creating an ordinary Task and cancelling its report later.

Use the existing hook for preparation only if necessary during refactoring; recognized after-hooks must not complete the same registration a second time. Prefer an explicit core owned-invocation API for begin/bind/complete/close, reused by V1 hooks and the V2 wrapper, with V1 unchanged. Do not make the wrapper start a second relay from a prompt already materialized by before.

Preserve the existing permission and routing gates ahead of execution. Wrapping the original name avoids a newly registered tool bypassing task admission. Verify transform precedence and duplicate-plugin wrapping; only one instance owns the registration/executor, never nested independent captures.

### 3.2 What the parent sees

The original parent tool call stays pending until the reviewer terminal result is admitted by Go and provider EOF/exit checks finish. Its content and all result output text fields contain ONLY the existing opaque provider result/continuation, or the existing bounded typed relay refusal. No launch stub, raw reviewer JSON/prose/reasoning, provider materialization, nonce, or success-shaped pending marker reaches the parent.

Preserve the host's tool Result schema when wrapping: if the current subagent output schema requires a structured envelope, retain that envelope with only opaque provider output in its text-bearing output; do not fabricate a new status literal or clear a shared schema that ordinary calls still use. Confirm output validation/persistence behavior in the probe. If that cannot be done without changing ordinary output, stop this wrapper design rather than silently breaking ordinary Tasks.

Never advertise or emit a second synthetic parent notification. With no Job registered, neither initial nor later idle has a relay-owned raw <subagent> report. Ordinary built-in subagents retain their normal background reports, including later-work notifications.

A new dedicated tool is a secondary design only: it would require explicit host orchestration/permission/instruction changes to route provider Task inputs to it. It is NOT compatible "unchanged" at the parent-dispatch level merely because its wire frames match. Do not implement that fork automatically.

## 4. Restated relay guarantees — replaces r1 sections 3.1-3.4

### 4.1 Registration and identity (r1 3.1)

- One process-global owned registration per trusted parent session + tool-call id + exact agent + generation; duplicate instances cannot spawn/claim another Go relay or reviewer.
- Exactly one fresh child per invocation; no pre-existing/reused reviewer session, parent context fork, title/prose/time correlation, or first-match parent/agent scan.
- Bind directly from the session.create return, cross-check get/event/context parent and agent; before inference bind child.id to the specific registration. No absent-parent fallback.
- Register event observation and context isolation before dispatch. Completion preceding prompt-return is buffered boundedly but remains unadmittable until the exact submitted user item is known.
- Child uses the real named definition's model/variant, request settings, tools, permissions and configured review semantics. Verify all relevant effective configuration; reject missing/mutated definitions and model fallback. Do not hardcode the current fragment's model strings into plugin logic.
- Preserve existing provider-materialized frozen candidate and transport isolation, C:1614-1690, including one nonempty TRANSPORT_ISOLATION_SYSTEM and the exact materialized user bytes. The configured fragment explicitly delegates review instructions to this provider payload. Do not treat preserving arbitrary inherited parent system instructions as "real agent" fidelity, or replace provider reviewer instructions with a simplified plugin prompt.
- If "same system prompts" is intended to prohibit even the existing isolation transform, that is a genuine conflicting requirement: report it before implementation. r2 preserves the SAME existing relay-agent isolation pipeline, not a new stripped-down reviewer.
- No unbound asi-review-* inference should run with a generic prompt when context binding is missing; refuse before inference. Keep installed review-* transport and asi-review-* transport strictly disjoint.

### 4.2 Launch and parent boundary (r1 3.2)

- No built-in reviewer Task executor, hence no launch stub or built-in reviewer Job.
- Parent waits only on its own owned invocation, without a global event consumer or mutex blocking the child runner.
- Return only provider output after EOF/successful process settlement, or typed refusal; preserve both content/output delivery and ordinary/V1 calls.
- Prevent raw independent reports by NOT creating their Job, not by after-hook rewriting, inbox.cancel, context filtering, deleting history, or hoping notification ordering works.
- Unknown behavior, output-schema incompatibility or unexpected relay-child report is a fail-closed acceptance failure.

### 4.3 Trusted final capture (r1 3.3)

- Fresh session plus exact first submitted input provides a bounded initial-run provenance chain; no event run ID is assumed.
- Wait/status/execution event is only a trigger. Read the bound persisted session projection and validate exact child, parent, agent, configured model and first input, a unique terminal assistant response, completed timestamp, successful terminal finish, no error/retry/unfinished tool state, and no intervening user/synthetic input, agent/model change or second execution.
- D/types.d.ts:3757-3784 supplies assistant id/agent/model/content/time.completed/finish/error/retry. streamed alone is insufficient; finish length/tool-calls/content-filter/error/unknown does not qualify as successful final review.
- Reject ambiguous/compacted/missing/oversize projection, incomplete parts, unknown shapes and inconsistent event/read evidence. Do not pick arbitrary last text, arbitrary last page, or JSON-looking substring.
- Preserve ordered final text bytes exactly; exclude reasoning/tool/history, no trim, JSON reserialization, markdown fences, historical concatenation or truncation. Multiple text-part joining must match the host's defined final-text representation and Go's byte bounds, never an invented separator.
- Claim exactly once synchronously before asynchronous read/completion; duplicates of the same verified event/message are no-ops, competing runs invalidate pending admission. An invalid initial run cannot be repaired by later idle.
- Send one complete frame carrying the original relay nonce, close stdin once, and let Go validate schema/subject/immutable binding and capture authority. Structural host completion is NOT approval.
- Retain bounded tombstones for settled child/generation/call; later work, duplicate callbacks or stale plugin owners never resubmit or attach the child to another relay. A delivered capture cannot be undone by a late duplicate, but no second capture is permitted.
- No automatic user follow-up prompt, retry reviewer run, slot recovery, refuter or validator invocation beyond the exact provider-issued continuation.

### 4.4 Failure, deadlines and cleanup (r1 3.4)

- Preserve C:126 total 2,700,000-ms deadline FROM relay start; no reset for waits, notifications or readback.
- Preserve C:128 MAX_CONCURRENT_RELAYS=4, canonical roots, argv-vector spawning, env allowlist, 4-MiB stdout-frame and 64-KiB stderr bounds, and Go's stricter result artifact bound. Bound observations/messages/tombstones and cleanup latency separately; refuse before costly accumulation.
- Parent cancellation/deletion, child interruption/deletion/failure, plugin disposal, stream failure/end, provider crash/exit/malformed frames, ambiguous final output and deadline all settle the owner once with existing bounded refusal categories.
- Cleanup interrupts only the owned child where still running, closes provider pipes/process and aborts wait/read work, removes timers/registrations exactly once, and explicitly returns/aborts the owned event iterator. Never delete user data or ordinary sessions as cleanup.
- No waiting inside the global event callback. Short callbacks enqueue bounded owned work and keep subscription consumption live; stream failure is not merely logged.
- Clear by both parent and child identity, not only parent-prefixed keys. Late callbacks test generation/owner/disposed state before any action.
- No fallback to host_review_capture_result, --input, parent-pasted output, shell, alternate agent, direct model call, raw-report leakage or native authority recovery.

## 5. gentle-ai compatibility: 4.5.0 and 5.0.0

Unchanged wire: verified git diff U4..U5 for internal/cli/review_opencode_transport.go and review_transport_capability.go contains ONLY /v4 to /v5 import changes. Both retain gentle-ai.provider-transport/v1 frames, the exact gentle-ai.opencode-relay/v2-staged environment declaration, runtime detection and opencode_provider_injected capability. Transport envelope at :34-43 is schema/operation/nonce/prompt/agent/output/error; Go validates host agent against its lens/role (:75-95). No host Job id or Task tool-name field exists in the envelope.

Therefore plugin-owned execution of the same named reviewer can satisfy the same transport: host authenticates which reviewer it actually runs; boundary maps asi-review-* to provider review-* exactly as C:778-783 currently does; start carries original binding prompt, Go materializes it, raw final output goes through same nonce complete, and only Go returns provider capture output. No background flag, new frame schema, extra field or changed provider argument is needed.

Wire compatibility does NOT prove live behavioral compliance; the real-agent/provenance/no-report checks above are the host implementation's obligations. Retain role handling for refuter/validator as well as lenses. Do not weaken Go validation to accommodate the wrapper.

Required changes are local host adapter/core seam and tests/docs, not new broker capture verbs or Go protocol changes. Preserve C startRelay framing/EOF semantics (:949-1180), canonical root checks, broker admission and exact Go continuations. Existing V1 remains on its existing hook path.

r1 compatibility inventory remains in force:
- Provider-contract semver changes 1.5.0 -> 1.6.0 across U4/U5, not a wire-frame change.
- V2 capabilities schema stays 2.6 but removes legacy-v1 compatibility fields. Do not require removed fields; ask capabilities with explicit v2 contract.
- Existing broker assess/status/start/capture/refuter/validation/ack argv forms do not require demonstrated production changes for major 5; preserve scope/pinning/consent and exact ack.
- Legacy SDD is already dormant for major >=4; add major-5 regression coverage, do not re-enable it.
- Removed legacy review/changed repair/expanded abandon semantics are owner/native concerns; never replay saved 4.5 repair prose on 5 or add automatic recovery.
- No automatic medium-risk threshold newly introduced by 5; both tags already return under_budget for medium independently of line count.
- Q176 remains held; fix does not restore an old attempted slot. Use only owner-authorized read-only re-entry with its exact retained native binding after upgrade.

## 6. Implementation and verification scope

Likely edit surfaces, NOT authorization to edit during this task:
- C: expose owned invocation begin/exact-child-bind/complete/close using existing shared framing; remove asynchronous first-match binding on this route without regressing V1.
- V: implement owned child runner and trusted final readback; remove immediate launch-stub completion for owned calls; keep ordinary calls untouched.
- E: tool transform wiring, real ctx agent/session operations, subscription/cancellation/disposal ownership.
- broker/tests/v2-reviewer-relay.test.ts, reviewer-relay-transport.test.ts, reviewer-relay-prompt-delivery.test.ts and reviewer-relay-quiet.test.ts: deterministic injected-host regressions.
- Upgrade/operator and gated-fixture documentation; scripts/security/acceptance paths only when explicitly authorized and reviewed under S17.
- Do not change asi-review-* agent definitions just to make route work. If effective installed definitions diverge from reviewed fragments, owner resolves deployment; plugin never silently "fixes" them.

Test-first implementation requirements:
one RED test per new rule, observed before implementation; owned agent executes once with named configuration and frozen bytes; built-in executor count zero for reviewer calls and unchanged for ordinary calls; no raw report; provider-only tool return after EOF; fast response/prompt-return races; concurrent same-agent distinct children; config/model fallback refusal; duplicate instance/transform/event/after refusal; initial-vs-later run; malicious wrong parent/call/agent/model; terminal/partial/error/tool-only/compacted/multiple-input refusal; all cancellation/deadline/stream/provider failures; strict bounds and no orphan resource.

Implementer, not this reviewer, runs focused tests, full cd broker && bun test and required bun build --target=bun src/main.ts, reporting actual results. No gated tests without supported authorized environment. Differential checks preserve ordinary V2 subagent and V1 behavior for shared-helper changes. Native authority remains untouched by fake tests; no test reads git history at runtime.

## 7. Remaining S0 facts and minimal owner-installed probe

Do NOT reopen the disproven report-veto search as the implementation plan. Replace S0(2)/(4)/(5) with Route A proof, retaining relevant lifecycle/readback/teardown questions.

P0 — Static/shape probe, no model request: owner installs isolated diagnostic wrapper, resolves exact agent definition, creates an inert child bound to the parent and named agent, verifies get/context/permission/tool shapes and output envelope validation. Verify subagent-only mode accepted, correct location, no parent override leakage and no unrelated wrapper/gate bypass. For model fallback refusal, use an isolated fixture definition only; never mutate production reviewer config.

P1 — One authorized real reviewer slot through Route A: on an isolated frozen harmless candidate with actual owner consent, call existing parent subagent tool targeting the real asi-review-* definition. Trace bounded equality booleans for agent/model/variant/system/materialization/tools/permissions, child linkage and call/input IDs. Verify built-in execute invocation count zero, no associated background subagent Job in experimental.job.list, no raw synthetic/inbox report before/during/after completion, terminal readback exists before relay complete, one same-nonce completion, provider-only parent result after EOF. A benign fake agent is useful plumbing proof but CANNOT certify the hard owner constraint.

P2 — Two overlapping slots and later work: run two independent real named reviewer invocations, including same agent if fixture permits, fast child/prompt-return race and interleaved completion. Observe one-to-one direct mapping. After a first result, a separate owner-authorized benign later round on its child must produce no parent <subagent> report and no second relay completion. Do not use that later round for capture.

P3 — Bounded failures: separately cancel parent/child, delete fixture child/parent where expressly authorized, dispose diagnostic plugin, terminate subscription and simulate provider failure. Verify every waiter settles, child interruption and iterator cleanup finish, no callback acts after disposal, no duplicate frame and ordinary built-in subagent behavior unchanged. Show actual host runner keeps progressing while the parent tool awaits; no inferred deadlock proof from Promise signatures.

Log only local opaque aliases, monotonically increasing counters/time, event/type/status enums, key names/part kinds/counts/byte lengths, equality and cleanup flags. No prompts, reviewer content, titles/descriptions, nonce, context/authority handles, credentials, environment values or arbitrary exception text. Inspect protected inbox content in memory for matching and emit only safe booleans; no raw persistence in diagnostic logs.

Pass requires recorded live evidence on actual 2.3.2 plus the target provider version. Missing hook/API/access/terminal proof, unexpected Job/report, model/tool/permission/system difference, unbounded projection or failure cleanup means keep route disabled/refusing. No fallback to r1's unsafe after-only approach.

## 8. Slices, budgets and cutover

Sequential coherent slices; no independent parallel writers assumed.

S0A: owner-run Route A feasibility probe above, zero source implementation budget here; gate activation on named-agent equality, no-job/report and exact final-read proof.
S1: behavior-preserving core owned-invocation seam plus V1/non-relay/frame regressions, forecast 180-260 authored additions+deletions.
S2: selective V2 executor replacement + real named-agent child lifecycle + tests, 280-400 lines forecast. Split out exact-child binding with its tests if necessary, never ship partial unsafe activation.
S3: failure/concurrency/teardown cases, isolated host fixture and deployment instructions, 200-300 lines forecast.
S4: provider-major-5 compatibility fixtures and focused upgrade notes, 120-180 lines forecast, avoid broker production changes absent evidence.

Total forecast 780-1,140 authored lines; not a hard cap or reason to omit tests. Freeze actual reviewable slices with tests and docs; owner/coordinator chooses chain boundaries before commits. This worker commits nothing. Host-side live probe, deployment/restart and gates are owner-only; no shared config edits/install by an agent.

Cutover: owner reviews S17 changes; pauses reviews and preserves Q176 binding; implements/tests/builds approved source; upgrades provider only in safe window and runs its documented sync; reconciles disjoint installed/asi transports; manually deploys exact reviewed V2 entry/core/adapter bytes and restarts appropriate services under existing runbook; confirms effective definitions/permissions and runs isolated gated real-agent proof; resumes only newly issued exact native continuation. No binary downgrade, wrapper name change or configuration fallback substitutes for proof.

Risk for planned implementation: items 2 (sandbox/relay authority), 3 (Task/host/provider contract), 4 (concurrent lifecycle), and 5 for deployment guidance. Independent verification follows implementer checks and cannot certify manual gates.

## 9. If Route A fails

Route A is not currently proven impossible; the static named-agent and executor APIs are present. If live named-agent subagent-mode execution, complete isolation/configuration fidelity, no-report behavior, tool-schema compatibility or bounded final read cannot be established, STOP activation with that specific evidence.

Least-bad alternative: keep reviewer capture fail-closed until a supported host primitive executes the exact named reviewer with parent linkage and explicit no-report/job ownership (or selectively prevents job report enqueue). An upstream documented primitive is preferable to leaking raw reviews or emulating an agent. A newly named plugin tool is acceptable only with explicit parent-dispatch/permission adaptation and the same proof; it is not an automatic fallback. Downgrading OpenCode is not a reliable remedy: S0 found 2.2.5 also has background/report paths. No direct model call, alternate agent, context-only filtering, post-enqueue cancel or generic --input fallback satisfies the owner constraint.

## Key Learnings
1. A named child session can use the ordinary configured-agent runner without invoking the built-in subagent executor.
2. Direct child creation inherits parent permissions unless explicit session overrides are supplied.
3. Named-agent model selection can fall back unless the configured model is explicitly pinned and verified.
4. A queued prompt response and an idle wait are not evidence of a valid final reviewer result.
5. The existing provider wire binds an agent and frozen slot, not an OpenCode Job identifier.

