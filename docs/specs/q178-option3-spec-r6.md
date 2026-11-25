# Q178 option 3 r6 — isolated reviewer relay and failure closure

2026-11-25 · D1 implementation specification · **HIGH risk** (credential and isolation boundary, S17).
Only the dedicated authenticated OpenCode V2 reviewer server may run reviewer inference. Main owns the one-shot
relay and returns only the result admitted by gentle-ai. No local reviewer, direct-model substitute, downgrade
or fallback lane.

**Order:** S1 → S2 + S2w → **S2a attestation** → S3a → S3b → S4 → owner acceptance.
S2/S2w can be prepared separately; do not enable dispatch until the integrated chain passes owner acceptance.

## Revision authority

This revises [r5](q178-option3-spec-r5.md) per the [Opus acceptance check](q178-option3-spec-r5-opus-check.md).
Retain [r4](q178-option3-spec-r4.md)'s C1–C5, S1, base S2/S2w, S17 ownership, owner checks and rollback except
where specified here. The [S0b/S0c results](q178-s0b-results.md) are evidence on V2 2.3.2, not proof of the
integrated or confined installation.

| Evidence | Consequence |
|---|---|
| B0a–c: plugin/agent APIs omit loaded plugins and configured reviewers; some built-ins allow all. | Pin actual discovery; neutralize built-ins. Neither API attests policy or membership. |
| B1, C-a–e: create accepts a wrong model; context exposes the effective model and nested variant. Omitted create model can leave stored `model: null`. Plugin can load its own config file; agent/config APIs cannot supply it. | Enforce the actual binding at context, with an independent config file load. Stored model is an additional check for the explicit relay create only. |
| C-f: plugin SDK can create/prompt sessions and call text/experimental generation; also exposes worktree, VCS, storage and websearch. | Agent/tool denials do not constrain plugin SDK calls. Exact plugin allowlist and import closure are load-bearing. |
| B2/B6: explicit title; one routed request observed; wait 204; newest-first cursor pages. | Wait is a hint, not success. Require complete persisted readback and prove one request per lane on the installed pin. |
| B3/B4/B5: list contains metadata; idle active map can be empty; vetoed tool can coexist with success; 16 MiB prompt reached hook intact. | Enumerate ownership exhaustively. Reject every tool part. Use a client cap without claiming a server maximum. |

## S2 and S2w — in-flight acceptance deltas only

- **S1: unchanged.** Preserve the gentle-ai 5 wire contract and V1 controls.
- **S2:** arm only under the expected canonical reviewer roots/location, with pinned non-debug logging.
  On every context event, require the event agent to match the persisted session agent and one of the six
  reviewers. Compare the event's effective `model.providerID`, `model.id` and `model.variant` with the
  binding independently loaded from the reviewer's own `$XDG_CONFIG_HOME/opencode/opencode.json` under
  the validated reviewer root; no main config, caller metadata, `ctx.config` or `ctx.agent` as policy.
  Normalize a genuinely missing variant to **ABSENT**, a distinct internal tag, not a wildcard or model
  variant string (including `default`); reject null, empty or wrong-type variants. Require persisted exact
  metadata keys/types (S3), fixed canonical location and null parent. Refuse built-ins, unknown identities,
  unobservable required fields or any mismatch before inference. S0c proves this path on the pin; do not
  fall back to stored model for hook authority. Keep the frozen system literal, prompt binding and blanket
  tool veto. Hook tests cover configured, absent and mismatched effective variants with a positive control.
- **S2w:** retain the six canonical reviewer definitions. Disable or explicitly deny all seven built-ins
  on the pin (`build`, `general`, `explore`, `plan`, `compaction`, `title`, `summary`); hidden is not disabled.
  No effective inherited allow/ask. A runtime-required built-in cannot be invoked as a reviewer, run tools
  or cause auxiliary inference. Unknown or unneutralized built-ins block activation. Replace r4's
  `/api/plugin` and `/api/agent` acceptance checks with installed discovery and actual consumer evidence.
- **Do not pull S2a into S2/S2w.** S2 retains its in-flight credential wiring until S2a replaces it. The
  main-reader deny follow-up below blocks S3b, not base S2/S2w completion.

### S2w follow-up — installed-inventory regression test, before S3b grants

