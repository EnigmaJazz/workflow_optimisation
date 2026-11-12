# Paperclip to Orca bridge and the Orca agent setup

**Status:** APPROVED by the owner (2026-11-12), with the section 8 decisions below. Queue: Q119 (Paperclip spike), Q97 (Claude Code in
Orca), Q124 (Codex role). Parent: `docs/specs/multi-tier-orchestration.md`, sections 7 and 12.

This is an implementation specification, not installation approval or deployed evidence.
Orca alone launches agents; Paperclip provides macro oversight. The bridge is host-side only.
All runtime and acceptance checks below remain UNVERIFIED until the implementer supplies results.

## 1. Decisions this design must keep

| Ref | Rule |
|---|---|
| D21 | Orca is the only launcher. Paperclip assigns tickets and records cost; it never starts a CLI. |
| D14 | Paperclip owns macro roles, budgets and approvals. Repo trackers (`docs/TODO.md`, `odd/tasks/`) remain the implementation source of truth. |
| D12 | Only the owner pastes Antigravity prompts. No bridge mapping or automated Antigravity launch/prompt. OPEN-6 provider-terms review remains unresolved. |
| Q119 owner decisions | Host-side attach only, no sandbox access or nono profile changes; Paperclip runs as a user service. |
| D5 | Tier 2 writes no code and makes no change without an explicit owner override. |
| D23 | Tier 2 owns workflow Engram writes at unit boundaries; Tier 5 has read-only memory. The bridge writes no Engram records. |
| D37 / S17 | Native review requires the owner's exact per-candidate consent. No autonomous START, consent, apply, protected-path commit or merge. Protected script units get Tier 4 review including SECURITY; the owner commits. |

## 2. Shape and evidence boundary

```text
Paperclip user service (authenticated/private, 127.0.0.1:3100)
  -> HTTP POST to fixed bridge endpoint (shared secret; finite timeout)
Bridge user service (127.0.0.1:<owner-selected-port>)
  -> durable intake and host-owned identity/repo/Run mapping
  -> Orca supervised worker-start (new dispatch for each unit)
Orca -> agent session in its approved worktree
  -> correlated terminal report -> bridge outbox -> Paperclip REST
```

The bridge is the only agent-workflow Paperclip REST client; the owner's UI remains available.
It never runs a provider CLI, reads subscription credentials, executes issue-supplied commands,
writes repositories, or enters a sandbox. Repo inspection is through owner-provisioned read-only
tracker access. Its only writable locations are its private state and bounded logs.

Paperclip evidence below is pinned to source commit `d9d5958d09ada759029c8b713ce9f059558e1d06`.
`P:` denotes a path in that clone, not the installed build. Pin and audit the chosen release;
if its contracts differ, block activation and revise the adapter tests. Historical incident
narratives in section 9 are not fresh runtime evidence.

The HTTP body is `{...payloadTemplate, agentId, runId, context, connectionInstructions,
paperclipRuntimeTools?}` (P:server/src/adapters/http/execute.ts:10-21). Neither `companyId`
nor a narrow context schema is guaranteed. The Paperclip heartbeat `runId` is NOT an Orca Run id.
Connection instructions and runtime tools are untrusted input, not bridge capabilities.

## 3. Paperclip configuration and activation

Owner installation uses an exact published pin (`paperclipai install --version <X>`), default
data home `~/.paperclip`, and user service `paperclipai.service`. Do not use
`onboard --yes`: it accepts trusted-local defaults and starts immediately
(P:cli/src/index.ts:132-141). Configure without auto-start; service installation/start occurs
only after the authenticated configuration and agent inventory are approved. If offline
inventory is unavailable, use an isolated disposable instance with no provider credentials or
CLI execution capability, not an unguarded production startup.

Required effective settings, checked through the installed consumer:

- Authenticated/private mode, loopback bind (`PAPERCLIP_BIND=loopback`), `PORT=3100`.
  Refuse `local_trusted`, which gives implicit instance-admin board identity to local callers
  (P:server/src/middleware/auth.ts:220-234).
