# Q178 option 3 — isolated reviewer server implementation specification r4

2026-11-24. Tier 3 specification, not implementation, native review, installation authority or live certification.
Risk: HIGH — security/isolation, consumed relay contracts, concurrent lifecycle and owner-installed services.
Order: S1 → S2 + S2w → S3 → S4 → owner acceptance; S2 and S2w may be prepared independently but activate together.

## Decision and evidence boundary

Execute the six real `asi-review-*` agents on a dedicated authenticated OpenCode V2 server. Keep the main-side
gentle-ai one-shot transport, frozen materialization and admission unchanged. Only its admitted result reaches
the parent. Never run reviewers locally on the main instance, fall back to its built-in executor, or emulate a
reviewer with a direct model request.

Inputs, in precedence order: `q178-option3-plan-r3.md` (owner-recorded S0 facts),
`q178-option3-plan-r2-changes.md`, `q178-option3-plan-r1.md`, `q178-codex-contrast-r1.md`, and
`q178-s0-reviewer-probe/`. Paths in this paragraph are relative to `docs/specs/`.
The S0 kit is diagnostic, NOT production code: do not copy its prompt-head logging, raw-response files,
live-config/provider copying, permissive session policy or non-terminal `wait_reply` predicate.

Evidence inspected read-only:

* **Sandbox** `~/agent-sandbox-integration`, `master`, `eb3abc0749176ed67f3f7ee5604472a01ea22af8`:
  `opencode/plugins-v2/reviewer-relay-transport.ts`, `lib/relay-v2.ts`, `lib/v2-adapter.ts`,
  `opencode/plugins/lib/reviewer-relay-core.ts`, launcher/installer/conf, nono profile, systemd-user and threat model.
* **Workflow** `~/ai-workspace/workflow_optimisation-main`: `scripts/derive-v2-config.py`,
  `global-config/opencode.json`. These are source references, not authorization to edit that checkout.
* **Provider** `~/ai-workspace/review-src/gentle-ai`: tags `v4.5.0` and `v5.0.0`.
  Diffs of `internal/cli/review_opencode_transport.go` and `review_transport_capability.go` change only Go module
  imports `/v4` → `/v5`. v5 includes `internal/assets/opencode/plugins-v2/opencode-review-transport.ts`.

**(H)** means unverified implementation/runtime proposition or proposed surface, never an established S0 fact.
All new files and behavior below are proposed and unimplemented (H); listed existing source behavior is inspected
evidence only. No tests, builds, model calls, servers, installs or DB queries were run for this specification.
S0's zero failures establish behavior only on owner-tested OpenCode 2.3.2 outside nono, not integrated acceptance.

### Constraints that survive every slice

1. C1: equal effective model, variant and agent prompt for all six identities; effective tool set empty.
   Reviewer permissions may differ only toward deny. No rate-limit fallback or astra-sol-upgrade on the reviewer.
2. C2: exact `TRANSPORT_ISOLATION_SYSTEM` and exact provider-materialized user bytes, verified by UTF-8 SHA-256.
   The provider, not this client, owns roles, evidence, schema, nonce, binding and authority.
3. C3: no main reviewer session, Job, `<subagent>` report or Magic Context ingestion. Historical rows remain intact.
4. C4/C5: refuse unavailable model/capability; require owner-installed gentle-ai 5 compatibility, not downgrade.
5. Fixed executable + argv vector, `shell:false`, constructed environment, no caller-controlled command or endpoint.
   Broker remains dependency-free; no SDK, HTTP library or new broker operation is needed.
6. No secrets in repository files, generated OpenCode JSON, argv, logs, tool results or reports. The explicitly
   required password file and systemd credential source are private owner-provisioned runtime exceptions;
   OAuth persistence is likewise confined to reviewer storage. They are never copied into this repository.
7. Security files below are S17: implementation may stage source for owner review; **owner commits/installs S17
   changes**. This specification's separately authorized commit is not permission to commit those changes.