Use `scripts/derive-v2-config.py` and `tests/test_derive_v2_config.py`; extend canonical denies only where
necessary. Derive the test's file-capable set from a complete tool inventory produced by the pinned
**installed** main V2 consumer, including built-ins, plugins and wrapper aliases, not from projection deny
keys or a handwritten list of supposedly installed tools. Save the sanitized pin-tagged inventory as an
offline fixture; owner acceptance compares it with a fresh installed enumeration, also on pin/inventory
changes. Classify every entry by capability; fail on any unknown tool or unresolved alias.

For each file-capable entry, test effective global and per-agent policy (including inherited rules and
wrapper targets) for the reviewer root, seed, readiness directory/record and credential source. Include
staging and the manifest anchor. Require effective read and write denies, including through indirect file
access or external-directory grants; withhold tools that cannot enforce them. Include `read`, `grep`,
`glob`, `list`, AFT, AST grep, CodeGraph and `external_directory` where installed. RED controls catch a
removed deny, overriding agent allow, missed alias and unknown tool; ordinary allowed project reads still
work. The credential source remains outside all main nono grants regardless of tool policy. Owner proves
actual confinement; projection tests do not.

## S2a — measured launch, generation credential and readiness

**Surfaces (sandbox, S17; owner commits):** `scripts/install-user-files-v2`, `scripts/rollback-v2`,
`scripts/start-secure-opencode-v2-reviewer`, `scripts/secure-launcher-v2-reviewer.conf`,
`nono/profile/opencode-v2-reviewer-secure.json`, `opencode/plugins-v2/reviewer-server-isolation.ts` and its narrow
policy library, `broker/tests/v2-launch.test.ts` and `broker/tests/v2-reviewer-server.test.ts`. Add a small private launch helper only if necessary and one shared
synthetic credential fixture, `broker/tests/fixtures/q178-reviewer-basic-v1.json` (S17). Reuse the S2 installer
journal. S2a owns production and test fixtures for the readiness schema; S3a consumes them. No main grants or
dispatch in S2a.

### Manifest and observed launch inputs

After S2w produces the reviewed projection, the installer pins identical approved manifest bytes among
reviewer launch inputs and in the trusted main install surface outside reviewer-writable storage. Manifest
v1 binds canonical roots/location, V2 version and binary SHA-256, config SHA-256, exact plugin discovery
files and per-file SHA-256 (including narrow transitive imports), launch/discovery policy and nono profile
hashes, six agent/provider/model/variant bindings and prompt digests, and the denied/disabled built-ins.
In manifest/record policy only, encode genuine absent variant as JSON `null`. `manifestSha256` is lowercase
hex SHA-256 of the exact installed manifest bytes, without self-digest, reserialization or secrets.

Measure the actual resolved inputs before `serve`; reject extra discovery sources, inputs that do not
match, unsafe owners/modes, symlinks and root overlap. Inputs and resolution paths must stay non-writable
by the confined processes for the generation; stop before replacing measured inputs. The reviewer allowlist
is only the isolation plugin entry and its pinned dependency closure: C-f means an extra plugin could spawn
sessions or model calls despite agent/tool denial. No main/project plugins. Main compares the trusted
anchor with the measured identity for each invocation, without reads of reviewer config/plugins/data/state/cache.
This is local attestation under the r4 trusted-owner/launcher/plugin model, not proof against a compromised
owner, runtime binary or trusted plugin.

### Password derivation v1 (byte exact)

Repurpose `<root>/secrets/server-password` as the owner-provisioned seed, never the wire password. Use 32
CSPRNG bytes as the private regular file's exact contents. No trimming, text decoding or second stored
password. Generate a fresh 16-byte CSPRNG start ID per launch; encode as exactly 32 lowercase ASCII hex
characters. Both sides validate that encoding and the 64-character lowercase ASCII hex manifest digest.

```text
message = ASCII("q178-reviewer-basic/v1") || 0x00 || ASCII(startID) || 0x00 || ASCII(manifestSha256)
password = lowercase_hex(HMAC-SHA-256(key = raw seed bytes, message))
```

No final delimiter, newline, padding or prefix. The password is 64 ASCII characters. Use HTTP Basic with
standard base64 of ASCII `opencode:<password>`, only to the fixed reviewer origin.

