# Q178 option 3 r5 — isolated reviewer relay and failure closure

2026-11-25 · D1 implementation specification · **HIGH risk** (isolation boundary, S17 paths).
Keep reviewer inference on the dedicated authenticated OpenCode V2 server. The main OpenCode process owns the
one-shot relay; only the result admitted by gentle-ai may reach the parent. No local reviewer, direct-model
substitute, transport downgrade or fallback lane. Order: S1 → S2 + S2w → S3a → S3b → S4 → owner acceptance.

## What this revision replaces

This document replaces S3, S4 and the delivery estimates in [r4](q178-option3-spec-r4.md). The r4 constraints
C1–C5, S1/S2/S2w, S17 ownership, owner proofs and rollback remain normative except for the explicit deltas below.
For disagreements about observed behavior, [S0b results](q178-s0b-results.md) supersede the
[r4 Opus check](q178-option3-spec-r4-opus-changes.md) and [S0 plan](q178-option3-plan-r3.md); the latter remains
evidence for its unaffected observations. Neither probe certifies the integrated or confined installation.

| S0b | Observed on V2 2.3.2 | Implementation decision |
|---|---|---|
| B0a–c | `/api/plugin` omitted loaded file hooks; `/api/agent` omitted configured reviewers; `build` and `general` advertised allow-all. | Neither endpoint attests isolation. Pin launch inputs and require fresh authenticated hook readiness. Explicitly neutralize built-in agents. |
| B1 | Create accepted an explicit mismatched model and persisted it. | Bind configured identity at create, at the hook and on readback. HTTP acceptance alone proves nothing about agent/model fidelity. |
| B2/B6 | Explicit title stayed fixed; one routed model request was seen in the probe; experimental wait returned 204; message pages were newest first and cursor-based. | Always set title. Wait is a wake-up hint only. Require complete persisted readback and terminal success. One observed request is not a guarantee for other lanes or builds. |
| B3 | Session list carried metadata. `active` returned `{}` while idle. | Use metadata on the session list for ownership; neither the active endpoint alone nor an idle `{}` proves safe cleanup. |
| B4 | A before-tool throw blocked tool output but the model replied and the run still ended `succeeded`. | Retain deny + throw; refuse any tool part independently of idle outcome. |
| B5 | Bodies from 1 to 16 MiB were accepted and the hook observed intact prompt hashes. | 16 MiB is a tested size, not a server ceiling; apply a client ceiling and preserve stricter provider limits. |

## In-flight slices — explicit deltas only

- **S1: no change.** Keep the gentle-ai 5 contract and V1 controls unchanged.
- **S2 (B0a/B0b):** extend the existing launcher, installer, unit/profile, isolation plugin and launcher tests
  to implement the launch measurement and readiness handoff below. The existing owner-provisioned password file
  becomes the seed for a per-start Basic credential; no second stored password. Allow main to read only the seed
  and the fixed readiness record, not the reviewer config, plugin, data, state directory or cache. Require the
  hook to arm only in the intended reviewer roots and publish readiness only after validation and hook
  registration; use pinned non-debug logging. No change to the frozen system literal or tool-hook blanket deny.
- **S2 (B0c/B1):** the context hook validates the exact four metadata keys and types defined below, persisted
  agent/provider/model/variant (against independently loaded config, not caller metadata), fixed canonical
  location and null `parentID`, on every context event. Reject built-ins, unknown identities, missing effective
  identity and mismatches before inference. Any required field the installed hook cannot observe is a hard gate.
- **S2w (B0a–c):** remove `/api/plugin` and `/api/agent` as acceptance authorities. Keep exactly the six canonical
  custom reviewer definitions. Disable or explicitly deny every built-in agent (`build`, `general`, `explore`,
  `plan`, `compaction`, `title`, `summary` on the pin); prove no effective inherited allow/ask. Hidden is not
  disabled. A built-in needed by the runtime must still be non-invocable as a reviewer and unable to run a
  tool or an auxiliary model call. An unneutralized built-in or unknown runtime inventory blocks activation.
