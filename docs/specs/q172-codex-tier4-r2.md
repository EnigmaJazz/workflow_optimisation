# Q172 Codex Tier 4 — round 2 (CHANGES) and Tier 2 ruling

Dispatch `ctx_55bb0d22cc5a`, worker_done msg 747 (`msg_1fc22d6b4076`), run `run_4a65894b5aa7`.
Reviewed the full 13-file uncommitted diff on 607f736c (working bytes == result `78ebe38d`).

## Findings

- **MEDIUM (open)** `broker/tests/q170-review-start-target-evidence.test.ts:294-331` still injects `SCHEMA_DOUBLE_SOURCE` and mocks zod, so V1 `z.object` and V2 `toInputSchema` both return `ObjectSchemaDouble` (`:167-213`), not the real parsers. Asked: real Zod-backed adapter schemas, keeping the real broker client, isolated children, no-ask/no-wire and valid-token wire assertions.
- **LOW (closed)** `opencode/plugins/lib/tool-specs-review-capture.ts:55-57` and fixture `:484`.

## SECURITY

No new consent bypass or candidate-caused HIGH finding. Service `:739-746` authorizes before the base guard and guards before both reservations, git, runtime and lineage; runtime `:1113` and builder `:1561` guard before spawn; Q168 and read-only/bound paths unchanged; child-only mocks follow the repository isolation pattern and never mock broker-client.

## Tier 2 ruling (2026-11-21): MEDIUM accepted as a documented residual

The real parsers are not available to the repository's test root:

- `broker/package.json` has no dependencies; AGENTS.md requires the broker suite to be dependency-free and offline.
- There is no `node_modules` in the repository. `zod` resolves only from the host's global Bun auto-install cache (`~/.bun/install/cache/zod@4.6.7`), which neither the sandbox nor a clean checkout can rely on. `@opencode-ai/plugin` does not resolve at all, so the V1 `tool()` wrapper cannot be real in any test.
- Every plugin-facing test in `broker/tests` mocks `zod` (8 files, including `legacy-sdd-tools.test.ts`, the pattern CLAUDE.md names).

A real-parser test would make the suite depend on a host cache, breaking the offline rule. The broker-side guard (spec Rule 1-2) is the authority and is proven without doubles; the plugin schema is a usability layer. Residual: plugin `baseRef` requiredness is proven against the schema double, not the installed Zod/OpenCode runtime. The owner can confirm it live after install: a `host_review_start` without `baseRef` must be refused before any approval prompt.