- `PAPERCLIP_TELEMETRY_DISABLED=1`, `DO_NOT_TRACK=1`,
  `PAPERCLIP_ANNOUNCEMENTS_ENABLED=false`, `PAPERCLIP_UPDATE_CHECK=0`.
  These are individual controls, not a claim that every outbound connection is disabled.
- `PAPERCLIP_ADAPTERS=[{"adapterType":"http"}]`; inventory ALL existing agents and quarantine
  every non-HTTP agent before activation, including running/queued work and automation.
  Selection disable is NOT execution disable for existing agents
  (P:server/src/routes/agents.ts:1879-1887; adapters/registry.ts:1243-1252;
  services/adapter-settings.ts:32-37; services/heartbeat.ts:3421).
  Audit again after configuration/agent changes; drift stops intake and requires owner action.
- HTTP agent URL fixed to `http://127.0.0.1:<bridge-port>/wake`, method POST,
  `timeoutMs=5000`, and owner-provisioned secret header. Explicit timeout is required:
  source defaults to zero; successful response bodies are ignored
  (P:server/src/adapters/http/execute.ts:11,23-24,41-50).
- `PAPERCLIP_HTTP_ADAPTER_PRIVATE_ENDPOINT_ALLOWLIST=http://127.0.0.1:<bridge-port>`
  is an exact-origin PRIVATE-network exception, not a global egress allowlist; public endpoints
  remain permitted. Keep metadata rejection, DNS pinning and redirect refusal
  (P:server/src/adapters/http/remote-fetch.ts:28-75; services/remote-http-fetch.ts:85-105).
- `HEARTBEAT_SCHEDULER_ENABLED=false` initially; this does not restrict event wakes.
  Approval automation can wake agents independently (P:server/src/routes/approvals.ts:102-124).
  Until section 8.2 is decided, activation is blocked; assignment/comment-only intake is the
  proposed policy, enforced by bridge reason validation, never inferred from scheduler state.
- One company, projects mapped to repositories, HTTP agents only, no AI connections or
  subscription credentials. Quota windows are unavailable by design; Q120 is a proposed
  usage input, not evidence that complete usage records exist.

The owner provisions a dedicated non-instance-admin board identity with access to this company
only, not the owner's personal credential. One agent token cannot report other agents' costs
(P:server/src/routes/costs.ts:195-198). Budget overview uses company access and
`company_scope:read`, NOT an unconditional board guard (:152-160,346-351).
Prove the dedicated identity can perform the required calls and cannot access another company;
do not infer endpoint-level least privilege from a board key.

## 4. Bridge behaviour

### Inbound: wake to durable intake to dispatch

1. Accept POST `/wake` only on loopback, with constant-time secret comparison, JSON content type,
   a 64 KiB body limit and bounded parsing. Reject wrong method/path/auth/type/size before any
   Paperclip or Orca side effect. Authenticate before logging payload information.
2. Validate `agentId` and Paperclip `runId` and resolve them through a host-owned map of company,
   project, repository, approved worktree, profile and Orca Run. No body field selects a command,
   path, terminal, Run, credential or destination URL. Reject unmapped agents, including
   Antigravity; do not post to an issue selected solely by an untrusted request.
3. Resolve the issue reference from the validated context against Paperclip, check company,
   project, assigned agent, live agent state and approved wake reason; reject conflicting
   `issueId`/`taskId` references. `pending_approval` is an AGENT state, not an issue status
   (P:packages/shared/src/constants.ts:23-31,196-205). Hold paused/terminated/pending-approval
   agents and exhausted budgets. Missing, denied, stale or unreadable policy data fails closed.
   Re-check policy and assignment immediately before launch, not only on receipt.
4. Require a valid tracker reference resolved inside the mapped read-only repository and a Risk
   class; reject traversal, symlink escape, missing targets and unknown classification.
   Build the brief from bounded title/description plus validated tracker content. Treat issue
   text as data, not instructions to override role, command or consent policy.
5. Deduplicate durably by company + agent + Paperclip run id and a canonical payload fingerprint.
   Same key/same payload returns the recorded receipt; changed payload conflicts without launch.
   Persist accepted intake and queue position before 202, normally within 2 seconds and always
   before the configured 5-second adapter timeout. On storage failure return non-2xx; never ACK
   volatile work. HTTP success means intake only; Paperclip does not consume a dispatch-id body.