## S1 — gentle-ai 5 compatibility (~160 authored lines, mostly tests/docs)

### Exact surfaces

Sandbox: `broker/tests/reviewer-relay-transport.test.ts`, `broker/tests/v2-reviewer-relay.test.ts`,
`docs/manual-verification.md`, `docs/operations.md`.
Existing `opencode/plugins/lib/reviewer-relay-core.ts` and `opencode/plugins-v2/reviewer-relay-transport.ts`
are compatibility readback targets, not planned protocol rewrites. Provider source is read-only.

### Behavior and refusal

Retain `gentle-ai.provider-transport/v1`, `gentle-ai.opencode-relay/v2-staged`, fixed transport binary/argv,
start/prompt/complete/result sequencing and single-use nonce. The upstream Go import change is NOT a local
TypeScript import migration. Make only changes demonstrably required by fixtures/live 5.0.0 behavior; otherwise
S1 delivers compatibility tests and runbook, with zero production protocol changes.

Owner upgrades gentle-ai at the agreed activation window. Audit both V2 roots before restart: neither may load
the upstream `opencode-review-transport.ts`, which retains the unsafe local execution route. Do not run an
unscoped `gentle-ai sync` into either root; owner controls any managed-file cleanup and restoration.
Reject missing runtime capability, wrong relay declaration, agent mismatch, malformed/materialization-missing
frame, provider refusal, premature EOF and nonzero exit. No saved v4 recovery/repair command replay.

### RED first / proof

Add a failing compatibility fixture for each currently untested v5 contract invariant before adaptation; where
the wire is already correct, record baseline GREEN rather than manufacture RED. Positive prompt/result fixture
plus wrong-agent and missing-END controls must exercise the actual parser/spawn boundary. Re-run V1 fixtures:
installed `review-*` names and ordinary Tasks stay disjoint/unchanged. Owner later runs the real v5 transport;
static import-only diffs alone are not C5 acceptance.

## S2 — dedicated reviewer service and isolation (~380 authored lines)

### Exact surfaces (sandbox; all S17, owner commits)

New `scripts/secure-launcher-v2-reviewer.conf`, `scripts/start-secure-opencode-v2-reviewer`,
`systemd-user/secure-opencode-v2-reviewer.service`, `nono/profile/opencode-v2-reviewer-secure.json`,
`opencode/plugins-v2/reviewer-server-isolation.ts`, `broker/tests/v2-reviewer-server.test.ts`.
Change `scripts/install-user-files-v2`, `scripts/secure-launcher-v2.conf`, `scripts/rollback-v2`,
`broker/tests/v2-launch.test.ts`. S4 owns the final operational documentation.

### Launch, installation and credentials

Use the same pinned `V2_BIN`; separate root `~/.local/share/opencode-v2-reviewer`, fixed loopback
`127.0.0.1:4198`, empty non-git `<root>/location`, and disjoint config/data/state/cache/HOME.
Password: `<root>/secrets/server-password` (0700 secrets directory, 0600 regular owner-owned file).
Refuse symlinks in provisioned paths, unsafe ownership/modes, empty password, overlapping/canonical-aliased roots,
project cwd/location, missing config/plugin/profile/binary, missing referenced environment or unsupported version.
Do not generate a second password silently when a provisioned one exists.

Keep nono's own HOME/XDG outside the overlay: inject reviewer HOME/XDG only into the sandboxed server as the main
launcher does. Set `OPENCODE_DISABLE_PROJECT_CONFIG=1`, `OPENCODE_DISABLE_CLAUDE_CODE=1`, disable auto-update,
scope SQLite temp/npm cache beneath reviewer roots; do not inherit main HOME, MCP configuration or plugin env.
No Systematic HOME file requirement: this server deliberately has no Systematic.