- **S2w (B0a/B0b trust handoff):** extend the existing secret-read deny to the complete file-access surface,
  including `read`, `grep`, `glob`, `list`, `aft_zoom`/`aft_outline`, `ast_grep_search`, `codegraph` and
  `external_directory`, with per-agent overrides and wrapper aliases covered. The manifest anchor, credential
  source, password seed and readiness record are not agent-readable or writable. If a tool cannot enforce a
  path deny, withhold it from contexts that can reach the protected paths. Keep ordinary project reads unchanged.
  The fixed files needed by the trusted main plugin get exact-file nono reads only; the credential source
  stays outside **all** main nono/OpenCode read grants. Prove those semantics on the real host, including
  process environment isolation; config syntax alone does not prove the bound.

## Attestation — approved launch bytes and a live generation

**Why not just hash the config and trust a recent self-report?** Matching bytes at rest do not establish what
the listener loaded. A timestamp and a static password let a record from one start be accepted against another.
Use the S0b proposal's two sources, but bind them to the same authenticated launch generation. This is local
attestation under the r4 trusted-owner/launcher/plugin model, not remote attestation or protection against a
compromised owner, binary or trusted in-process plugin.

1. **Approved manifest.** Owner install activates an immutable manifest pinned on the main side, independent
   of reviewer-writable storage. It binds manifest version, canonical role roots and location, V2 version and
   binary SHA-256, config SHA-256, exact plugin discovery file set and SHA-256s (including narrow transitive
   imports), the six agent IDs with provider/model/variant and prompt digests, and denied/disabled built-ins.
   Include launch/discovery policy and nono profile hashes. Hash the actual selected inputs, reject extra
   discovery sources, symlinks, unsafe owners/modes and overlapping roots. The reviewer launcher checks them
   before `serve`; reviewed inputs and resolution paths must be non-writable to both confined processes and
   unchanged for the life of that server. Stop before replacing inputs. The wrapper checks the main anchor and
   matches the measured identity on **each** invocation; do not widen main's read grants to re-hash reviewer
   storage itself. The owner verifies the effective discovery paths and safe grants. `/api/info` checks version
   only; `/api/plugin` and `/api/agent` may be diagnostic but cannot establish membership or absence.
2. **Fresh readiness.** Under exclusive reviewer-service ownership, the launcher generates a fresh CSPRNG
   128-bit lowercase-hex start ID and uses a domain-separated HMAC-SHA-256 over the start ID and approved
   manifest digest with the password seed to derive the Basic password. Only the reviewer server receives
   the derived password in its constructed environment; the main trusted relay derives it in process. Clear
   the previous readiness slot before start. The isolation hook verifies its expected roots, the launch
   measurement and its loaded policy; after both hooks are registered it atomically publishes a private,
   bounded readiness record with schema version, start ID, manifest digest, measured version/config/plugin
   identity and the verified agent/built-in policy. This is a self-report, not proof that unpinned plugins
   are absent. Only the reviewer service may publish it; main gets read-only access to the final fixed file,
   not its staging directory. A missed or failed hook must leave that generation unavailable.
3. **Verify the listener.** Before create, use only the fixed `127.0.0.1:4198` origin and the credential for
   that exact record; authenticated `/api/info` must return the pinned version. Bind the start ID to the
   invocation and all requests, including cleanup; check readiness has not changed before prompt, after
   readback and before handing off COMPLETE. Never refresh credentials or follow a redirect mid-invocation.
   Missing, malformed, untrusted, stale or mismatched evidence refuses. A stable record from a dead start is
   not sufficient: the listener must accept its derived credential, and owner proof must show missing,
   wrong and previous-generation credentials rejected. A listener change blocks delivery even if the version
   is unchanged. Readiness schema, safe fixed-file publication under nono and authenticated generation binding
   are implementation/owner gates, not S0b results. Do not substitute a timestamp or a static password if
   any of those gates cannot be proved.

## S3 — main wrapper and bounded fetch client

**S3a surfaces (sandbox, S17):** new `opencode/plugins-v2/lib/reviewer-server-client.ts` and
`broker/tests/v2-reviewer-server-client.test.ts`. Own the attestation reader/validator, HTTP contract and fixture
tests. No production dispatch or runtime grants in this PR.