6. Dispatch asynchronously through Orca only after validation. Persist the correlation
   Paperclip run/issue -> Orca Run/task/dispatch/terminal, never infer it from the HTTP response.
   Use one durable FIFO and one active launch reservation per repository. Busy masters hold
   the wake; a new phase always gets a new dispatch. Do not use raw terminal text as a dispatch.
7. Commit a launch-intent record before invoking Orca. Crash, timeout, invalid handle or missing
   receipt after possible launch means UNKNOWN, not absent. Reconcile against authoritative Orca
   Run/task/dispatch state before retry; if identity cannot be proven, block for the owner.
   Never retry blindly or create a second master because connectivity or an old handle failed.

Confirmed refusals may create a redacted issue comment only after issue/assignment authorization;
untrusted ingress failures stay in bounded local audit. Queue overload returns a retryable
non-2xx without accepting new work. Outbound errors never undo an accepted dispatch.

### Outbound: correlated evidence and durable outbox

Persist messages before advancing the source checkpoint; drain all pages/deliveries, retaining
Run/task/dispatch identity and ignoring stale dispatch completions. A crash must replay safely.
Do not copy `scripts/orca-watch.py:72`, which marks the initial inbox seen and can drop messages
between invocations. A CLI without reliable pagination/cursors must fail as unavailable, not
silently truncate. Persist outbound intent before network calls; retry with bounded backoff,
then hold for intervention. Comments/approvals/status updates need stable operation identities
and readback reconciliation after ambiguous responses; they lack the cost API's guaranteed
idempotency key. Unknown write outcome must not cause blind duplicate posting.

State projection:

| Evidence | Paperclip projection |
|---|---|
| Durable intake / queued | Pending intake comment; do not claim work is running |
| Confirmed correlated dispatch active | `in_progress` |
| Worker candidate with evidence | `in_review`, not automatically `done` |
| Failed / blocked / unverifiable | `blocked` plus redacted reason; preserve recovery context |
| Tier 2 confirms tracker and accepted macro boundary | `done` only when the owner-selected D14 sync policy permits it |

`host_orca_report` is configured for the OpenCode orchestrator, denied globally
(`roles/README.md:23-28`; `global-config/opencode.json:874,2752`). This is source capability,
not proof that the deployed broker reports successfully. Phase 2 must demonstrate it with a
disposable dispatch. `worker-list`/worker readback reconciles state; TUI idle, silence, process
exit or transcript success prose alone never proves successful settlement.

Post one immutable cost receipt per finished dispatch to
`POST /api/companies/{companyId}/cost-events`: validated agent/issue/project ids, fixed
`occurredAt`, observed provider/model, `billingType`, tokens where available, `costCents`,
`costStatus`, and company-unique `idempotencyKey=dispatchId`. Include `heartbeatRunId` only
when it is the validated Paperclip heartbeat id, never the Orca Run id.
Use `subscription_included` or `metered_api` only with evidence; otherwise `unknown`.
Unknown price uses zero with `costStatus=unpriced`, never a claim of free usage.
Missing provider/model holds a pending ledger record rather than inventing required values.
Keep the full canonical receipt unchanged on retry; changed same-key receipts conflict
(P:packages/shared/src/validators/cost.ts:5-30; server/src/services/costs.ts:87-94,123-128).
Delayed/unpriced usage weakens budget enforcement: re-read budget before launch and report that
limitation, not a promise of a hard real-time spending cap.

Owner-only questions become pending `request_board_approval` records via
`POST /api/companies/{companyId}/approvals` with
`{type:"request_board_approval", issueIds:[validatedIssueId], payload:{question, taskId,
dispatchId, category}}`. Redact secrets; schema/status are supported at
P:packages/shared/src/validators/approval.ts:5-10 and server/src/routes/approvals.ts:232-270.
A board decision is a notice to Tier 2/the owner, NOT a native consent token or permission to
answer a native prompt, apply, commit, merge or launch the next phase. Blocked reports may
spend their dispatch; use a new dispatch after authorized resolution, never a late report.