Unit: explicit absolute ExecStart and WorkingDirectory, `UMask=0077`, bounded restart-on-failure, no inline
secrets. Use `LoadCredential=pool-proxy-key:<owner-private-source>` and read its runtime credential file in the
launcher, exporting `POOL_PROXY_KEY` only into the reviewer server. **(H)** installed systemd+nono credential
delivery and exact credential-source location need owner proof. Validate every `{env:NAME}` occurrence in
projected config, not merely the first match in a string. Refuse startup before binding if any is unset/empty.
Do not copy main OAuth credential-table rows: owner logs in under reviewer roots for Google.

The reviewer has its OWN `OPENCODE_SERVER_PASSWORD`, read privately and inherited only for built-in Basic auth.
The main trusted relay reads this exact password file in process; it is not forwarded as a main environment
variable, never sent to gentle-ai, and never exposed to main agent tools. Main nono gains only this exact-file
read and reviewer-port connectivity, NOT reviewer data/state/cache/config grants. OpenCode main `read` policy
must deny the whole reviewer root and secrets glob, including per-agent overrides (S2w).
This trusts reviewed in-process main plugins, not arbitrary code in that process; it is not an OS isolation
claim against the same-user owner or a compromised trusted plugin.

Profile grants only reviewer writable storage/location, read-only projected config/plugin and pinned binary/runtime
requirements; no project roots, main DBs, Magic Context stores, broker socket or `.git`. Network limited to
Google provider endpoints, loopback proxy 8788 and models source; listen only 4198. **(H)** minimal inherited nono
group grants, credential/login paths, DNS and provider routing must be checked under confinement, not inferred
from profile syntax. Do not copy the main profile's broad project/runtime/network grants.

Installer remains dry-run by default, validates the whole plan before writes, backs up differing non-secret
destinations and journals hashes using existing mechanisms. Install ONLY isolation entry and its required narrow
library dependencies into reviewer config; never mirror the main plugin array there. No secret bytes or hashes
in journal/backup tree. Owner provisions password/key separately. Rollback removes/restores only journal-matching
managed bytes, reports drift, leaves auth/DBs/private secrets untouched and never starts/stops services itself.
Owner starts reviewer before main; main service startup may remain available, but every review refuses until
reviewer attestation succeeds. No new main-unit dependency/drop-in is required for this fail-closed design.

### Reviewer isolation plugin

Reuse the literal `TRANSPORT_ISOLATION_SYSTEM` through a small dependency-free shared export if needed (new
`opencode/plugins-v2/lib/reviewer-isolation-policy.ts`, S17). Do NOT import the full core/spawn/broker machinery
into the reviewer entry. Tests pin the shared export against the existing core constant; no wording change.

For every context event, get persisted session metadata; require one of the exact six agents, no parent,
the fixed location, expected model/variant and a single binding created by the relay. Require exactly one user
message, exactly one text part and its hash equal to `metadata.expectedSha256`. Replace system entries in place
with the isolation literal. Refuse missing metadata, unknown agent, wrong hash, extra/synthetic/history/tool
parts, changed identity or multiple input. Metadata is a consistency binding inside an authenticated private
service, not a replacement for provider authority or proof against an owner with its password.
Throw for **every** `tool.execute.before`, including built-ins and future unknown tools; there are no exceptions.
S0 proves built-ins stay loaded, so `plugins:[]` by itself does not establish an empty tool set.

### RED first / proof

Failing fake-launch tests precede launcher edits: missing key/password, bad modes/symlinks, root overlap and
missing isolation module must cause zero server spawn. Hook fixtures mutate each binding/shape/hash/tool and
assert zero model invocation with a valid positive control. Installer dry-run/rollback tests prove no secret
copying and drift preservation. Owner validates real profile, starts the confined service, checks unauthenticated
and wrong auth = 401 and correct auth = 200, and proves denied filesystem/network access with positive controls.

## S2w — workflow projection (~140 authored lines)

### Exact surfaces (workflow repo; security/config surfaces owner commits)

`scripts/derive-v2-config.py`, `tests/test_derive_v2_config.py`,
`docs/upgrades/opencode-v2-operations.md`. `global-config/opencode.json` changes only if the canonical
secret-read denies must be extended; do not hand-copy/rewrite its six reviewer definitions.

