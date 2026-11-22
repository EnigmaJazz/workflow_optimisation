# Q178 route A — independent red-team brief (Antigravity)

Purpose: an independent check, from a different model family, of the Q178 route A design before it is locked.
Do NOT write a new plan from scratch. Try to BREAK route A; where it breaks, say what the least-bad fix is.
Read-only: do not edit, install, restart, run reviews, or touch any OpenCode/broker/gentle-ai state.

## Read first (all under ~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/specs/)

1. `q178-relay-route-a-r2.md` — the plan under review (Codex D1 r2).
2. `q178-s0-host-evidence-r1.md` — why the r1 design failed (no hook can veto a child's `<subagent>` report).
3. `q178-relay-background-capture.md` — r1 (superseded design; its relay guarantees still apply).

Code and artefacts (read-only):
- Relay: `~/ai-workspace/worktrees/agent-sandbox-integration/sandboxctl-exit/opencode/plugins/lib/reviewer-relay-core.ts`,
  `.../opencode/plugins-v2/lib/relay-v2.ts`, `.../opencode/plugins-v2/reviewer-relay-transport.ts`
  (branch `fix/q178-relay-background-capture`; same bytes as sandbox `master` `eb3abc0`).
- OpenCode 2.3.2 types: `~/.local/share/opencode-v2/openchamber/node_modules/@opencode/{client,protocol,schema}`;
  binary: `~/.local/share/opencode-v2/prefix/node_modules/@opencode/cli-linux-x64/bin/opencode` (strings only).
- gentle-ai source: `~/ai-workspace/review-src/gentle-ai` (tags `v4.5.0`, `v5.0.0`).

## Context in one paragraph

OpenCode V2 2.3.2 runs every subagent in the background: the Task/subagent tool returns a `running` stub at once
and later posts a `<subagent>` report with the child's raw text to the parent. The native review relay captured
the stub and refused every lens, so all native reviews are down. Route A wraps the built-in `subagent` tool's
`execute` for the six `asi-review-*` names only; the plugin creates the reviewer child itself
(`ctx.session.create` with parentID, agent, pinned model, explicit reviewer permissions), prompts it, reads the
terminal assistant message via `session.context`, and completes the existing one-shot gentle-ai relay frame. No
built-in Job is created, so no `<subagent>` report should exist.

## Owner constraints (binding)

- The review is performed by the real `asi-review-*` subagents: same agent definitions, configured models,
  permissions and tools, through the EXISTING relay isolation pipeline (`TRANSPORT_ISOLATION_SYSTEM` plus the
  provider-materialized frozen-candidate prompt), as on OpenCode 2.2.5. No plugin-side model call, other agent,
  model fallback, or reduced prompt.
- The parent (orchestrator model) must never see raw reviewer output; it gets only gentle-ai's result or a typed refusal.
- No downgrade of OpenCode (gpt-6.2 models need 2.3.2). Must work with gentle-ai 5.0.0 (currently 4.5.0 installed).

## What to attack (answer each; cite file:line or exact binary string)

1. Is any claim in r2 sections 2.1–2.3 wrong for 2.3.2 (create/prompt/context/wait/interrupt facade, Agent.select,
   SessionRunnerModel fallback, "no Job => no report")? Is there another path by which a child's text reaches the parent
   (session.created/linkage events, inbox, compaction, title generation, parent context assembly, UI)?
2. Can a wrapped `subagent` tool be bypassed or double-wrapped (other plugins' transforms, duplicate plugin instances,
   ordering of `tool.transform`), so a reviewer Task reaches the built-in executor anyway?
3. Permission and model fidelity: can the child end up with parent permissions, a different model/variant, extra
   tools, or a rewritten model via `experimental.model.resolve`? Is r2's equality check sufficient?
4. Final-result provenance: can a partial, compacted, retried or later-round message be admitted? Any race between
   prompt return, idle, and `session.context` persistence?
5. Liveness: can awaiting inside the wrapped execute deadlock the parent session or starve the child runner?
6. Anything in gentle-ai 5.0.0 that breaks this (frame contract, `opencode_provider_injected` capability, agent checks).
7. Is there a simpler design that meets ALL owner constraints that r2 missed? Name it with evidence, or say none.

## Output

Write your findings to
`~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/specs/q178-antigravity-redteam-r1.md`:
a verdict line (ROUTE A HOLDS / HOLDS WITH CHANGES / BROKEN), then numbered findings with severity
(blocker / major / minor), evidence, and the fix. Do not commit; the sandbox Tier 2 session records it.