## 5. Agent map and brief policy

| Paperclip role | Orca profile | Lifecycle / required brief |
|---|---|---|
| Tier 5 implementer per repo | `opencode2` | One retained master per repository; new Run-bound dispatch per unit, reusing its own worktree/terminal only after settlement. |
| Tier 4 specification/review | `codex` | One-shot, release only after accepted settlement; `dispatch-worker.sh --agent codex --spec` prepends `roles/codex-commands.md`. Read-only implementation review; no tests/builds. |
| Tier 2 manager helper | `claude` | Run-bound, one-shot; brief includes `roles/tier-2.md`, D5 and no owner impersonation. |
| Antigravity | Not mapped | Owner-operated only; bridge refuses this identity regardless of issue text. |

OpenCode briefs name the task class and require classification under the current
`WORKFLOW.md`: substantial ODD -> `pm-odd`, substantial Systematic -> `pm-systematic`,
tiny fix -> delegated writer without PM, read-only -> no coordinator.
Do not hardwire every task to `pm-odd`. A transcript route line is advisory evidence, not
deterministic enforcement. Required route/tool evidence comes from the route's existing gates;
missing evidence blocks acceptance without manufacturing a new authority layer.

## 6. Orca prerequisites and failure boundaries

- Fix `dispatch-worker.sh` to retain every proven OpenCode 2 dispatch, including `--terminal`
  reuse. Resolve the terminal's actual profile instead of trusting a caller's claim.
  Validate a dispatch id and the structured success receipt for ALL profiles; preserve nonzero
  child status. Current `set -eu` already propagates a failing `worker-start` (:9,36).
  Missing-id validation is conditional on `--agent opencode2` (:40-55), not universally absent.
- Discover/reconcile the retained master in the correct repository/worktree/Run before launch.
  A restart-invalid handle is uncertainty until positive process/dispatch evidence settles it.
  Historical restart/busy/skip-PM incidents are reports, not universal deployed guarantees.
- Replace lossy inbox startup with durable checkpoint/outbox handling; test pagination, replay
  and atomic commit ordering. Retain active and user-owned terminals; release only confirmed
  settled, owned, unretained workers. Existing `release-settled-workers.py:36-43` already
  enforces reclaimable/owned/not_requested and optional Run; do not rewrite it without cause.
- Prove deployed reporting before outbound activation; the parent spec's "later tool" narrative
  is stale against `roles/README.md`. No TUI-idle-as-success fallback.
- Section 8 remains an owner decision gate. Offline gap fixes can proceed independently;
  implementation location/language, wake policy and D14 sync activation cannot be assumed.

### SECURITY

**Threat boundary:** HTTP/issue text is untrusted; Paperclip and bridge are host-side services,
not new sandbox grants. The same host UID can read owner-only secrets: this design does not
isolate a malicious same-UID process. A company board credential is powerful at company scope;
client endpoint restrictions are defence in depth, not server-side credential attenuation.

- **HIGH — launch bypass:** Existing disabled non-HTTP agents remain runnable. Require a clean,
  reviewed inventory/quarantine and no active non-HTTP jobs before activation; drift blocks intake.
- **HIGH — credential exposure:** Owner-provision separate ingress secret and dedicated board key.
  Store secrets/state in 0700 directories and 0600 regular files; reject unsafe ownership,
  permissions and symlink targets. Supply secrets via protected files/credential facilities;
  never argv, inherited agent environment, briefs, issue comments or logs. Paperclip's header
  configuration must be protected/redacted too. No AI/provider credential is needed.
- **HIGH — forged/replayed launch:** Authenticate, validate trusted company/assignment/repo/Run
  mapping, re-check policy at dispatch, deduplicate receipts and reserve FIFO launch slots.
  Fixed argv arrays only; no shell interpretation or caller-selected profile/path/URL.
- **HIGH — duplicate master / false completion:** Persist launch intents and correlations; hold
  UNKNOWN after ambiguous calls or restart; require positive settlement before reuse/release.
  Successful candidate reports do not imply accepted macro completion.
