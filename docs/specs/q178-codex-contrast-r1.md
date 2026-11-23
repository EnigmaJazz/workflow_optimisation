# Q178 contrasting view r1 — isolate execution, not just delivery

Date: 2026-11-23. Tier 4 Codex advisory analysis; NOT native review, approval, implementation authorization, or live certification.

## Recommendation

Rank for a solution on the installed host: **3 > 2 > 1**. Prefer an owner-installed, genuinely separate reviewer server if the owner accepts the operational cost; otherwise hold capture fail-closed until Magic Context supplies a complete exclusion boundary. Do not ship parentless r3 plus `skip_signatures`, a last-hook scrubber, or forged automation IDs as isolation.

The decisive issue is not only the synthetic report. **Magic Context's reduced mode is not an indexing opt-out.** Fixing parent delivery without fixing memory ingestion leaves a second possible route back to the orchestrator. The earlier red-team conclusion that r3 satisfies all constraints is superseded by the recorded live probe, not by a disagreement over the original binary gate.

## Evidence and limits

Constraints below use the brief's numbering: C1 six real agents/configuration; C2 existing frozen-candidate/isolation pipeline; C3 parent never receives raw reviewer output; C4 no downgrade; C5 gentle-ai 5.0.0.

Read the three requested design documents and probe runbook/source, current relay adapter, installer manifest, and cached Magic Context 0.49.70 V2 implementation. No tests, builds, new model requests, servers, installations, database queries, or review lifecycle commands ran. Existing probe results are owner-recorded evidence, not this worker's execution.

Evidence aliases:
- **RT**: `docs/specs/q178-antigravity-redteam-r1.md`; **A2**: `docs/specs/q178-relay-route-a-r2.md`; **ARB**: `docs/specs/q178-arbitration-r1.md`.
- **STATE**: `~/orca/STATE-sandbox.md:229-230`: parentless plumbing and P2 pass, Magic Context injection/indexing failure; 2.4.1 has unchanged report behavior.
- **R**: `~/ai-workspace/worktrees/agent-sandbox-integration/sandboxctl-exit`.
- **M**: `~/.local/share/opencode-v2/cache/opencode/npm/@cortexkit/opencode-magic-context@~0.49.34/1795322955147/node_modules/@cortexkit/opencode-magic-context`; `M/package.json:3` identifies 0.49.70.
- **MC**: `M/dist/v2/context-wv122q62.js`.
- Binary strings/offsets below are the inspected findings retained in RT, not a fresh extraction or a promise that offsets survive upgrade. CodeGraph was used before source exploration; unsupported CLI flags were discarded, then plain `codegraph explore` succeeded.

A newer cached package is 0.49.74, but cache presence is NOT proof of the running version. This report deliberately uses the brief's 0.49.70; resolve the actual running package before acceptance.

## Cross-cutting finding: parented sessions are also indexing-eligible

**Yes at the implementation-policy level; actual persisted final-output rows for today's specific reviewer sessions still need a bounded owner probe.** MC:20920-20922 schedules raw-history reconciliation before reading session metadata and before `const reducedMode = sessionMeta.isSubagent` at MC:21014. MC:56732-56735 supplies the V2 raw-message/reconciliation seams. `M/dist/v2/server-fczyr89c.js:207-234` reads pages and calls `indexMessagesAfterOrdinal` without a parent/reviewer-agent exclusion in that loop.

Thus `parentID` selecting reduced mode does not establish that reviewer inputs or outputs cannot enter the searchable history corpus. A first-pass index may initially contain only the prompt; assistant coverage depends on reconciliation timing and subsequent activity. It would be an overclaim to infer that every final reviewer response has already been indexed merely from these call sites.

This is distinct from launching a historian model: reduced mode can suppress historian operations yet still populate a history index. Likewise, a `session_meta` row alone is not proof of raw-output exposure.

**Implication:** C3 is already at risk on parented routes, including an upstream report-suppression fix and `ses_aut_`. Indexing is not proof that the parent has read the output, but it invalidates a guarantee of non-delivery unless retrieval excludes it. Check final-output ingestion, cross-session search/expand, background embeddings and later rebuilds. Preserve evidence; do not silently delete old rows or assume preventing new ingestion cleans old state.

## Option 1 — retain parentID and suppress reports

### Case against