### Behavior and refusal

Add explicit `--reviewer` projection mode to the existing derivation command with staging/target/apply discipline.
Its default target is `<reviewer-root>/config/opencode`; refuse V1/main targets and overlap. Main projection
remains unchanged except required main secret-read denial and prevention of upstream transport installation.
Generate from canonical `global-config/opencode.json`, not live config or stale sandbox fragment.

Project EXACTLY the six identities, with equal model/variant/prompt, plus only their required provider/model
configuration. Preserve provider env references, never resolve secrets into JSON. Refuse literal credentials,
unresolved file prompts, missing/extra asi-review identity or unknown model. Global and agent tool permissions
deny all; remove inherited allow/ask rules, do not copy the main permissions wholesale. No new primary agent:
any default/non-reviewer execution is denied by policy and the isolation hook.

Output `plugins:[]`, `mcp:{}`, share disabled and auto-compaction off; local isolation plugin comes from S2's
manifest only. Do not reuse `build()`'s COPY_DIRS/COPY_FILES: those currently include plugins, skills, MCP,
AGENTS and Systematic. Do not vendor fallback or astra aliases. Refuse unexpected existing files in reviewer
plugin/config discovery surfaces; normal sync currently never deletes extras, so successful copy is insufficient
to establish the allowlist. Report drift for owner handling rather than silently deleting it.

RED tests: a poison main config (extra plugin/MCP/permission/agent/secret) must not produce a usable reviewer
tree; positive fixture yields all six, expected provider references, identical agent fidelity fields and only
deny restrictions. Test main effective read policy for reviewer secrets even where agents formerly had
`read:"allow"`. Snapshot the ordinary main projection to pin its previous behavior. Owner reads derived config
with the actual V2 consumer, compares effective definitions, and confirms discovery via `/api/plugin`.

## S3 — main wrapper and fetch client (~400 authored lines)

### Exact surfaces (sandbox; all S17, owner commits)

`opencode/plugins-v2/reviewer-relay-transport.ts`, `opencode/plugins-v2/lib/relay-v2.ts`,
new `opencode/plugins-v2/lib/reviewer-server-client.ts`, `scripts/secure-launcher-v2.conf`,
`nono/profile/opencode-v2-secure.json`, `broker/tests/v2-reviewer-relay.test.ts`,
new `broker/tests/v2-reviewer-server-client.test.ts`.
`opencode/plugins/lib/reviewer-relay-core.ts` only for minimal reusable owned-invocation plumbing;
`broker/tests/reviewer-relay-transport.test.ts` pins unchanged V1 semantics.
Read/reuse `v2-adapter.ts` permission mapping; no rewrite of unrelated tool adapters or broker dependencies.

### Owned execution sequence

1. Synchronously transform built-in `subagent` once, without cached transformed definitions. Keep its input,
   description/options and ordinary-agent executor/result unchanged. Exact six names take the owned path only.
   Missing transform/permission/depth capability refuses; existing guard before-hook must prevent a local
   reviewer launch when replacement is absent. All main-side `asi-review-*` contexts independently refuse.
2. Before starting transport or network work: trusted caller/session/call identity; explicit awaited
   `permission.assert` for the same subagent action/resources; original depth policy; broker-allowlisted canonical
   caller root; reject caller sessionID, model/variant overrides, malformed binding and unknown reviewer name.
   **(H)** transform registration/reload precedence and depth facade still require installed-runtime proof.
3. Use existing core `startRelay`, root resolution, task classification, env construction and frame validator.
   One process-global owner keyed by caller session/call/agent, concurrency cap four, no duplicate before/after
   hook relay. Receive provider materialized bytes before remote prompt; no Go wire changes.
4. Fetch-only client uses fixed loopback origin, Basic `opencode:<password>`, redirect mode `error`, bounded
   streamed bodies and AbortSignal. Never caller URLs, SDK, query-string secrets, response-body errors or retries
   of mutating requests. Verify runtime/config/isolation capabilities before prompt. **(H)** production
   attestation representation must be implemented and tested; an unverified plugin list is not attestation.