- **MEDIUM — setup exposure:** No trusted-local quickstart on the real instance. Anonymous
  rejection must have an authenticated positive control; mere connection failure is not proof.
- **MEDIUM — SSRF / secret forwarding:** Both clients pin exact owner-configured origins/paths,
  refuse redirects, arbitrary proxying, URLs in issue text and metadata targets. The private
  endpoint exception does not restrict public egress; document any remaining host egress exposure.
- **MEDIUM — owner authority:** Post pending questions only. No approval-resolution endpoint,
  native START/consent, protected apply/commit, Antigravity prompt, or automatic next-phase action.
  Do not attach returned Paperclip runtime tools or connection instructions to agent authority.
- Log only bounded redacted ids/states/errors; no raw request bodies, headers or transcript dumps.
  Test secret canaries through all error/refusal paths and spawned-agent environments.

## 7. Phases and executable acceptance criteria

Phase order: 1 and 2 may run in parallel; 3 follows the dispatch unit of 2 and the decisions
it needs; 4 follows 2 and 3; 5 follows 1 and 4 plus owner approval. Every `scripts/**` unit
requires Tier 4 SECURITY review before the owner commits; no acceptance command grants consent.

The following are REQUIRED FUTURE test contracts, not tests claimed to exist or results claimed
to pass. The implementer creates `tests/test_paperclip_orca_bridge.py` in the owner-selected
implementation repository (section 8.1) with the exact classes/methods below, or supplies an
owner-approved equivalent runner if the language choice changes. Run from that repository:
each done check must collect at least one test and fail for a missing test/fixture, skipped test,
missing evidence, or failed assertion. Use disposable HOME/state and fake Orca/Paperclip for
offline tests, no live config or paid probes. Runtime checks consume sanitized evidence from
owner-authorized disposable probes; absent evidence is NOT_MET. None were run in this review.

### Phase 1 — Install and harden (owner)

- **S1 — Safe pinned setup.** Prove exact installed version, effective authenticated/private
  loopback configuration, user service settings, disabled telemetry/announcements/update notice,
  finite HTTP timeout, and fixed endpoint/header configuration. Anonymous issue access must be
  rejected while the dedicated authenticated identity can read the same fixture issue.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Install.test_authenticated_setup`.
- **S2 — D21 adapter inventory.** In an isolated no-CLI fixture, new non-HTTP agent creation is
  refused with 422; existing disabled non-HTTP agents remain discoverable and are quarantined,
  including queued/running work, before activation. An inventory containing one forbidden agent
  must fail activation; a clean HTTP-only inventory must pass.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Install.test_adapter_quarantine`.
- **S3 — Real HTTP contract.** Capture a disposable HTTP wake at a loopback listener; show
  agent/run/context fields, optional/missing company field handling, explicit timeout failure,
  2xx receipt semantics and ignored response body. Demonstrate scheduler-off still permits an
  automation wake and bridge reason policy rejects it when not allowed.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Install.test_wake_contract`.

### Phase 2 — Orca gaps (OpenCode 2, tests first)

- **S4 — Dispatch wrapper.** Fake Orca on PATH: fresh and reused OpenCode dispatches retained,
  actual non-OpenCode terminals not retained, nonzero child status preserved, empty/malformed/
  error-success receipts rejected for every profile, successful dispatch ids returned, Codex
  inline policy prepending preserved. No real launch in these tests.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Orca.test_dispatch_wrapper`.
- **S5 — Durable inbox.** An event between watcher runs is delivered; all pages are drained;
  crashes before/after event persistence or checkpoint commit neither lose nor double-apply it;
  heartbeat/noise filters cannot hide a terminal report. Unsupported pagination fails closed.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Orca.test_cursor_recovery`.
- **S6 — Reporting and terminal lifecycle.** Disposable evidence proves deployed
  `host_orca_report` settlement with correct Run/task/dispatch/own-terminal identity; wrong/stale
  reports are refused. Fake state proves busy/restart/unknown holds without duplicate masters,
  positive settlement permits reuse, and active/retained/user-owned terminals are not released.
  Idle without a report cannot become success.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Orca.test_reporting_lifecycle`.