**S3b surfaces (sandbox, S17):** `opencode/plugins-v2/reviewer-relay-transport.ts`,
`opencode/plugins-v2/lib/relay-v2.ts`, `scripts/secure-launcher-v2.conf`,
`nono/profile/opencode-v2-secure.json`, `broker/tests/v2-reviewer-relay.test.ts`,
`broker/tests/v2-launch.test.ts`; `opencode/plugins/lib/reviewer-relay-core.ts` only for minimal owned-invocation
plumbing, with `broker/tests/reviewer-relay-transport.test.ts` pinning unchanged V1 semantics. Changes to the
client/test from S3a are in scope only for their integration seam. Reuse `v2-adapter.ts` permission mapping.
Pin the client and its imports in the existing main install inventory as needed; main `V2_PLUGIN_FILES` must
never contain the isolation entry or its policy library. Keep broker dependencies and operations unchanged.
Pin port 4198, exact-file reads and plugin inventory in launch parity tests. Until S4's ownership gate exists
and the owner accepts the integrated slice, the reviewer dispatch path must stay closed.

### Dispatch and request contract

1. Synchronously transform built-in `subagent` once without cached transformed definitions. Ordinary agents
   keep the original schema, executor and result byte-for-byte. The six reviewer names take only the owned
   path; the independent before-hook and main context hook refuse local/direct reviewer execution, even if
   the transform is missing. Before any spawn or HTTP, validate caller/session/call identity, await the
   original permission for the same action/resources, enforce original depth and canonical broker root, and
   reject caller sessionID, overrides, unknown reviewer name or malformed binding. Installed hook ordering
   and permission/depth capability still need owner proof.
2. Reserve the caller session/call/agent once, with a process-global four-relay cap. Attest the listener,
   satisfy S4's startup/sweep gate bound to that generation, then use existing `startRelay`, validated frame
   reader, task classification, root/env construction and fixed transport argv (`shell:false`). Receive
   provider-materialized prompt bytes intact. Keep one end-to-end monotonic 2,700,000-ms deadline from
   reservation; no per-stage reset.
3. Reject an oversized Go frame before allocation (existing 4 MiB stdout and 64 KiB stderr ceilings; use stricter
   provider limits where applicable). Reject a serialized prompt JSON body over 16 MiB **including escaping**
   before fetch; count UTF-8 bytes, not code units, and never truncate. Bound response streaming, headers/body
   parsing, cursor lengths, page count, item count and aggregate bytes before accumulation. S3 defaults:
   at most 32 message pages, 64 records per page, 2 KiB per cursor, 16 MiB per decoded JSON body and 32 MiB
   across one terminal readback, under the same deadline. Do not allocate from claimed lengths or trust a
   content-length header in place of stream bounds. Abort on overflow. Never persist raw prompt or output
   outside the isolated server's own store.
4. `POST /api/session` once with fixed non-user title and location, exact reviewer, null parent by omission,
   deny-only permissions and exact configured `model: {providerID, id, variant?}`; omit `variant` only if the
   configured variant is absent. No main-side or server defaulting. Bind the server-allocated ID **before**
   prompt, verify create identity against persisted session readback, and reject any unsupported mapping.
   Verify the exact wire representation for all six against sanitized fixtures from the installed pin, including
   absent variant. Metadata key set is exactly `{expectedSha256, relayOwner, relayGeneration, invocationID}`:
   lowercase 64-hex SHA-256 of exact UTF-8 text, fixed owner literal `q178-reviewer-relay/v1`, lowercase
   32-hex CSPRNG main ownership generation, lowercase 32-hex CSPRNG invocation ID. IDs are generated by the
   relay, never taken from caller input or substituted for the Go nonce. No extra keys/coercion. Require
   metadata equality and persisted agent/location/null parent/model/variant at bind; require them again on
   terminal readback. A lost/ambiguous create acknowledgement is an orphan condition, not a retry signal.
