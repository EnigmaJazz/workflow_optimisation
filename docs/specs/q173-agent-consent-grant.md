# Q173 Codex D1 spec r3: owner-button consent

Dispatch ctx_861dbb09a566, message msg_37179fa19272 (seq 774). Supersedes r2 (CLI route, rejected by the owner 21/11; git history 6b80fb3).

I verified the baseline and redesigned Q173 around the owner’s OpenCode permission button, removing the rejected consent-answer CLI. The current await propagates thrown denial, but caller consent still reaches the broker and silent host permission policies can bypass the button. The complete r3 specification follows; implementation, RED/GREEN evidence, SECURITY review and owner deployment remain pending.

# Q173 D1 r3 — Owner-button review consent

## Authority and baseline
Target: agent-sandbox-integration, fix/q173-agent-consent-grant, master 704078b.
Read-only specification: no files edited, tests/builds run, credentials read, commits made or manual gates certified.
This supersedes the mechanism in odd/tasks/q173-agent-consent-grant.md: NO consent-answer CLI, owner HMAC answer, owner terminal command, or new owner workflow.
Authority: workflow docs/TODO.md:2602-2607 and this dispatch’s OWNER DECISION.
Q108 docs/specs/q108-daily-review-consent.md S0/S1 plug in unchanged; do not implement their stage/budget features in Q173.

## Verified file:line evidence
- opencode/plugins/lib/tool-runtime.ts:18-24 defines per-call context and ask: Promise<unknown>, not an owner-answer boolean.
- opencode/plugins/lib/tool-specs-review-capture.ts:77 admits model consent; :82-90 awaits ctx.ask and then spreads args into reviewStart. The fulfilled return value is discarded. A thrown/rejected ask exits before the broker request because there is no intervening catch, but a resolved false would currently fall through.
- opencode/plugins/sandbox-tools.ts:65-68 wraps the shared spec with tool(spec); V1 supplies its own ctx.ask. The wrapper adds no approval receipt.
- opencode/plugins-v2/lib/v2-adapter.ts:47-55 defines assertPermission: Promise<unknown>; :67-79 maps action/resources/metadata plus host session/agent; :86-106 returns the assertPermission promise through ctx.ask and awaits spec.execute. The catch at :93-97 is ONLY session binding, not permission approval.
- opencode/plugins-v2/sandbox-tools.ts:55 directly returns ctx.permission.assert(request). Thus V2 thrown permission.rejected propagates through both promises to the caller, not into a grant. broker/tests/v2-adapter.test.ts:117-127 expresses that control-flow invariant, but for a synthetic sandbox_apply handler, not the real review-start body.
- opencode/plugins/lib/host-tool-approval.ts:80-109 builds wildcard patterns with always: []; :494-515 shows review-start summary/mode plus tokenDigest, NOT an exact canonical project/base/candidate display. A digest is not a readable candidate identity.
- broker/src/sdd-service.ts:737-745 authorizes and requires baseRef; :765-792 reserves direct/chain consent; :813 copies consent; :818-823 overrides it only if a reservation exists. A missing reservation currently permits caller granted.
- broker/src/sdd-service.ts:773-789 burns a moved-head reservation and falls back. Q173 must turn that into a refusal, not a fresh prompt/grant for the changed candidate.
- broker/src/validation.ts:1218-1228 and :1669-1674 allow/validate consent values without authenticating their origin; broker/src/types.ts:552-579 carries the public payload.
- opencode/plugins-v2/config-fragments/sandbox-permissions.jsonc:114 and opencode/config-fragments/sandbox-permissions.jsonc:122 currently say host_review_start: ask.
- docs/opencode-v2-discovery.md:28-32 documents later-rule precedence, missing-rule silent allow and assert plus --auto continuing without an interactive owner answer; :58-60 leaves interactive UI rendering unverified.
- broker/tests/v2-host.test.ts:232-240 proves a prior noninteractive permission rejection versus --auto positive control for sandbox_apply, NOT an actual owner-button review-consent round trip.
- broker/src/server.ts:5-6 and :556 describe the user-only 0600 socket. This is not per-plugin authentication.

