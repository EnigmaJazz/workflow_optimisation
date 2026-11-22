# msg_63e2bb0c11d6 seq 833 worker_done | Q178 S0 host evidence and probe design

## body (verbatim)

I inspected the Q178 D1 section 5 tracker, installed OpenCode 2.3.2 declarations and binary strings, the 2.2.5 backup binary, and both current V2 relay files without edits, tests, builds, servers, live probes, or authority operations.

The complete S0 result follows (composite verdicts remain NEEDS LIVE PROBE where an ordering or runtime guarantee is not established, with proven/disproven subclaims called out):

PATH KEY
A = /home/james/.local/share/opencode-v2/openchamber/node_modules/@opencode
B = /home/james/.local/share/opencode-v2/prefix/node_modules/@opencode/cli-linux-x64/bin/opencode
C = /home/james/.local/share/opencode-v2/prefix.bak-2.2.5/node_modules/@opencode/cli-linux-x64/bin/opencode
D = A/client/dist/promise/generated
All three A package manifests identify version 2.3.2; prefix cli-linux-x64/package.json:3 also identifies 2.3.2; backup @opencode/cli/package.json identifies 2.2.5
Binary evidence below is exact embedded text or minified fragments from strings/grep, not a claim to have executed those paths

1 — Public lifecycle/event/subscription/initial-versus-later invocation: NEEDS LIVE PROBE
PROVEN: A/schema/dist/session-status-event.d.ts:29-87 declares session.status, data {sessionID,status}, status idle|retry|busy and ephemeral durability; :120 onward declares deprecated session.idle, with only sessionID in data (compact equivalent A/schema/dist/session-status-event.js:29-44)
PROVEN: D/client.d.ts:189-190 exposes event.subscribe(input?,requestOptions?) => AsyncIterable; D/types.d.ts:5497-5500 exposes optional types filter
PROVEN: D/types.d.ts:1817-1887 declares durable session.execution.started/succeeded/failed/interrupted, event id/created/durable aggregateID/seq/version, data sessionID, failed error, interrupted reason user|shutdown|superseded|inactivity
DISPROVEN: idle/status or execution payload itself contains an explicit invocation/run ID; event ID identifies an event, not automatically the initial invocation
PROVEN: A/protocol/dist/groups/event.js:45-51 documents /api/event SSE, overflow failure and missed events during disconnection; absence of event is not completion evidence
PROVEN: A/protocol/dist/groups/job.d.ts:14-80 supplies experimental job.list, statuses running|completed|error|cancelled, parent sessionID, childSessionID, agent, description, job id and started/completed times; no job-report/completed event in D/types.d.ts:3904 V2Event union or :5497-5499 subscription inventory
B exact additional hook: trigger("session","experimental.idle",{sessionID:W,background:Je}); this is a hook, not proof of a public job-report event or terminal persisted message
UNPROVEN: full ordering, whether event IDs/sequences can safely delineate initial run under every race, and host event error/disposal behavior

2 — Structured launch result and correlation/races: NEEDS LIVE PROBE
PROVEN shape from B: zW=(e)=>({sessionID:e,status:"running",output:[ ... background stub ... ]})
PROVEN wrapping from B: c((R)=>({output:R,content:R.output,metadata:{sessionID:R.sessionID,status:R.status}}))
Thus event.status completed means tool launch completed, while event.result.output.status is running and event.result.output.sessionID is child ID
PROVEN after envelope from B: k={tool:T,sessionID:F.sessionID,agent:F.agent,messageID:F.messageID,id:F.id,input:_}; completed branch carries result
PROVEN session.created fields: A/schema/dist/session-event.js:36-53 includes sessionID via Base, optional parentID and agent; no tool-call ID in that schema
PROVEN job list can cross-check parent/child/agent but declares no originating tool-call ID
DISPROVEN: current adapter treats event.status completed as completed reviewer text safely; opencode/plugins-v2/lib/relay-v2.ts:81-96 calls reviewerText then core completion immediately, consuming launch stub
UNPROVEN: exact context/created/before/after ordering with fast child, concurrent same-agent calls, cancellation, and any extra authoritative correlation metadata outside declared schemas