The ordinary parented route demonstrably violates C3. RT:29-65 retains the binary gate `(!b?.parentID || zCe(s)) && G.mode === "none"`, the `zCe = e => e.startsWith("ses_aut_")` exception, raw `lastAssistantAfter` extraction, `recordSubagentReport`, and synthetic steer delivery. **No Job is not no report:** a normal parented session synthesizes report recovery even with `G.mode === "none"`.

- Rewriting the tool result or filtering parent model context is too late: an independent raw report is already persisted/enqueued. It also misses later settlements and error/cancel bodies.
- `experimental.job.cancel` is not a confidentiality primitive. A direct no-Job child can still take the fallback reporting branch; cancelling a built-in job is not evidence that no report was generated before cancellation or on interruption. No demonstrated supported API atomically disables every report before it exists.
- **Automation IDs are a genuine implementation exception, not an imaginary alternative.** A plugin-owned parented session preallocated with `ses_aut_`, with no background Job, appears capable of satisfying this particular early-return gate. But the exception requires `G.mode === "none"`: merely giving the built-in background subagent such an ID is insufficient. It impersonates an internal namespace rather than a documented no-report contract, risks other automation handling, and does nothing about reduced-mode indexing. Do not adopt it as the production security boundary.
- A supported upstream `report:false`-style primitive would preserve nesting and parent lifecycle semantics, but is not present in the supplied 2.3.2/2.4.1 evidence. Its semantics must cover success, failure, interruption and later rounds, not just the first successful run.

### Effort, S17 and residual risk

**Local hacks:** deceptively small diff, high assurance/upgrade burden. **Supported upstream primitive:** small eventual relay adaptation, unknown external schedule, plus separate memory exclusion work. S17 still covers adapter/core/guard changes and any owner-installed OpenCode upgrade; no binary patch or dependency replacement is authorized here.

C1/C2/C4/C5 need not be broken by a proper primitive, but C3 remains blocked by both reporting today and memory eligibility. Preferred long-term host API, **not a sufficient standalone fix**.

## Option 2 — parentless child plus complete Magic Context exclusion

### Case against

The parentless execution path has useful live evidence: fixed title, preallocated identity, wrapper permission assertion, content-only return and 60-KB output survived the recorded probe. But the same probe positively demonstrated unwanted `<project-memory>` injection and index state (STATE:229), breaking C2 and creating C3 risk.

`M/dist/features/magic-context/resolve-subagent-fallback.d.ts:25-37` explicitly classifies null/empty `parent_id` as PRIMARY. Merely labelling the real reviewer agent a subagent does not change that database classification.

**No complete agent-scoped config exclusion was established.** `skip_signatures` is real but insufficient: MC:13229-13238 exits the system-injection handler only. It does not gate MC:20921's history scheduling or the outer V2 context handler at MC:58434 onward. Global injection disablement has the same scope limitation.

A relay-side pre-hook cannot prevent a later npm plugin from seeing messages; local plugins load first (RT:129-132). A post-hook can restore request bytes only if a supported final ordering point exists, and still cannot undo earlier indexing or side effects. `model.request` is not a demonstrated final-prompt inspection point: the recorded probe found no prompt there. Spoofing Magic Context internal-child titles or editing its SQLite flags is not a supported exclusion contract, and reduced mode is insufficient anyway.

### Effort, S17 and residual risk

**Medium implementation, high integration assurance** if upstream supplies an explicit exclusion by trusted session identity/agent before any observation, transform, indexing, search, embedding or historian scheduling. That exclusion must work before `session.created` callbacks, after restart, and during rebuild/import. It must cover all six exact agents and reject unbound reviewer inference. An installed-version pin and observable capability check are required; unknown capability must refuse capture.

S17 includes existing r3 adapter/core/guard files, any new library entries in `R/scripts/secure-launcher-v2.conf:42-66`, and owner-installed Magic Context/config changes. Do not edit cached npm files as the durable solution. Residual risks: upstream availability, plugin-order drift, stale historical rows, primary-session side effects, and r3's cancellation/model/provenance requirements. With a complete supported exclusion this could become the smallest operational route, but it is **not available on the evidence currently established**.

## Option 3 — dedicated minimal reviewer server

### Case against

A second process alone does NOT isolate anything. A reviewer server with only a different port or config directory can still share the main host's database, project-local plugins, memory storage, environment or discovery paths. The main Magic Context instance may still read its messages if both use one host database. Any of these defeats C2/C3 despite an empty-looking global plugin list.