## S1 — Exact rule and trust boundary
1. Ignore agent-supplied consent for authority, including granted, relay and declined. Keep its schema temporarily for provider call-card compatibility, but never copy it into the authoritative consent decision. An owner rejection is the host’s rejection, never a model argument.
2. After existing authorization, canonical identity, explicit base and candidate checks, the broker FIRST attempts Q162 broker-resolved pre-approval using its existing helpers. A valid reservation dispatches START with broker-selected granted and NO host permission assertion/prompt. Preserve reserve/finalize, lineage ownership, Q167/Q168/Q172 and no-refund behavior.
3. Otherwise an eligible ordinary candidate may proceed only after the trusted plugin awaits the OWNER’S host_review_start permission prompt for THIS invocation. Only that successful assertion permits the plugin to attach its internal one-call approval evidence and submit granted. Missing/rejected/unavailable approval is never granted.
4. Broker ignores raw granted without the internal evidence and refuses before provider START, grant or acknowledgement. No reservation plus no valid internal evidence yields typed CONSENT_OWNER_REQUIRED. A plugin-side rejection/unavailable assertion yields CONSENT_OWNER_DECLINED / CONSENT_OWNER_UNAVAILABLE; no provider call and no lineage ownership write occurs.
5. Q108 compatibility is an explicit restriction, not an amendment: chain/staged binding failure, unknown/unlabelled/foreign chain, expired/revoked/exhausted label and last-slot loser remain typed CONSENT_* refusals, WITHOUT an interactive fallback. S0’s committed clone namespace never falls back to an ordinary project. S1 reservations remain synchronous and paid per start. The ordinary candidate owner-button path must not convert these hard refusals into prompts. Pre-approval store corruption/unwritable state is also a hard failure, never a prompt.
6. A successful provider terminal acknowledgement remains a separate existing lifecycle operation. It is NOT consent and is never invoked to manufacture or bypass a missing START grant.

Accepted trust model: S17 owner-reviewed/installed plugin is trusted to tell the truth about the host assertion. The broker does NOT cryptographically verify the button. A plugin-only field distinguishes the trusted tool path from raw model consent at that interface; it is NOT authentication against an arbitrary same-user socket client. A malicious host process or compromised plugin able to send raw broker requests can forge a claim; that is outside this owner-accepted boundary. Do not describe schema omission or a nonce as cryptographic proof. Retain sandbox socket isolation, tool admission and codemode:false; never introduce a raw broker-payload tool.

## S2 — Minimal in-call flow, binding and refusal
Use reviewStart itself for a bounded two-phase exchange; do not add an agent-visible consent tool.
A. The shared handler snapshots an explicit allowlist of public START arguments plus host-derived directory/session/agent. Do not spread arbitrary execute input. Explicitly drop consent and every internal approval field, including when a test invokes execute directly and bypasses schema parsing.
B. Call reviewStart with those sanitized arguments and no hostApproval. Broker tries pre-approval FIRST. Success returns the normal provider result immediately; the handler must not ask afterwards.
C. If an otherwise valid ordinary candidate needs owner approval, return a broker-owned local discriminated refusal/continuation, not a fabricated provider envelope: kind=owner_consent_required, code=CONSENT_OWNER_REQUIRED, approvalID and approvalContext. No provider START or grant occurs. This is a typed refusal to start, not a successful review. Other CONSENT_* outcomes are terminal and must not enter this branch.
D. approvalContext is broker-resolved canonical projectID/root, explicit baseRef AND resolved full base commit, exact candidate/target and targetEvidence, projection, committedOnly/workspaceOverlay, untracked policy/inventory/selection, selected lenses/reason, and the complete semantic START binding. Bind originating host session/agent and chain/stage identity when applicable. Preserve opaque provider tokens byte-for-byte. Broker may use existing read-only identity/preflight helpers, never START-with-relay to obtain prompt data. If exact candidate/scope cannot be established, refuse instead of showing a guess.
E. Broker holds approvalID -> immutable context, pending state, originating session/agent and a short expiry in bounded process memory (10 minutes; maximum 256 pending entries; overflow typed refusal). ID is correlation, not a bearer credential. Restart invalidates it. No persisted consent-format change is needed.
F. Plugin builds host_review_start prompt ONLY from that broker context, awaits the assertion and retains a local approved marker ONLY on success. It then makes ONE reviewStart request with the exact saved arguments, consent: granted and internal hostApproval: {approvalID}. This field is absent from the model schema and assembled after public input filtering. No approval object enters tool output.
G. Broker first validates any supplied internal ID against the exact session/agent/arguments and freshly resolved candidate before doing anything that could fund an altered request. Changed/missing/expired/consumed IDs refuse with CONSENT_APPROVAL_INVALID or CONSENT_APPROVAL_STALE. Retain normal pre-approval priority for a still-valid request; consume/invalidate the ID regardless of which legitimate authority funds it, so an owner-button answer cannot later be replayed. Otherwise consume pending ID synchronously BEFORE provider dispatch. There is no await between final single-use check and consumption. Duplicate/reentrant submissions can dispatch at most once.
H. Any changed base/candidate/target/scope, provider failure, socket timeout, lost result or retry ends this approval’s utility. Do not automatically resend an approved request. A later tool invocation starts at A, with a fresh ID and fresh owner assertion if no pre-approval exists. Never cache an approved boolean by session/project/target; never treat a previous approval or provider lineage as a reusable grant.
I. Rejecting/unavailable ask does not send the granting request. Discard local evidence in finally; broker pending entry expires unusable to the model. No cancellation endpoint is necessary.
J. Q167 mismatch after START retains its existing refusal/reservation burn; no new claim that Q173 fixes the documented commit-freeze residual.

