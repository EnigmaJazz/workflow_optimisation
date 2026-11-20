# Q172 Codex Tier 4 — round 1 (CHANGES)

Dispatch `ctx_46affa02e6ff`, worker_done msg 745 (`msg_2cf10e2175fc`), run `run_4a65894b5aa7`.
Reviewed: 13 uncommitted paths on `fix/q172-review-start-base` vs HEAD `607f736c`. Host evidence: 2506 pass, 0 fail, build green.

## Findings

- **MEDIUM** `broker/tests/q170-review-start-target-evidence.test.ts:409-419` checks requiredness only through SchemaDouble, while `:216-251` replaces V1 tool registration with an identity wrapper and V2 `toInputSchema` with a keys-only stub and calls execute directly. Binding Test 4 (omission rejected through BOTH adapter parsers) remains unproved despite valid-token wire coverage. Fix: add missing/valid input parsing against each adapter-produced schema and assert a missing input never asks or reaches the socket.
- **LOW** `opencode/plugins/lib/tool-specs-review-capture.ts:50-58` (also fixture description `:484`) labels the example committed-range but omits `committedOnly: true` and hardcodes `projection: "staged"` despite instructing verbatim forwarding of the provider projection. Fix: show the committed selector and a provider-returned projection placeholder.

## SECURITY

No candidate-caused HIGH finding or consent-bypass defect. `sdd-service.ts:739-746` authorizes, then validates projectDir shape, then baseRef, before trace and BOTH consent reservations, git candidate work, runtime or lineage writes; no new pre-authorization project-existence probe. Runtime `:1113` and builder `:1561` reject a missing base before spawning. Q168 comparison and assess/status/recover unchanged. Chain/direct tests `:615-645` and `:2048-2077` assert byte-identical consent stores, unchanged events, zero runtime calls and absent lineage ownership. All changed paths allowed. `sdd-runtime.test.ts:1921-1922` keeps the exact argv/no-probe assertion while adding the now-required base flag.