One shared synthetic fixture must be asserted by the launcher test and S3a's
`broker/tests/v2-reviewer-server-client.test.ts`. Only the fixture representation of the seed is hex-decoded:

```text
seed (hex):     000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f
startID:        00112233445566778899aabbccddeeff
manifestSha256: 808182838485868788898a8b8c8d8e8f909192939495969798999a9b9c9d9e9f
password:       704a17edb44470102d409547b27aa597da2b771ac82aed896e9081d74f4dcb69
```

Neither seed nor derived password may appear on any helper's argv or environment, in shell trace/logs,
temporary files or installer journals. A confined final bootstrap (for example isolated Python) may read the
seed from a private FD, derive in memory, close the FD and directly exec the reviewer server with
`OPENCODE_SERVER_PASSWORD` only in **that server's** constructed environment. No key-bearing OpenSSL
arguments, secret-bearing environment wrappers or unconfined fallback. Main derives in process; neither
value reaches gentle-ai. Rotate with reviewer stopped, provision a new seed file and start a fresh reviewer
generation. Seed replacement requires a **main restart** to bind the new inode under the exact-file grant.

### Readiness lifecycle

1. **Provision before either service starts.** The installer creates dedicated `<root>/readiness/` (the
   sole allowed entry is `ready.json`) and private sibling `<root>/readiness-staging/` on the same filesystem.
   Validate ownership and modes. Under exclusive reviewer-service ownership unlink the old record before
   binding; refuse if it cannot be cleared. S3b gives main a **read-only directory grant** to `readiness/`,
   not an exact-file record grant, a grant on the staging directory, or a grant on the parent root. Never
   replace the granted directory inode. Main may start with the directory empty.
2. **Publish at plugin init after validation.** In the expected roots, the isolation plugin checks the
   launcher measurement and validates its loaded policy against the manifest. Write a private regular
   record in staging and publish by atomic rename to `readiness/ready.json`; failed init leaves no valid
   record. Closed v1 schema (64 KiB cap): `schemaVersion: 1`, `startID`, `manifestSha256`, measured
   `opencodeVersion`, `configSha256`, `plugins` (exact relative paths to SHA-256), `agents` (exact IDs to
   providerID/id/variant/promptSha256) and `deniedBuiltins` (exact ID set). Match the manifest encodings;
   reject malformed or extra/duplicate fields and unsafe types/paths. This means **the isolation plugin
   loaded under expected roots and its policy validated against the manifest**. It cannot attest hook
   registration or invocation. Owner proves both hooks fire with positive controls on each pinned version;
   S3 still requires persisted readback.
3. **Authenticate the generation (S3a).** Read the fixed record, validate it against the approved anchor,
   derive that generation's credential and require authenticated `/api/info` at `127.0.0.1:4198` to return
   the pinned version. Bind start ID and credential to the invocation and all requests including cleanup.
   Check unchanged readiness before prompt, after readback and before COMPLETE. Refuse missing, malformed,
   stale or mismatched evidence. The new listener must reject a dead generation's credential. Never refresh
   mid-invocation, use timestamp/static password substitutes or rely on agent/plugin API attestation.

**S2a RED / proof:** test mismatched manifest/measurement, extra discovery, unsafe paths/modes, bad seed
or input encoding, shared vector, stale slot clear, failed-init no publication and atomic exact-schema
publication. Assert zero spawn or no valid readiness as appropriate. S3b adds launch parity tests. Owner
proves a confined main already running can read a record **replaced after main started**, including first
publication into a previously empty directory, cannot read staging or write readiness, and rejects old
generation credentials. Prove seed and reviewer-environment isolation with detector positives. Failure
leaves dispatch closed.

## S3 — main wrapper and bounded fetch client

**S3a surfaces (sandbox, S17):** new `opencode/plugins-v2/lib/reviewer-server-client.ts` and
`broker/tests/v2-reviewer-server-client.test.ts`. Own the attestation reader/validator against S2a's schema
and shared KDF vector, the HTTP contract and fixture tests. No production dispatch or runtime grants in this PR.