## S3 — Host approval semantics, UI and policy
The supported host contract is assertion-style: normal fulfillment (normally void) means the host allowed THIS assertion; thrown/rejected promise means denial/failure. Do NOT test truthiness: a successful void is not false. Conversely do NOT accept an explicit false or arbitrary answer-shaped object as approval under Promise<unknown>.
Normalize supported adapter completion to an internal approved sentinel only AFTER awaiting the real host API; unexpected result shapes fail closed. No catch may convert denial/unavailability to fulfillment. Share the normalized rule between V1 and V2 without changing unrelated tools’ approval behavior.

V1: ctx.ask rejection must escape before the approval sentinel and granting request; always stays empty and no remembered/session-wide approval is accepted.
V2: ctx.permission.assert -> deps.assertPermission -> ctx.ask must preserve rejection end-to-end; the shared handler awaits it before creating evidence. The current adapter promise forwarding is useful and must be retained, not replaced with fire-and-forget.
The proof is execution order plus tests of the REAL handler through both adapters, including a deferred assertion: zero granting requests while pending; exactly one only after successful completion; zero after rejection or unexpected false.

Prompt headline MUST begin: "REVIEW CONSENT — OWNER ONLY — host_review_start".
Text MUST say: "Approve only this review START; not sandbox_apply, host apply, commit, standing consent, or future retries. Tier 2 must not answer this prompt."
Show exact canonical project/root; requested base and full resolved base SHA; full candidate commit/target and provider target evidence; committed/workspace/staged scope; untracked inclusion/exclusion/selection; lens scope and one-call nature. For a staged display include stored chain/label and N.M/ref/result when S0 supplies it, never inferred agent labels.
Do not replace identities with tokenDigest. Metadata alone does not prove the owner saw it: populate the host’s supported rendered fields/resources and verify the actual V1/V2 prompt. If the renderer truncates/hides required identity, refuse or make the full host-rendered details inspectable before approval; do not claim success from an ask-builder unit test.

V2 configuration requirement: opencode/plugins-v2/config-fragments/sandbox-permissions.jsonc MUST keep host_review_start on ask, not allow, wildcard/default allow, or a later per-agent/resource allow override. V1 source parity applies to opencode/config-fragments/sandbox-permissions.jsonc.
Add source configuration regression validation in broker/tests/v2-config-fragments.test.ts: exact start=ask, no effective overriding allow in applicable role fragments; mutation to allow, deletion or overriding allow MUST fail. Check derived/effective installed rules during owner installation/readback too; static source checks do not establish runtime policy.
--auto / yolo / blanket approval / remembered allow cannot count as an owner-button answer. The recorded V2 --auto control is NOT owner-consent proof. Activation requires a host mode that actually prompts this permission per call; if the host cannot enforce ask under its active settings, mark this grant channel unavailable and fail closed rather than trusting bare assertion fulfillment.