This also introduces an authenticated control plane, service lifecycle and orphan cleanup. A copied or drifted agent configuration can violate C1; missing isolation hooks violate C2. The main plugin must not expose remote response/error bodies, IDs usable for unrestricted parent retrieval, or credentials in tool results/logs. Service unavailability must refuse, never fall back to the main built-in subagent or a generic model call.

### Effort, S17 and residual risk

**Highest initial host/operational effort, clearest presently controllable isolation boundary.** Use disjoint config, data, state and cache roots and a reviewed effective plugin allowlist, including project/location discovery. Keep the exact six real agent definitions, models, variants, permissions and tools; compare effective resolved configurations, not copied JSON fragments alone.

Keep the existing one-shot Go transport on the main trusted relay path. Its provider-materialized frozen prompt goes to one prebound reviewer session on the minimal server; only its exact terminal text returns privately to the relay's existing nonce-complete frame. Only Go's admitted provider result reaches the parent. No Go protocol redesign or direct-model emulation is justified by this option.

S17 is broader: a new owner-installed service/launcher/profile, explicit local endpoint authentication and credential provisioning, disjoint storage roots, consumer/config derivation, allowlisted plugins, relay client and lifecycle changes, tests and rollback/runbook. Existing stack already fixes its root/port/profile in `R/scripts/secure-launcher-v2.conf:14-37`; do not mutate that shared root into a reviewer profile or reuse its credential automatically.

Residual risks: a privileged main process may still access the second database unless permission/tool boundaries prevent it; implicit project-config loading; definition/model drift; transport cancellation, retries, limits and leaks through diagnostics. This is a reduction of ambient plugin exposure, not a claim of OS-level isolation by port number. It preserves C4, and C5 remains a live acceptance requirement; A2:149-173/RT section 8 provide static wire-compatibility evidence only.

## Ranked decision and probes before r4

1. **Option 3 for a solution not dependent on new upstream features**, conditional on owner acceptance of the added S17 service surface and proof of storage/discovery isolation.
2. **Option 2 if a complete supported exclusion exists or is delivered.** Prefer it over a second service once its whole lifecycle is proven; reject signature-only or reduced-mode mitigation.
3. **Option 1 as an upstream direction**, coupled with memory exclusion. Do not use cancellation races or internal automation identity as the shipped boundary.

Before writing an implementation-ready r4, obtain these owner-run proofs (no probes executed here):

- **Current-path audit first:** harmless unique input AND final-output canaries in a parented reviewer fixture; wait for asynchronous indexing and exercise later reconciliation/restart. Inspect row presence and an authorized cross-session retrieval attempt without printing raw content. Include a normal-session positive control proving the search/index probe can detect a canary. Report prompt indexing and assistant indexing separately.
- **Chosen boundary:** option 2 must demonstrate zero transforms/ingestion/retrieval for excluded sessions at create-before-event, completion, reload, restart and rebuild; normal sessions must still work. Option 3 must demonstrate distinct authoritative databases/roots and zero Magic Context/non-allowlisted hooks, including project-local discovery, and no main-instance retrieval of sidecar canaries.
- **Real-agent fidelity and C5:** exercise all six identities, including refuter and validator, on authorized harmless frozen slots through the exact gentle-ai 5.0.0 relay. Compare effective model/variant/permissions/tools/location and final system/user bytes at a real pre-provider boundary. The existing plumbing probe is not proof for all six agents.
- **Delivery and provenance:** zero raw parent inbox/job/report content before, during, after and on later work; exact one-child/one-input/one-terminal-response binding; provider-only parent result after EOF; 60-KB/non-truncation regression and ordinary non-review subagents unchanged.
- **Failure closure:** overlapping same-agent calls, wrapper reload/disablement, parent interruption/deletion, child failure, provider early exit and (option 3) server loss/restart. Require bounded interruption, no orphan inference, no fallback, no duplicate complete, no credential/raw-output leakage.
- **Release gate:** resolve the active package versions, approved S17 surface, owner installation/restart/recovery and historical-memory containment decision. Keep Q176 held; these findings authorize neither old-slot replay nor deployment.

## Key Learnings

1. Magic Context reduced mode does not exclude raw-history indexing before its mode branch.
2. Suppressing a synthetic child report does not close searchable-memory leakage paths.
3. A separate reviewer server needs separate storage and plugin discovery, not merely another port.