**S3b surfaces (sandbox, S17):** `opencode/plugins-v2/reviewer-relay-transport.ts`,
`opencode/plugins-v2/lib/relay-v2.ts`, `scripts/secure-launcher-v2.conf`,
`nono/profile/opencode-v2-secure.json`, `broker/tests/v2-reviewer-relay.test.ts`,
`broker/tests/v2-launch.test.ts`; `opencode/plugins/lib/reviewer-relay-core.ts` only for minimal owned-invocation
plumbing, with `broker/tests/reviewer-relay-transport.test.ts` pinning unchanged V1 semantics. Changes to the
client/test from S3a are in scope only for their integration seam. Reuse `v2-adapter.ts` permission mapping.
Pin the client and its imports in the existing main install inventory as needed; main `V2_PLUGIN_FILES` must
never contain the isolation entry or its policy library. Keep broker dependencies and operations unchanged.
Pin port 4198, the exact seed read and the dedicated read-only readiness directory grant in launch parity
tests; assert no grant to staging, credential source or the rest of the reviewer tree. Require the S2w
installed-inventory deny follow-up before adding main grants. Until S4's ownership gate exists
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
   terminal readback. This verifies the explicit relay create only; S2 enforces the effective context
   model independently. A lost/ambiguous create acknowledgement is an orphan condition, not a retry signal.
5. `POST /api/session/:id/prompt {text}` exactly once (200 means queued). The hook verifies one user message,
   one text part, exact SHA-256 and identity at the context event, replacing the system entries with
   `TRANSPORT_ISOLATION_SYSTEM`.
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

**RED / proof:** poison fixtures for wrong/stale launch identity, extra module, invalid or replaced readiness, wrong password,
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

- Establish one exclusive main relay owner per reviewer storage/service. Hold an OS-backed `flock`
  lease on a fixed pre-provisioned private file for the main process lifetime. Never replace or
  unlink the leased inode, pass its descriptor to children, infer ownership from a PID or use a TTL steal.
  Keep one bounded sweep promise before new inference and after reload. Serialize sweep with admission
  and reservation, not across inference. Keep live reservations through reload until drained or fenced.
  Unknown exclusivity is `cleanup_blocked`.
- Write a private durable dirty fence **before** sending create or prompt, covering pending operations through
  clean retirement. Refuse if it cannot be recorded. The fence identifies only start/ownership generation,
  invocation and operation state (and the bound session ID when known), not prompt or result bytes. Keep the
  lease and fence in fixed owner-installed private relay state outside agent access and Magic Context discovery;
  active entries are not orphans while their exact live reservations can account for them. Dirty state survives
  crash/reload. A missing POST acknowledgement cannot be cleared just because a list is empty:
  the old request might still allocate or wake a session. For ambiguous create or prompt acknowledgements,
  recovery requires owner-confirmed termination of that reviewer generation, an attested new generation
  on the same store and a full sweep. Handler evidence or an empty list in the old generation cannot clear
  that fence. Keep normal dispatch blocked until it clears.
- Enumerate **all** `/api/session` pages on the attested listener and fixed reviewer location, with a bounded
  verified cursor/schema contract. S0b proves metadata presence, not full session-list traversal semantics.
  `/api/session/active` is supplementary; its idle `{}` proves neither pagination nor quiescence. Correlate
  exact metadata, location, parent, configured reviewer identity and owner-generation records; re-read the
  candidate by ID before any mutation. Skip every still-live reservation. Do not mutate a session that fails
  proof of ownership; unexplained reviewer activity, incomplete enumeration or a generation that could still
  be live blocks new dispatch. No global delete, age-based ownership inference or deletion of unrelated history.
- On abort, expiry, disposal, provider exit, server loss or invalid readback, latch outcome, abort reads, stop
  the provider process and pipes, and clear timers. Settlement and generation guards ignore late callbacks;
  keep the durable fence, not a separate recovery tombstone. Cleanup uses a separate short timeout
  (5 seconds total per invocation; startup sweep gets at most 30 seconds total).
  For a positively owned possibly running session, call `POST /api/session/:id/interrupt?resume=false` once;
  confirm stopped through the pinned status/readback contract before DELETE. For a positively owned completed
  session, DELETE directly. Confirm absence by authenticated readback on the same bound generation. Never treat
  an interrupt acknowledgement, socket close, timeout or unauthenticated/mismatched 404 as proof. An unreadable
  or reappearing session keeps the fence; no blind retry of mutations. A later owner recovery is a new gated
  sweep, not a retry of the slot. With the pinned no-Magic-Context reviewer store an orphan retains private
  reviewer data and incurs storage/possible compute cost, not main-history or memory ingestion. Even
  confirmed local termination does not prove upstream compute stopped.