Important existing ordering caveat: host-tool-approval.ts:5-12 describes an outer permission layer before execute in addition to ctx.ask. Moving ctx.ask alone does NOT prove no prompt on pre-approved calls. Verify the pinned real host’s registration/execution behavior. Route approval through the explicit deferred assertion so the broker reservation check executes first; do not change effective host_review_start to allow to suppress an outer prompt. If the deployed V1 host necessarily prompts before handler entry, V1 does not satisfy no-prompt parity: keep it unsupported for Q173 activation until that host can defer the gate, rather than weakening policy or claiming parity from shared source. V2 needs the same real ordering proof.

## S4 — Tier 2 and Q108 integration
Tier 2’s standing permission is ONLY sandbox_apply, never host_review_start consent. The distinctive OWNER ONLY headline and explicit not-sandbox_apply text make routing identifiable; no generic approval summary may obscure it.
A Tier 2 brief, proceed, review-required instruction, advisor result, model granted or terminal native-review acknowledgement supplies no approval.
On a consent refusal, stop/report the exact code and identity to Tier 2; do not auto-answer, relabel, re-arm, retry to evade refusal or toggle review mode.
Q108 pre-approved staged starts remain unattended and use S0 broker stage binding plus S1 reserve/finalize slots unchanged. Do not spend a daily slot merely to discover a prompt, refund failed reservations, add free same-lineage retries or change owner-only record/list/revoke.

## S5 — Allowed future implementation edit surfaces
No edits are authorized in this D1 dispatch.
Proposed implementer allowlist (owner-protected S17 paths remain manual-review/install only):
- broker/src/sdd-service.ts
- broker/src/types.ts
- broker/src/validation.ts
- broker/src/sdd-runtime.ts (only reuse/expose read-only exact candidate/preflight binding needed for prompt; preserve provider argv)
- opencode/plugins/lib/tool-runtime.ts
- opencode/plugins/lib/tool-specs-review-capture.ts
- opencode/plugins/lib/host-tool-approval.ts
- opencode/plugins-v2/lib/v2-adapter.ts
- opencode/plugins-v2/sandbox-tools.ts
- opencode/config-fragments/sandbox-permissions.jsonc
- opencode/plugins-v2/config-fragments/sandbox-permissions.jsonc
- broker/tests/q173-host-review-consent.test.ts (new real-handler/broker tests)
- broker/tests/v2-adapter.test.ts
- broker/tests/v2-config-fragments.test.ts
- broker/tests/host-tool-approval.test.ts
- broker/tests/q170-review-start-target-evidence.test.ts (retain token round-trip with new internal approval)
- broker/tests/review-consent.test.ts
- broker/tests/v2-host.test.ts (existing supported gated host harness only)
- docs/config-manifest-host-tools.md
- docs/upgrades/opencode-v2-install-checklist.md
- odd/tasks/q173-agent-consent-grant.md (replace rejected mechanism with owner-approved r3/evidence)
No CLI, owner-auth, persisted consent store/budget/stage implementation, live config, install script, profile, systemd or threat-model edits. If runtime binding requires another source file, return the precise required surface to Tier 2 before writing it.

## S6 — RED first and done-means
Implementer observes behavioral RED before fixes; reviewer does not run tests on the unapplied diff.
Reuse real Q170 handler/socket fixtures and broker consent fixtures; stub only host prompt/provider boundaries. Every negative case needs a same-harness successful control. Assert typed result, provider START/grant/acknowledge counts, ownership writes and consent/audit bytes.