5. `POST /api/session/:id/prompt {text}` exactly once (200 means queued). The hook verifies one user message,
   one text part, exact SHA-256 and identity, replacing the system entries with `TRANSPORT_ISOLATION_SYSTEM`.
   Use the pinned `/api/experimental/session/:id/wait` bounded by the original signal/deadline, or use
   bounded polling of persisted messages when wait is not selected for the pin. A 204 is not success. Wait
   cannot authorize retrying a prompt, changing credentials, or relaxing readback. No caller URL, proxy, SDK,
   redirects, query-string secrets or raw HTTP/provider error bodies in a result or log.

### Readback and delivery

Use `/api/session/:id/message?limit=...` and its opaque `.cursor.next` via the `cursor` query parameter,
on the exact authenticated session. Read newest to oldest until a validated end; never use `.previous` to
advance. After persisted terminal evidence exists, verify a stable newest terminal boundary after traversal
(or use an owner-proved consistent snapshot). Reject cursor cycles, duplicate records, missing/partial
pages, a moving terminal boundary, unsupported controls or unrecognized finish/error shapes. Pin the
sanitized on-wire schema and provenance fields from the owner evidence; do not invent names for unobserved
fields or accept unconstrained JSON. If the needed field is missing on the message, it needs equivalent,
unambiguous per-run provenance from that pinned runtime; otherwise refuse.

In chronological order require exactly one original `user` record, one completed `assistant` for that
session/agent/model/variant, then one terminal `idle` with `outcome:"succeeded"` and no error. Compare the
submitted text exactly (hash and shape); reject unknown, tool, retry, compaction or incomplete parts anywhere
in the run, even if the idle record succeeds. Recognized reasoning is never included in output. Concatenate
only the assistant's ordered text parts with no separator, trim or reserialization. Reject empty/missing
text and any artifact beyond Go's limits. These are HTTP `type` records, not hook `role` objects.

After stable readback and confirmed cleanup, claim COMPLETE once and transmit exact bytes on the existing
nonce-bound transport. If cleanup cannot be proved, send no COMPLETE. Return only Go's admitted result after
successful process exit and EOF: r4's `content`, `output.status:"running"`, `metadata.truncated:false` shape,
subject to installed-host proof. No raw text in metadata, errors, exceptions or output. A late callback cannot
settle a superseded invocation. Once COMPLETE is sent it is never repeated, including on uncertain admission.

**RED / proof:** poison fixtures for wrong/stale launch identity, extra module, missing hooks, wrong password,
redirect, truncated page/stream, cursor cycle, moving terminal snapshot, wrong session/model/variant, tool
part + successful idle, failed idle/provider error, hidden extra assistant/user, unsupported finish, oversize
UTF-8/escaping and exact 60-KB Unicode result. Assert exact refusal and zero forbidden operations at each seam.
Use the existing fake core spawn; prove no original executor call or main reviewer session even on failure,
and preserve ordinary/V1 results. Add real installed-version contract proof before activation, not a second
transport parser or copied probe as production code.

## S4 — settle once, prove orphan closure, operate safely

**Surfaces:** S3 client/relay files and tests, new `broker/tests/v2-reviewer-failure-paths.test.ts`, sandbox
`docs/operations.md`, `docs/manual-verification.md`, `docs/threat-model.md`, and workflow
`docs/upgrades/opencode-v2-operations.md`. S17 owner rules apply to security paths. If an ownership lock or
dirty marker needs an extra installed path or sandbox grant, declare that exact S17 surface for owner review;
no broad writable/readable grant, new broker operation, DB migration or historical-row deletion.

### Closed refusal codes

Only the following literals may appear as Q178 refusal codes. Preserve the existing provider protocol; this
is a closed main-relay mapping, not a new wire verdict. Emit a fixed, content-free message, never arbitrary
exception text, candidate data, paths, session IDs, cursors, secret values or upstream error payloads.