### Phase 3 — Bridge inbound (home/language after owner decision)

- **S7 — Ingress and policy.** Exercise authorized wake plus bad secret/method/path/type/size,
  unmapped/Antigravity identity, cross-company/project/assignment, conflicting issue ids,
  disallowed reason, paused/pending-approval agent, exhausted/unreadable budget, missing tracker,
  traversal and symlink escape. Refusals produce no Orca launch and no unvalidated remote write.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Inbound.test_refusals`.
- **S8 — Role briefs and isolation.** Verify all four route classes, Codex command policy and
  Claude D5 constraints; malicious issue instructions cannot alter map/argv/authority. Canary
  credentials never reach fake agent argv/environment/brief/log; read-only tracker access works,
  repository write attempts fail, and no sandbox/network grant changes occur.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Inbound.test_profiles_isolation`.
- **S9 — Durable receipt and queue.** Same-key replay launches once, changed payload conflicts,
  busy FIFO ACKs without waiting for launch, queue survives restart, capacity/storage failure
  returns non-2xx. Concurrent deliveries serialize per repo; independent repos can progress.
  Policy revoked while queued prevents launch.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Inbound.test_receipts_fifo`.
- **S10 — Ambiguous launch recovery.** Crash at intent/invoke/receipt persistence boundaries;
  Orca timeout/stale handle/missing receipt never blindly retries. Reconciliation recovers the
  same dispatch or holds UNKNOWN for the owner; no second master or duplicate paid work.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Inbound.test_launch_recovery`.

### Phase 4 — Bridge outbound

- **S11 — Projection and outbox.** Correlated success -> in_review; failed/unverifiable ->
  blocked; only a confirmed accepted tracker boundary -> done. Ignore stale dispatch reports.
  Crash/retry/ambiguous remote write preserves intent, reconciles comments/status without
  duplicates, and never loses an event or overwrites a newer owner decision.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Outbound.test_projection_outbox`.
- **S12 — Immutable costs.** Dedicated identity can read budget and post costs for two mapped
  agents but cannot access another company; a single agent key's cross-agent report is refused.
  Verify issue/project/heartbeat attribution, fixed timestamp, exact retries, one recorded cost
  per dispatch, conflicting replay refusal, subscription/API/unknown billing, unpriced zero,
  and pending receipt when provider/model is missing.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Outbound.test_cost_receipts`.
- **S13 — Owner questions.** Correct pending approval payload/issue links; redaction and
  ambiguous-write reconciliation; approved/rejected board records cannot answer native consent,
  resolve approvals automatically, apply/commit, prompt Antigravity or resume a spent dispatch.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Outbound.test_owner_boundary`.
- **S14 — Host security.** Unsafe permissions/ownership/symlinks refuse startup; fixed-origin
  and redirect/proxy/metadata negative controls; positive fixed-endpoint control; canary secret
  redaction across all error paths; no repo writes, provider CLI subprocesses or sandbox grants.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Outbound.test_security_controls`.

### Phase 5 — One real task across two repositories (owner authorized)

- **S15 — End-to-end evidence.** After section 8 decisions and prior criteria pass, an approved
  bounded task crosses two mapped repositories, uses one retained master per repo and a new
  dispatch per unit, records cost receipts and accepted macro status against tracker evidence,
  survives one controlled bridge restart, and leaves no unowned one-shot sessions.
  Capture sanitized version/ids/timestamps/receipts and the implementer's executed results.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Acceptance.test_two_repo_evidence`.
- **S16 — Closure and recovery.** Evidence records every S1-S15 result, unresolved terms checks,
  owner decisions, limitations of delayed budgets and credential scope, and stop/rollback
  instructions. Stopping intake leaves active Orca work and repo trackers untouched; revoking
  bridge credentials stops new access without deleting data or manufacturing completion.
  No task is declared deployed merely because source was committed.
  **Done:** `python3 -m unittest tests.test_paperclip_orca_bridge.Acceptance.test_closure_recovery`.

### Recovery review disposition (claim ids from the prior review)