**RED / proof:** concurrent same-agent calls vs fifth reservation; duplicate completion and late callbacks;
parent abort/deletion, deadline, provider crash and reload; lost create/prompt acknowledgements including a
delayed create after an empty list; cursor failure; same-generation live vs positively stale; second owner;
failed interrupt, still-active despite acknowledgement, definite deletion vs ambiguous 404, and owner
restart plus full sweep with a dirty fence. Pin one settlement, zero fallback, zero second prompt/COMPLETE,
no foreign mutation and no raw leaks. Require positive controls for actual inference, leak detection,
effective tool invocation and orphan
visibility; a vacuous all-zero probe is not proof.

### Runbook and activation gates

Run r4's focused RED/GREEN and full broker/derivation suites in isolated test roots, including launcher parity
and the S3/S4 named tests. They do not replace installed proof. Preserve the r4 owner acceptance gates, in
particular real confined plugin load and effective permissions, systemd credentials, unchanged `review-*` and
ordinary Tasks, actual gentle-ai 5 admission, and the main Magic Context DB zero-ingestion proof with working
positive controls. Add these owner checks before enabling any production slot:

1. Prove approved hashes, exact discovery/imports, correct readiness/auth and generation rollover. Refuse
   a valid credential with missing/mismatched readiness or a same-version wrong listener. Start main under
   confinement with the installer-created readiness directory; show it reads a record replaced after it
   started, without a restart, while staging is unreadable and readiness unwritable. Prove seed exact-file
   read-only access, and fresh-generation auth after rotation **with main restarted**. Recheck the actual
   installed tool inventory and per-tool/per-agent denies with positive controls. Prove main cannot read
   the private credential source or reviewer environment and never loads the isolation plugin/library.
2. For each pinned runtime version, prove that both context and before-tool hooks actually fire in the
   confined reviewer with positive controls; readiness does not assert that. Prove empty effective tools,
   built-in policy, exact effective model/variant (including ABSENT) and prompt/system fidelity for all six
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
service health, and never re-prompt an old slot. For an ambiguous create/prompt acknowledgement the owner
must stop the old generation and prove it is gone before recovery. The owner restores approved inputs if
needed using the install journal, starts a verified new reviewer generation, and proves the full
ownership-targeted sweep before reopening dispatch. Preserve DBs, auth and historical memory; if rollback
restores an unsafe local transport, leave
Q178 refusing/disabled, not locally operational. Installation, commit of S17 sources and service restarts
remain owner actions under the r4 gates.

## Delivery plan — feature-branch chain

Use a draft/no-merge integration tracker against sandbox `master`, with S1/S2 as prerequisites and S2w as a
separately reviewed workflow dependency. Each sandbox child targets only its immediate predecessor:

```text
master ← draft Q178 tracker ← S2a attestation ← S3a client ← S3b dispatch/grants ← S4 closure/runbook
```

| Slice | Recount forecast (authored additions + deletions) | Delivery proof |
|---|---:|---|
| S2a | **~245**: 70 manifest/install, 80 launch/KDF/publication, 95 tests/fixture | Launch/plugin tests and producer schema; no main grants. |
| S3a | **~280**: 155 HTTP/readback, 45 readiness reader/KDF, 80 tests | S2a schema/vector and fake HTTP fixtures; no production dispatch. |
| S3b | **~305**: 150 dispatch/core seam, 35 grants/install parity, 120 tests | Dispatch, grant parity and ordinary/V1 controls; no live activation. |
| S4 | **~320**: 145 lease/fence/sweep/settlement, 115 tests, 60 runbook | Restart-only ambiguous POST recovery, closure/reload/refusal and owner proof. |

S3 totals **~585** across two slices; S2a and S4 are separate. These are estimates, not measured diffs.
Recount each PR excluding generated projections; keep tests/docs with behavior. If a cohesive slice remains
over 400 after one slicing pass, request an explicit `size:exception`, not less proof. No whole-branch native
candidate. S17 owner commits and installs the protected implementation slices. The tracker stays no-merge until
integrated review and owner acceptance pass. This spec authorizes no staging, commit, PR creation, install,
restart or operational probe.