| Code | Trigger |
|---|---|
| `local_reviewer_refused` | Main-local/direct or unknown reviewer execution, override or unbound caller request. |
| `permission_denied` | Awaited original permission denies, or original depth/root authorization rejects. |
| `capability` | Missing runtime/transport/hook capability; unsupported version, identity or attestation mismatch; malformed provider handshake/frame, materialization or admission contract. |
| `auth` | Unsafe/missing local credential or reviewer HTTP 401/403; not the model provider's 401. |
| `reviewer_unavailable` | Transport/network/server loss without stronger classification; four slots already reserved. |
| `model_failed` | Bound persisted terminal result explicitly failed or carried a recognized provider error; includes provider authentication/rate-limit failures, with no default model or retry. |
| `readback_invalid` | Ambiguous or invalid create/readback shape, provenance mismatch, prohibited parts, missing pages, unknown finish/error or bounds violation (including prompt body cap). |
| `deadline` | Original monotonic inference deadline expired. |
| `aborted` | Parent abort/deletion, disposal or reload won settlement. |
| `cleanup_blocked` | Gate cannot prove safe ownership/enumeration/closure, or current failure leaves a possible owned orphan. |

Use the first synchronously claimed terminal cause (`deadline` vs `aborted` follows the first observed event);
if one record is both malformed and failed, classify `readback_invalid` unless a valid terminal failure is
established. On unproved closure, return `cleanup_blocked` before releasing the invocation and record the
original cause as a content-free diagnostic from the same enum. Future dispatches refuse `cleanup_blocked`
before spawn/create until the gate is cleared. Never turn a prior refusal into a successful late response.

### Ownership and sweep

- Establish one exclusive main relay owner per reviewer storage/service, with a process-lifetime OS-backed
  lease (no PID-only test, TTL steal or blind unlink). Keep one bounded sweep promise before new inference and
  after reload, and serialize sweep with the admission/reservation boundary, not across inference. Keep live
  reservations through reload until drained or fenced. Unknown exclusivity is `cleanup_blocked`.
- Write a private durable dirty fence **before** sending create or prompt, covering pending operations through
  clean retirement. Refuse if it cannot be recorded. The fence identifies only start/ownership generation,
  invocation and operation state (and the bound session ID when known), not prompt or result bytes. Keep the
  lease and fence in fixed owner-installed private relay state outside agent access and Magic Context discovery;
  active entries are not orphans while their exact live reservations can account for them. Dirty state survives
  crash/reload. A missing POST acknowledgement cannot be cleared just because a list is empty:
  the old request might still allocate or wake a session. Require a proved-quiescent request handler, or owner
  termination of the old reviewer generation followed by an attested new generation on the same store and a
  full sweep. Do not let a new owner start normal requests while that fence remains unresolved.
- Enumerate **all** `/api/session` pages on the attested listener and fixed reviewer location, with a bounded
  verified cursor/schema contract. S0b proves metadata presence, not full session-list traversal semantics.
  `/api/session/active` is supplementary; its idle `{}` proves neither pagination nor quiescence. Correlate
  exact metadata, location, parent, configured reviewer identity and owner-generation records; re-read the
  candidate by ID before any mutation. Skip every still-live reservation. Do not mutate a session that fails
  proof of ownership; unexplained reviewer activity, incomplete enumeration or a generation that could still
  be live blocks new dispatch. No global delete, age-based ownership inference or deletion of unrelated history.
- On abort, expiry, disposal, provider exit, server loss or invalid readback, latch outcome, abort reads, stop
  the provider process and pipes, clear timers and retain a bounded generation tombstone. Cleanup uses a
  separate short timeout (5 seconds total per invocation; startup sweep gets at most 30 seconds total).
  For a positively owned possibly running session, call `POST /api/session/:id/interrupt?resume=false` once;
  confirm stopped through the pinned status/readback contract before DELETE. For a positively owned completed
  session, DELETE directly. Confirm absence by authenticated readback on the same bound generation. Never treat
  an interrupt acknowledgement, socket close, timeout or unauthenticated/mismatched 404 as proof. An unreadable
  or reappearing session keeps the fence; no blind retry of mutations. A later owner recovery is a new gated
  sweep, not a retry of the slot. Even confirmed local termination does not prove upstream compute stopped.