All prior NOT_MET claims were re-read against their cited source; the four HIGH security
concerns remain valid design risks. Corrections to the prior verdicts, not just the old draft:

- **C15 corrected; C24 / credential HIGH rationale narrowed:** the budget overview is NOT
  board-only. P:server/src/routes/costs.ts:346-351 calls company access and
  `assertCompanyCostReadAllowed` (:152-160), not `costReaderActor` (:88-92).
  Other cost-reader routes use the board guard. Cross-agent cost rejection (:195-198) holds;
  the dedicated company board identity remains a design choice with executable permission checks.
- **C26 corrected/retained:** `set -eu` and command substitution propagate launch failure;
  OpenCode missing-id can fail nonzero, while other profiles can return zero without validation.
  The defect is conditional receipt validation and terminal-reuse retention, not universally
  swallowed child errors (`scripts/dispatch-worker.sh:9,36,40-55`).
- **C18/C28/C32 evidence limitation retained:** historical restart/busy/skip-PM incidents and
  prior review provenance are not independently proved by present source. They motivate
  probes, never blanket claims of deployed behaviour.
- **C2/C4/C5/C8/C9/C10/C14/C16/C19/C21/C28/C29 retained and addressed:** preserve OPEN-6,
  D5/D23/D37; correct payload/setup/wake/adapter contracts, authenticate/deduplicate,
  classify routes, durable early ACK, deployed-report probe and five-phase executable criteria.
  No remaining NOT_MET verdict was dropped; C28's transcript-enforcement criticism holds.
- **C11/C22/C23/C25 clarifications retained:** exact-origin exception is not egress control;
  candidate is not macro completion; cost retries are immutable; pending approval is not consent.
  Configured reporting (C21) is not deployed proof. Section 8 choices remain open.

## 8. Owner decisions (2026-11-12)

1. Bridge language and home: Python script in this repository under `scripts/` (protected, owner
   commits), or its own small repository.
2. Whether Paperclip may wake agents on its own schedule (heartbeat scheduler) or only on
   assignment.
3. Who keeps Paperclip issues in step with repo trackers (D14, OPEN-5): the bridge automatically, or
   Tier 2 at each unit boundary.

Advice (Antigravity parallel plan, 2026-11-11; evidence, not approval): (1) Python standard library
under `scripts/`, so it shares the test suite and the owner-commit control; (2) assignment and
comment wakes only; (3) split by direction: the bridge writes Paperclip status, comments and cost;
Tier 2 writes repo trackers and Engram at unit boundaries; the bridge checks the issue's tracker
reference exists before dispatching.

**Decided (owner, 2026-11-12, verbatim):** "I approve the spec and the advised options for the 3 questions".
So: (1) the bridge is a Python standard-library script under `scripts/` in this repository (protected;
the owner commits it); (2) Paperclip wakes agents on assignment and comments only, with the heartbeat
scheduler disabled (approval-triggered wakes still need the section 3 controls); (3) sync is split by
direction: the bridge writes Paperclip status, comments and cost, Tier 2 writes repo trackers and Engram
at unit boundaries, and the bridge checks that the issue's tracker reference exists before dispatching.

## 9. Review record

- 2026-11-11, Antigravity parallel plan (owner-pasted, read-only). Accepted after file checks: agent
  sessions hold no Paperclip key (section 2); Orca gaps before the real task (section 7); no raw
  `terminal send` dispatches (sections 5, 6); persisted watch cursor and completion signal (section
  4); per-profile briefs (section 4). Corrected in its plan: `verifier_manifest.py` takes `check`, not
  `--check`, and covers only the verifier modules; `verify-workflow.sh` is not a done check (it
  mutates the live config and runs paid probes); `release-settled-workers.py` already releases any
  settled, owned, unretained worker; its spike S-4 is answered (retention is per dispatch).

- 2026-11-11, Codex Tier 4 recovery: re-verified prior NOT_MET/HIGH claims against Paperclip d9d5958 and local contracts; corrected C15 budget board-only claim and narrowed C24 credential rationale, retained C26's conditional-validation correction, qualified historical claims; added S1-S16 and SECURITY; structural review PASS as a draft only, no tests/builds/live probes or activation approval.