3 — Final read API, pagination, terminal fields and persistence: NEEDS LIVE PROBE
PROVEN: D/client.d.ts:138-140 exposes message.list, NOT session.messages; :276-278 exposes session.message.get
PROVEN: D/types.d.ts:4887-4895 MessageListInput is {sessionID,limit?,order?:asc|desc,cursor?,type?}; :3887-3893 response is {data:SessionMessageInfo[],cursor:{previous?,next?}}
PROVEN: A/protocol/dist/groups/message.js:21-33 limit range 1..200, omit order on cursor pages and preserve same type filter; :85-97 GET /api/session/:sessionID/message and requested ordering preserved across pages
PROVEN: D/types.d.ts:3757-3784 assistant uses type:"assistant", id, agent, ordered content array (text|reasoning|tool), time.created/firstToken/streamed/completed, finish stop|length|tool-calls|content-filter|error|unknown, rawFinish, error and retry
PROVEN: A/schema/dist/session-message.js:164-190 explicitly documents streamed as provider body ended BEFORE tool settlement; streamed alone is not terminal
PROVEN: A/schema/dist/session-message.js:111-144 distinguishes streaming/running/completed/error tool states
DISPROVEN: arbitrary last text part or idle by itself establishes valid initial-run final capture; message list includes many non-assistant and nonterminal shapes and idle data lacks terminal message ID
UNPROVEN: session projection fully persisted before idle/execution success reaches plugin, stable final message selection under interleaved later work, and runtime accessibility of HTTP-client methods through actual plugin context (plugin context has a different adapted facade; do not copy HTTP signatures into ctx without proof)

