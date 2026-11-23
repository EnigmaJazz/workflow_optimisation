# Q178 Codex contrasting view (D18 ladder step 2): brief

Role: Tier 4 Codex, READ-ONLY. Do not edit, install, restart, run tests or reviews. Write your answer to
`docs/specs/q178-codex-contrast-r1.md` in this tracker worktree (uncommitted) and report worker_done.

## Problem
Native-review relay (sandbox repo, OpenCode V2 plugin `opencode/plugins-v2/reviewer-relay-transport.ts`,
`lib/relay-v2.ts`, `opencode/plugins/lib/reviewer-relay-core.ts`; worktree
`~/ai-workspace/worktrees/agent-sandbox-integration/sandboxctl-exit`) broke on OpenCode 2.3.2: the built-in `subagent`
tool always backgrounds the child and injects its raw output into the parent as a `<subagent>` report.
Binding owner constraints: (1) the six real `asi-review-*` agents, same models/permissions/tools; (2) the existing
isolation pipeline (TRANSPORT_ISOLATION_SYSTEM + provider-materialised frozen candidate, one-shot gentle-ai relay frame);
(3) the parent orchestrator never sees raw reviewer output; (4) no OpenCode downgrade; (5) works with gentle-ai 5.0.0.

## Evidence so far (read these)
- `docs/specs/q178-relay-route-a-r2.md` (route A), `q178-antigravity-redteam-r1.md`, `q178-arbitration-r1.md` (r3).
- Binary facts (2.3.2 and 2.4.1 identical): report gate `(!b?.parentID||zCe(s))&&G.mode==="none"` -> any child with
  parentID reports raw output to the parent; built-in subagent always creates with parentID.
- Live probe (`docs/specs/q178-probe/`, results in `~/orca/STATE-sandbox.md` 2026-11-23): a parentless child runs,
  keeps title/agent, id pre-allocation kept, permission.assert works in the wrapper; P2 (status "running" output,
  content-only to parent, 60 KB not truncated) PASSED. BLOCKER: magic-context (npm `@cortexkit/opencode-magic-context`
  0.49.70, docs `dist/features/magic-context/resolve-subagent-fallback.d.ts`) treats null parent_id as PRIMARY: it
  injected `<project-memory>` into the child's context and indexed the child's messages (session_meta,
  transform_decisions, message_history_index rows). Its `skip_signatures` covers system-prompt injection only.
- OpenCode 2.4.1 (released 2026-11-23) does not change any of this.

## Options to contrast (make the case AGAINST each, then rank)
1. Keep parentID; suppress or neutralise the `<subagent>` report (needs an OpenCode change/upstream request, or any
   in-host mechanism you can find, e.g. automation `ses_aut_` sessions, job APIs, `experimental.job.cancel`).
2. Parentless child (r3) + exclude `asi-review-*` sessions from magic-context (upstream change, a config path, or a
   relay-side neutralisation; note local plugins load before npm plugins).
3. Run the reviewers on a separate OpenCode V2 server instance without magic-context (or other non-isolating
   plugins) loaded; the relay plugin on the main instance drives it. Host change, owner-installed.
Also: does magic-context ALSO index today's parented reviewer sessions (reduced mode)? If so, constraint 3 is already
at risk on every route; say so and what that implies.

## Output
Per option: what breaks, against which constraint, with file:line or binary-string evidence; effort and S17 surface;
residual risks. Then a ranked recommendation and the probes needed before Codex writes the r4 spec.