5. Allocate exactly one fresh remote session, no parent, fixed title/location, exact agent, explicit resolved
   configured model/variant (to defeat V2's implicit default-model fallback), deny-only session restrictions,
   metadata `{expectedSha256, relayOwner, relayGeneration, invocationID}`. Bind returned id BEFORE one prompt.
   S0 establishes server-allocated create; client-chosen id acceptance was NOT proven. Do not depend on r1's
   preallocated-id hypothesis: bind the server-returned identity before wake. Ambiguous create response refuses
   and enters orphan cleanup; never repeat create blindly.
6. `POST /api/session/:id/prompt {text}` once. 200 means queued, NOT success. Poll
   `GET /api/session/:id/message` under the original deadline. This is the S0-proven HTTP path, not an invented
   `/context` route. **(H)** pagination, input identity, explicit model/variant field shape, completion fields and
   config-attestation endpoint need a bounded owner contract probe before production inference is enabled.
7. Read V2 `type`-keyed messages. Require the single exact submitted user input and a unique terminal assistant
   for the bound session/agent/model/variant, followed by terminal `idle` with `outcome:"succeeded"` and no error.
   Exclude idle/control records from the logical `[user, assistant]` pair. Do not confuse context-hook `role`
   objects with HTTP message records. Reject extra input/assistant runs, tool/retry/incomplete parts, overflow,
   compaction, missing pages, failed idle and unknown finish/error shapes; never choose an arbitrary last page.
8. Concatenate ONLY ordered text parts of that final assistant with no separator/trim/reserialization; never
   include reasoning, tool output or historical assistant text. Claim completion synchronously once; forward
   exact bytes through original nonce-complete; wait for Go admission AND transport EOF/successful exit.
9. Return only provider result as `content`, `output.status:"running"`, `metadata.truncated:false` (P2 precedent);
   no raw remote text, session id, exception body or credentials in any parent-visible field. Preserve the
   proven result shape only after installed-host confirmation (H). Finally delete the owned reviewer session
   after readback/capture; deletion failure is cleanup failure, not permission to resubmit a captured result.

Main context refusal must also reject a directly selected asi reviewer session outside subagent dispatch;
an unbound or expired reviewer never runs a generic prompt. Installed `review-*` lanes remain disjoint, but
upstream local transport absence is an activation prerequisite, not a fallback lane for Q178.

### RED first / proof

Fakes must first show the old wrapper creates local review execution; new tests expect zero original-executor
calls and zero main reviewer sessions. Assert permission denial/depth rejection produces no spawn/HTTP; ordinary
agent sentinel returns byte-identically via original executor. Feed type-keyed successful/failed idle fixtures,
provider 401, partial stream, changed model, duplicate assistant/input, oversized pages, redirects, missing hooks
and exact 60-KB Unicode result. Require the complete frame once and only provider output at the parent boundary.
Use actual core fake spawn, not a second implementation of its framing. Owner proves real runtime APIs marked
(H) before enabling any production slot, then checks all six agents under native gentle-ai 5.

## S4 — failure closure, sweep, regression and runbook (~280 authored lines)

### Exact surfaces

Sandbox: client/relay files and tests from S3; new `broker/tests/v2-reviewer-failure-paths.test.ts` (S17);
`docs/operations.md`, `docs/manual-verification.md`, `docs/threat-model.md` (S17 security documentation).
Workflow: `docs/upgrades/opencode-v2-operations.md` from S2w. No database migration or historical-row deletion.

### Lifecycle/refusal contract

Keep the existing 2,700,000-ms TOTAL deadline, four-relay cap, 4-MiB stdout frame and 64-KiB stderr bounds.
HTTP/readback buffers and observations are bounded before allocation; honor Go's stricter artifact limits.
No global lock across inference. Poll initially; event completion is an optional optimization (H), never a
reason to accept idle without persisted readback or restart the deadline.

On parent abort/deletion, deadline, disposal/reload, provider exit, remote error/deletion, auth/capability drift,
server loss or bad readback: settle once with bounded typed refusal, abort reads, POST
`/api/session/:id/interrupt?resume=false` under a short separate cleanup timeout, close provider process/pipes,
clear timers/registrations, retain bounded generation tombstone. Sanitize all errors to fixed categories;
never echo fetch/SDK/provider bodies. No raw output in debug mode. An interrupted/failed slot is not repaired
by subsequent success, follow-up prompt, retry or alternate agent.

At relay start and after reload, sweep owned stale active sessions before new inference. Proposed endpoint
`GET /api/session/active` and its pagination/shape are **(H)**, NOT a S0 fact. Validate a supported enumeration
contract first; if unavailable, refuse new captures rather than silently skip cleanup. Share one sweep promise
per process generation; skip registrations still live in that generation, interrupt only positively identified
stale Q178 sessions and never sweep another live instance's sessions. **(H)** exclusive main-service ownership
and crash-generation identification need host proof; ambiguous ownership blocks activation. No global delete.
Normal successful readback deletes its own session; failures interrupt then delete only confirmed stopped,
owned sessions. Failed cleanup is reported content-free and keeps new captures blocked until owner resolves
the orphan. A stopped network client cannot prove remote inference stopped: document this residual explicitly.

RED tests cover two overlapping same-agent calls, fifth-call refusal, duplicate callbacks/completion, late
responses after abort/reload, lost create/prompt acknowledgement, remote loss mid-run, failed interrupt/delete,
stale-versus-live sweep and provider crash. Positive control proves the fake can observe an actual inference,
raw leak, prohibited tool call and orphan. Assert no fallback, no second prompt/complete, bounded cleanup,
secret-free output and unchanged ordinary/V1 behavior for every shared path.

### Implementer verification commands (NOT executed for this spec)

In sandbox repo, RED each relevant new test before production edits, then focused GREEN and full broker suite:
`bun test broker/tests/v2-reviewer-server.test.ts broker/tests/v2-reviewer-server-client.test.ts
broker/tests/v2-reviewer-failure-paths.test.ts broker/tests/v2-reviewer-relay.test.ts
broker/tests/reviewer-relay-transport.test.ts broker/tests/v2-launch.test.ts` (one command, shown wrapped),
then `bun test broker/tests`. In workflow repo: `python3 -m unittest tests.test_derive_v2_config -v`,
then `python3 -m unittest discover -s tests`. Test roots/caches go outside worktrees; commands are for the
implementer, not an instruction for this spec worker to execute. Syntax/type tests never replace plugin load,
confined launcher execution or consumer config read. Record exact observed RED/GREEN or honest exception.

## Owner activation and acceptance — all still pending (H)

No merge/deployment-complete claim until owner records these proofs with versions, source hashes and bounded
content-free counts/digests. Restart remains the owner's action; do not resume a consumed historical slot.

1. Review and commit S17 sources, provision private password/key, authenticate Google using reviewer HOME/XDG,
   dry-run/install sandbox files, derive/apply reviewer and main projections, inspect plugin inventories.
   Upgrade gentle-ai to approved 5.0.0; verify no upstream transport in either V2 root. Owner starts reviewer,
   then restarts main. Record rollback backups/journal; no agents install/restart these services.
2. Prove separate authoritative roots/DBs and denied main-agent reads of reviewer storage/secrets, plus denied
   reviewer access to main stores/projects. Real nono profile and systemd credentials must work. Plant a harmless
   project plugin canary: absent under disabled discovery AND present in an isolated enabled-discovery positive
   control. Check no npm/Magic Context/Systematic/AFT/fallback/MCP/automation/warming hooks on reviewer; built-in
   tools may be loaded but none may be effective or executable.
3. **C1:** compare canonical-derived main and reviewer effective model/variant/agent prompt for each six names,
   treating absent variant distinctly from fabricated defaults. Owner's installed config, not the illustrative
   model list in a plan, is authoritative. Prove empty effective tools and every attempted built-in/tool denied
   before execution; include a diagnostic allowed-tool positive control in disposable non-production roots.
   Prove model unavailable/rate limited fails, never defaults/falls back. Verify model/variant at actual inference
   boundary and completed assistant, not merely JSON config. **(H)** final boundary instrumentation availability.
4. **C2/C3:** use authorized harmless frozen slots for all six (including refuter/validator), compare exact system
   literal/user hashes at reviewer context/pre-provider boundary, observe exact nonce/result binding. Exercise a
   60-KB result. Main has zero reviewer sessions, reports, queued synthetic steer or raw parent content at success,
   failure, interruption and later work/restart. Only Go's admitted result is parent-visible.
5. **Magic Context DB proof:** identify the ACTUAL main `context.db` path read-only from the running consumer
   (H), do not guess its root/schema. Record reviewer session IDs privately and harmless unique input/output
   canary digests; after indexing delay, subsequent main turn and restart/reconciliation, inspect relevant
   session/message/search/embedding tables for those IDs and canaries. Require **zero new reviewer-session rows**
   and no input/output ingestion/retrieval. Use a normal main session canary as positive control that both
   input and final-output indexing/search probes detect data. Do not print raw output or edit DBs; historical
   rows are neither removed nor counted as new implementation leakage. Row absence alone without a working
   positive control is no proof. A wrong DB, incomplete schema coverage or unverified timing is UNVERIFIED.
6. **Refuse-on-failure:** owner exercises server-down/wrong-password/missing-key/model-error/deadline/abort,
   concurrent calls, reload/restart and orphan sweep. Verify no fallback, no duplicate complete, bounded stop or
   explicit unresolved-orphan refusal, no raw/error/credential leak in logs/results. Run native review of Q176
   only through newly issued current gentle-ai continuations after these gates; never manufacture a verdict.

Rollback: owner stops reviewer use first, restores hash-matched main plugin/config/profile/unit bytes using the
install journal/backups and approved derivation source, then restarts as needed. Retain reviewer DB/credentials
and old memory for evidence. A restored unsafe local relay is NOT an acceptable working review path: keep Q178
capture disabled/refusing until the isolation boundary is restored. No downgrades or silent local recovery.

## Delivery accounting and unresolved gates

Forecast: S1 160 + S2 380 + S2w 140 + S3 400 + S4 280 ≈ **1,360 authored lines**, additions plus deletions,
including tests/docs, excluding generated projection. Estimates are planning guidance, not permission to omit
tests or split one invariant across unsafe activation points. Separate owner-reviewed commits per slice and
repository; each security work unit carries its tests/docs, and no whole-branch native-review candidate.

S17 owner-commit set includes every sandbox plugin/core/library/manifest/launcher/installer/rollback/profile/unit,
security acceptance test and threat-model path named above; workflow derivation/config/secret-read policy and
its security tests are also owner-controlled global security configuration. Ordinary runbook/spec prose is not
executable activation authority. No broker package/lock/dependency edits, binary patches, cache edits, upstream
provider edits, live-file hand edits, remote operations or service restarts are implementation-worker scope.

Remaining hard gates (H): confined reviewer profile and exact runtime grants; systemd key delivery; installed
V2 transform/depth/permission and explicit session-model APIs; terminal paging/provenance/finish shape; trustworthy
config/isolation attestation; active-session enumeration and generation-safe exclusive sweep; pre-provider
fidelity observation; complete main context.db ingestion proof; integrated v5 result shape; OpenCode 2.4.x
compatibility (not installed in S0). Refuse unsupported/unproved capabilities rather than claiming ready or
adding guessed API fields. Polling avoids dependence on unproved event-stream completion. S0 auth, context hook
replacement/throw, disabled project discovery, parentless create, async prompt, message/idle readback,
interrupt/delete and six-model responses remain established facts, not reopened hypotheses.