**RED / proof:** concurrent same-agent calls vs fifth reservation; duplicate completion and late callbacks;
parent abort/deletion, deadline, provider crash and reload; lost create/prompt acknowledgements including a
delayed create after an empty list; cursor failure; same-generation live vs positively stale; second owner;
failed interrupt, still-active despite acknowledgement, definite deletion vs ambiguous 404, restart with a
dirty fence. Pin one settlement, zero fallback, zero second prompt/COMPLETE, no foreign mutation and no raw
leaks. Require positive controls for actual inference, leak detection, effective tool invocation and orphan
visibility; a vacuous all-zero probe is not proof.

### Runbook and activation gates

Run r4's focused RED/GREEN and full broker/derivation suites in isolated test roots, including launcher parity
and the S3/S4 named tests. They do not replace installed proof. Preserve the r4 owner acceptance gates, in
particular real confined plugin load and effective permissions, systemd credentials, unchanged `review-*` and
ordinary Tasks, actual gentle-ai 5 admission, and the main Magic Context DB zero-ingestion proof with working
positive controls. Add these owner checks before enabling any production slot:

1. Prove approved hashes, exact discovery, correct readiness/auth, generation rollover, and refusal on a valid
   password with missing/mismatched readiness or same-version wrong listener. Prove exact-file read-only nono
   grants and deny each main file-access path and agent override with positive controls; prove the main target
   cannot read the credential source or server environment, and never loads the isolation plugin/library.
2. Prove empty effective tools, the built-in policy, exact model/variant and prompt/system fidelity for all six
   lanes at the actual inference boundary. Use one sanitized authorized run per lane with explicit title;
   match exactly one upstream model request to that run (proxy shape-only evidence for `opencode-go`, appropriate
   Google evidence for Gemini). Account for title, summary and compaction independently of terminal success.
   Logical-model backend failover on 8788 is allowed under C1 only if it preserves the pinned provider/model/
   variant/prompt; switching logical models and extra upstream model requests do not pass.
3. Exercise a real generation-safe sweep, including active and unprompted orphans, lease takeover, delayed
   acknowledgement and owner recovery. Capture content-free counts/digests only. With bounded harmless canaries
   and detector positives, check the main journal, reviewer journal/log and main parent/history/actual Magic
   Context store. The production log level stays non-debug; raw prompts, answers, tool/error bodies and secrets
   never go to logs. An unverified provenance, enumeration, confinement, diagnostics or ingestion check blocks
   activation. V2 2.4.x remains unverified; no automatic pin advancement.

If dirty or attestation fails: stop dispatch, report the code, inspect private readiness/lease/marker and
service health, and never re-prompt an old slot. Owner stops the old reviewer if required, restores approved
inputs using the install journal, starts a verified new generation, and proves targeted sweep before reopening
dispatch. Preserve DBs, auth and historical memory; if rollback restores an unsafe local transport, leave
Q178 refusing/disabled, not locally operational. Installation, commit of S17 sources and service restarts
remain owner actions under the r4 gates.

## Delivery plan — feature-branch chain

S3 is forecast at **~620 authored changed lines** including tests and docs; use a draft/no-merge feature
tracker against sandbox `master` rather than ship the wrapper and client independently to `master`.

```text
master ← draft Q178 integration tracker (no activation)
           └─ S3a client/attestation (~310) ← S3b owned dispatch/grants (~310) ← S4 closure/runbook (~360)
```

S3a targets the tracker with S1/S2 prerequisites integrated; S3b targets S3a; S4 targets S3b. Each child
diffs only its immediate parent and marks its own position in the chain. S2w is a separately reviewed workflow
dependency. Verify S3a with fake HTTP/attestation fixtures and no dispatch; S3b with dispatch, launcher parity
and ordinary/V1 controls, with no live activation; S4 with closure/reload/regression and the owner runbook.
Recount additions plus deletions (exclude generated projections) before each PR, keep tests/docs with behavior,
and if a cohesive slice remains over 400 after one slicing pass, request an explicit `size:exception` rather
than remove proof. No whole-branch native candidate. The tracker stays no-merge until integrated review and
owner gates pass; this spec authorizes no PR creation, commit, install, restart or operational probe.