4 — Awaited execute.after does not deadlock child/events and delays tool delivery: NEEDS LIVE PROBE
PROVEN B execution sequence:
yield*e.trigger("tool","execute.after",L);let ee=yield*a(Tj(L.result.content,L.result.output));return{...L.result.output===void 0?{}:{output:L.result.output},content:ee,...L.result.metadata===void 0?{}:{metadata:L.result.metadata}}
PROVEN Promise hook wrapper from B: session:{hook:(o,s,t)=>I(e.session.hook(o,(i)=>$e(()=>Promise.resolve(s(i))),t)) ...; tool execution dispatcher also maps execute.after to an asynchronous effect
This supports awaited hook and result mutation before tool return; it DOES NOT prove independent child scheduling, event callback progress, absence of parent timeout, or absence of a higher-level session lock while the hook waits

5 — Supported selective raw-report interception/replacement: NEEDS LIVE PROBE / shipping blocker
DISPROVEN specific proposed mechanism: replacing only execute.after launch result suppresses later report
PROVEN B independent internal path: Job.prepareSubagentReport -> Job.recordSubagentReport -> postCommit {type:"deliver",report:R} -> l(X.report)
PROVEN exact report builder: text:`<subagent sessionID="${r.childSessionID}" state="${l}" description="${r.description}">`
PROVEN delivery fragment: L.synthetic({...f.notificationID?{id:f.notificationID}:{},sessionID:r.parentSessionID,...}) with synthetic inbox item and delivery:"steer"; subsequent parent wake guarded by parent existing and !parent.revert
PROVEN later-round behavior: B exact help text "Subagents always run in the background: the call returns immediately with a sessionID, and you receive a `<subagent>` message each time the child goes idle, including after later work."
No supported per-child report veto/replacement hook found in inspected declarations or call site; grep of literal session trigger names showed experimental.idle/model.resolve/ws.handshake/ws.receive/ws.send/fork/http.request/http.response/model.request/prompt/retry/title, not a report/synthetic veto
Answer: plugin CAN mutate parent inference context via the existing context hook, potentially removing recognized report text from model input; this is NOT suppression of durable parent inbox delivery or a proven replacement path, and may affect other model consumers if not correlated correctly
No static evidence supports claiming a plugin can selectively prevent the actual report enqueue/wake for a child; inbox.cancel after an observed enqueue is race-prone, experimental.idle is not a demonstrated report veto, and context filtering is not an admission boundary
Do not implement or ship the capture rendezvous as sufficient without an owner-proven suppression boundary or upstream host support

6 — Delete/cancel/stream/dispose/teardown propagation: NEEDS LIVE PROBE
PROVEN schemas expose session.deleted, execution.interrupted and its reasons, inbox.cancelled; event stream contract explicitly volatile/failing (citations above)
PROVEN internal job states include cancelled and report preparation examines cancellation/generation; this is not a public cancellation-to-registration guarantee
PROVEN current entry opencode/plugins-v2/reviewer-relay-transport.ts:74-89 consumes only created/deleted, merely warns on stream exception, sets stopped on cleanup and disposes core without explicit iterator.return/abort
PROVEN current mapping opencode/plugins-v2/lib/relay-v2.ts:121-132 forwards created/deleted and dispose only; no terminal/error/cancel/stream propagation logic for background child collection
UNPROVEN actual iterator cancellation on plugin disposal, deletion cascading/report delivery ordering, waiter settlement after stream end, and no stale callbacks/resources

2.2.5 COMPARISON
C also has awaited execute.after with mutable result before returning, so async hook support is not itself new
C exact synchronous path: let ae=yield*s.block({id:we.id,sessionID:P.sessionID}) ... return{sessionID:we.id,status:"completed",output:ae?.info.output??sl}
C ALSO has an explicit background branch and ae?.type==="backgrounded" -> notify -> running stub, plus internal <subagent> synthetic delivery
Therefore "2.2.5 was always synchronous" is DISPROVEN; confirmed difference is 2.3.2 always-background launch plus reports after later rounds, versus 2.2.5 blocking/completed path with background escape
No claim that 2.2.5 API schemas equal 2.3.2 schemas; backup is a separate binary distribution, not the inspected A declaration packages

MINIMAL OWNER-INSTALLED LIVE PROBE (DESIGN ONLY; NOT CREATED/INSTALLED/RUN)
Temporary diagnostic plugin in isolated owner-approved fixture, no real reviewer/provider invocation, benign fixture children; register before/after/context/experimental.idle and short nonblocking ctx.event.subscribe consumer, retain cleanup handles
Allowlisted logs only: monotonic elapsed time, sequence counter, local opaque aliases for parent/child/call/event/message/job IDs, event/hook name, whitelisted status/type/reason, allowed shape keys, content-part kinds/counts/byte counts, cursor-present and error-present booleans, timeout/release/cleanup flags; NO prompts, content, descriptions, titles, raw result dumps, nonce/context/authority values, credentials, environment values or arbitrary error.message
Map actual host IDs to short local aliases in memory only; record correlation equality booleans rather than payloads
Probe A: one fast child and then two concurrent same-agent children, plus one later follow-up to first child; record host identity before/after/context/created/execution/idle and tool launch shape, verify unique mapping and later round not mistaken for initial result
Probe B: recognize only diagnostic child calls, hold execute.after on an externally bounded in-memory settlement Promise (short safety timeout), release on child terminal event readback; owner observes child context and terminal events while after is held, parent tool success only after release, and ordinary sibling after remains unaffected; no global event consumer awaiting the settlement
Probe C: immediately on candidate terminal event use actual runtime plugin read facade once discovered; bounded pages/message reads, log IDs/types/terminal-field presence/part status counts only; compare terminal read snapshot structure at release against repeated immediate read, and log any later-run boundary before capture; never log response bytes or hashes of content
Probe D: one normal child and one diagnostic relay child, initial and follow-up rounds; record parent synthetic/inbox enqueue/deliver/context observation using in-memory child correlation, log only matches/aliases/counts; owner verifies whether any documented pre-enqueue report hook exists and can veto/replace only diagnostic child (no such hook evidenced here); optional context-only filtering demonstrates its narrower effect but does not certify inbox suppression
Probe E: separately cancel child, delete child, delete parent, intentionally end fixture subscription and dispose plugin; bounded waiter settlement and resource counters, no callback after disposal, iterator return/abort confirmation, duplicate report handling and ordinary child unaffected; no host configuration changes by this worker
Pass requires all ordering/suppression/teardown observations recorded on actual 2.3.2; timeout, absent hook, lost stream or missing proof means keep relay refusing, not best-effort capture.

What remains is owner-authorized live proof and, if no selective pre-delivery interception exists, an upstream integration gap before implementation can safely proceed; no files were modified and no manual gate was certified.

## payload (verbatim)

"{\"taskId\":\"task_833fc03ed7e8\",\"dispatchId\":\"ctx_8216b0886aa2\",\"outcome\":\"succeeded\"}"