R1. No stored consent; model sends granted through V1 and V2, host rejects: zero START, zero provider grant, zero acknowledgement, no ownership and unchanged audit. Also direct broker granted without hostApproval refuses; unknown/forged internal fields supplied through actual model schema OR directly into execute cannot mint evidence.
R2. No pre-approval; owner assertion pending then approves: zero provider calls until completion, exactly one START afterward with trusted granted and unchanged provider tokens/base/targetEvidence. Verify full prompt identity and session/agent binding through both adapters.
R3. Owner rejects by thrown permission.rejected; unavailable/missing host assertion; explicit false/unexpected result; cancellation: each returns typed refusal, no granting request/provider START/acknowledge, no fallthrough. A normal void completion is the positive control.
R4. Real valid Q162 direct and labelled-chain records: START once, assertion spy count ZERO, correct RESERVED/terminal state and existing pin/failure behavior. Real host trace must also show zero prompts before execution; a synthetic handler spy alone is insufficient.
R5. Successful owner approval then provider throw/lost response/retry: next tool invocation with no new owner approval cannot START. New owner approval succeeds. Duplicate internal ID, wrong session/agent, modified base/candidate/target/evidence/projection/untracked scope, expired ID and broker restart all refuse; assert at-most-once dispatch and unchanged refusal-side audit. Deferred concurrent duplicate submission proves no single-use race.
R6. Missing/unlabelled/foreign chain, revoked/expired/missing records and moved HEAD: typed refusal with zero prompt/provider calls. After S0/S1 land, their exact bad-binding/exhausted/last-slot tests remain unchanged and show no interactive bypass.
R7. Config validator passes source ask fixtures and fails independent allow/missing/override mutations. Actual pinned host test rejects without approval and succeeds after a genuine owner answer, showing exact prompt text; --auto cannot be presented as this proof. Pre-approved actual host run shows no prompt.
R8. Retain Q167/Q168/Q172/Q170 regressions; ordinary read-only STATUS and bound existing lineage acknowledgement still work without becoming grant channels.

Implementer runs from broker/: bun test tests/q173-host-review-consent.test.ts tests/v2-adapter.test.ts tests/v2-config-fragments.test.ts tests/host-tool-approval.test.ts tests/q170-review-start-target-evidence.test.ts tests/review-consent.test.ts; then bun test; then repository-required bun build --target=bun src/main.ts. Report actual RED/GREEN and failures/skips. Gated real-host tests only in a supported environment; record unavailable proof as pending, never run/install to fabricate it. Interactive host rendering/owner-button and effective-policy proof remain owner deployment checks if not automatable.

## Delivery estimate, deployment and residuals
Estimate approximately 850 authored additions+deletions including tests/docs, excluding generated installed copies; do NOT force this into one ~400-line slice.
A (~350): broker fail-closed authority selection and one-call pending binding, with real broker RED/GREEN tests. Intermediate deployment stays fail-closed; do not activate partial broker/plugin pairing.
B (~320): shared handler/prompt and V1/V2 assertion integration, with real handler rejection/approval/retry tests.
C (~180): effective-permission mutation checks, host harness, compatibility regressions and deployment documentation. Serialized dependent slices, not parallel writers; re-estimate with Tier 2 if actual coherent units exceed budget.
Codex Tier 4 with SECURITY reviews the complete unapplied boundary change before owner commit. Owner performs commits/native review/merge through normal policy, installs matched plugin bytes using install-user-files-v2, restarts broker AND OpenCode, and reads back effective policy and prompt behavior. Shared V1 library changes are copied into the V2 deployment by that installer; editing source alone does not activate them. V1 parity is required before claiming V1 supported, not inferred from shared code. No worker self-certifies gates 0–10.
Residuals: trusted plugin/host can lie; user-same-UID socket clients are not cryptographically distinguished; host auto-allow/session grants and invisible prompt fields defeat bare assertion trust; candidate movement must still fail Q167 checks, whose documented freeze residual is not solved here. Fail closed on unsupported host/config/UI rather than replace the button with a CLI.
Risk: high, item 2 (S17 consent/security boundary), item 3 (broker/tool contract), item 4 (single-use concurrent consumption). No persisted Q162 migration or owner-auth mechanism change.

## Key Learnings
1. Awaiting an assertion preserves thrown denial but does not authenticate caller consent.
2. V2 permission allow rules and automatic approval can bypass an interactive owner button.
3. A plugin-only approval field is a trusted-interface assertion rather than cryptographic broker proof.
4. Q108 staged consent failures must remain no-prompt refusals under the redesigned ordinary owner-button path.
