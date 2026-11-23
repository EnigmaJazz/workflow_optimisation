# Q178 option 3: isolated reviewer server — Tier 2 strategic plan (r1)

Owner decision 2026-11-23. Inputs: q178-arbitration-r1.md, q178-codex-contrast-r1.md, q178-probe/, STATE-sandbox.md 2026-11-23.
Risk: HIGH (S17 security surface, new owner-installed service, review authority path). Large.

## Goal
Native review works again on OpenCode V2 2.3.2+ with: (C1) the six real `asi-review-*` agents, same models, variants,
permissions, tools; (C2) the existing isolation pipeline (TRANSPORT_ISOLATION_SYSTEM + provider-materialised frozen
candidate, one-shot gentle-ai relay frame); (C3) no raw reviewer output reaches the orchestrator: no `<subagent>`
report, no magic-context ingestion; (C4) no downgrade; (C5) gentle-ai 5.0.0.

## Shape
1. **Reviewer server (new, owner-installed).** A second OpenCode V2 server process, loopback only, with disjoint
   config, data, state and cache roots (own `opencode.db`), and an explicit plugin allowlist: the reviewer-side relay
   isolation plugin only. No magic-context, systematic, aft, rate-limit fallback, routing guard extras, MCP servers,
   automations, warming, project-local plugin/config discovery. Its config defines exactly the six `asi-review-*`
   agents, derived from the same source as the main config (no hand copies), plus a deny-all default.
2. **Authentication.** A per-install secret the main relay presents; the reviewer server refuses anything else.
   Provisioned by the installer into a user-only file; never logged.
3. **Main-instance relay change.** `reviewer-relay-transport` wraps the built-in `subagent` for the six names only
   (r3 guards: permission.assert, depth, refuse sessionID/model inputs, sync non-caching transform, fail-closed guard).
   It starts the existing gentle-ai one-shot frame, creates ONE prebound session on the reviewer server (pre-allocated
   id), prompts it with the provider-materialised bytes, waits with abort/deadline, reads exactly one terminal
   assistant reply (strict [user, assistant] invariant), completes the frame, and returns only the provider result as
   `content` (`output.status:"running"`, `metadata.truncated:false`, proven by P2). No child session is ever created on
   the main instance, so no report and no main-side magic-context ingestion.
4. **Reviewer-side isolation.** TRANSPORT_ISOLATION_SYSTEM applied on the reviewer server (its own copy of the
   context-hook logic from relay-v2/core), so the frozen candidate reaches the model byte-exact.
5. **Fail closed.** Server down, auth failure, version/capability mismatch, timeout, or any invariant breach ->
   typed refusal. Never fall back to the built-in subagent or the main instance.
6. **Lifecycle.** systemd user unit + launcher + nono profile for the reviewer server; start with the main service;
   orphan interrupt on deadline, parent abort, plugin dispose; retention/cleanup of reviewer sessions on its own DB.
7. **gentle-ai 5.0.0.** S1 compat slice from r3 unchanged (import-path-only change on our side; V2 relay contract
   identical). Owner runs `brew upgrade gentle-ai` at an agreed time; `gentle-ai sync` must not install
   `opencode-review-transport.ts` into V2.

## Slices (indicative)
S1 gentle-ai 5 compat ~200 | S2 reviewer server profile, config derivation, installer/rollback, unit, auth ~350 |
S3 main relay wrapper + remote session client + guards ~400 | S4 reviewer-side isolation + invariants ~200 |
S5 failure paths, tests, real-host runbook, docs ~300. Total ~1,450. All S17: owner reviews and installs.

## Proofs before merge (owner-run, from Codex r1)
Disjoint roots and DB; zero magic-context/non-allowlisted hooks on the reviewer server; main instance cannot retrieve
sidecar canaries; all six agents' effective model/variant/permissions/tools equal the main definitions; byte-exact
frozen prompt at the reviewer's context hook; zero `<subagent>` reports and zero main-side reviewer sessions;
60 KB result; overlapping calls, server loss, abort, reload; native review of Q176 as the first real use.

## Out of scope
Historical magic-context rows (owner: keep, no containment). Upstream report-suppression or magic-context exclusion
requests (may be filed separately). Q179 pinning.

## Questions for the Opus check
Is a second OpenCode server the simplest sufficient boundary, or does the main relay calling the reviewer models in
some other way meet C1-C2? Gaps in auth, discovery, config derivation, fail-closed, cancellation? Slice order?
