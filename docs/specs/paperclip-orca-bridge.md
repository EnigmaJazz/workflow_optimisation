# Paperclip to Orca bridge and the Orca agent setup

**Status:** DRAFT for owner review (2026-11-11). Queue: Q119 (Paperclip spike), Q97 (Claude Code in
Orca), Q124 (Codex role). Parent spec: `docs/specs/multi-tier-orchestration.md` sections 7 and 12.
Evidence for every Paperclip fact below: the read-only README review recorded under Q119 in
`docs/TODO.md` (clone of `github.com/paperclipai/paperclip` at `d9d5958`).

## 1. Decisions this design must keep

| Ref | Rule |
|---|---|
| D21 | Orca is the only launcher. Paperclip assigns work through tickets and records cost, but never starts a CLI. |
| D14 | Paperclip holds macro oversight (roles, budget, approval). Repo trackers (`docs/TODO.md`, `odd/tasks/`) stay the task source of truth. |
| D12 + OPEN-6 sign-off | Antigravity is never driven by an agent, orchestrator or script. The owner pastes every Antigravity prompt. |
| Q119 owner decisions | Paperclip attaches host-side only, has no sandbox access and needs no nono profile change. It runs as a user service. |
| D5 | Tier 2 (Claude Code) writes no code without an owner override; implementation goes to OpenCode 2 masters. |

## 2. Shape

```
Paperclip (user service, 127.0.0.1:3100)
   | heartbeat: http adapter POSTs {runId, agentId, companyId, context{taskId, wakeReason, commentId}}
   v
Bridge (user service, 127.0.0.1:<bridge-port>, host-side)
   | maps agentId -> Orca agent profile; checks budget and policy; never runs an agent CLI itself
   v
Orca  (orca orchestration worker-start --run <run> --agent <id> | --terminal <handle>)
   |
   v
Agent session (OpenCode 2 master, Codex, Claude Code) -> works in its worktree; the bridge reads the result from the Run
```

The bridge is the only new component. It translates a Paperclip wake into an Orca dispatch and an
Orca result into Paperclip issue comments and cost events. It holds no repository write access. The
bridge is the only Paperclip REST client: no Paperclip credential or network grant enters any agent
session, so no sandbox profile changes (section 1, Q119).

## 3. Paperclip configuration (owner installs)

- Pinned managed install (`paperclipai install --version <X>`), data under `~/.paperclip`, then
  `paperclipai onboard --yes --no-install-service` and `paperclipai service install`.
- Drop-in for the generated `paperclipai.service`:
  `PAPERCLIP_BIND=loopback`, `PORT=3100`, `PAPERCLIP_TELEMETRY_DISABLED=1`, `DO_NOT_TRACK=1`,
  `PAPERCLIP_ANNOUNCEMENTS_ENABLED=false`, `PAPERCLIP_UPDATE_CHECK=0`,
  `PAPERCLIP_ADAPTERS=[{"adapterType":"http"}]`,
  `PAPERCLIP_HTTP_ADAPTER_PRIVATE_ENDPOINT_ALLOWLIST=http://127.0.0.1:<bridge-port>`,
  `HEARTBEAT_SCHEDULER_ENABLED=false` (wakes come from assignments and comments only).
- Auth mode `authenticated` + `private` on loopback. `local_trusted` is refused: it gives every
  loopback caller board rights with no authentication.
- No AI connections or subscription credentials are stored in Paperclip, so quota windows stay
  unavailable by design. Usage comes from the Q120 ledger.

## 4. Bridge behaviour

**Inbound (Paperclip wake to Orca dispatch).**
1. Accept only POSTs from loopback that carry a shared secret header configured in both services.
2. Look up `agentId` in the bridge's agent map (section 5). An unmapped agent is refused and a
   comment is posted on the issue; nothing is launched.
3. Read the issue (`GET /api/issues/{id}`) and its budget state. A paused agent, an exceeded
   budget or a `pending_approval` state is refused with a comment.
4. Build the brief from the issue: title, description, the linked repo tracker reference (D14) and
   the Risk class. The brief builder is per profile: OpenCode 2 briefs name the PM route ("route
   through pm-odd, WORKFLOW.md:146"); Codex goes through `dispatch-worker.sh --agent codex --spec`
   so `roles/codex-commands.md` is prepended; Claude briefs carry the `roles/tier-2.md` limits (D5,
   Run-bound). A missing tracker reference is refused with a comment.
5. Dispatch through Orca, Run-bound (`--run`). Reuse the retained master for the repository when
   one exists; start one only when none exists.
6. Reply to Paperclip within its timeout with the Orca dispatch id; the run continues
   asynchronously.

**Outbound (Orca result to Paperclip).**
- Watch the Run and map completion, questions and failures to issue comments and status changes
  (`in_progress`, `in_review`, `blocked`, `done`). The watch keeps a cursor and per-dispatch state on
  disk (`~/.local/state/paperclip-orca-bridge/`): `scripts/orca-watch.py` marks the whole inbox seen
  at start (`scripts/orca-watch.py:72`), so a message that arrives between runs would be dropped.
- Completion is not `worker_done` alone: a sandboxed OpenCode 2 master has no shell to send it
  (`docs/specs/multi-tier-orchestration.md:137-138`). Until a reviewed reporting tool exists, the
  bridge also reads `worker-list` state and `worker-read` (section 6).
- Post one cost event per finished dispatch: `agentId`, `occurredAt`, `provider`, `model`,
  `costCents` (0 when unknown), `billingType` (`subscription_included` for subscription seats,
  `metered_api` for API keys), `costStatus: unpriced` when no price is known, and an
  `idempotencyKey` of the dispatch id.
- Questions that need the owner (product, consent, protected path) become `request_board_approval`
  approvals in Paperclip, never an automatic answer.

**Never.** The bridge never runs an agent CLI, never writes to a repository, never answers a
native-review consent, and never launches Antigravity.

## 5. Agent map (Orca profiles)

| Paperclip role | Orca agent id | Launch | Lifecycle | Notes |
|---|---|---|---|---|
| Tier 5 implementer (per repo) | `opencode2` | `worker-start --agent opencode2 --run` once, then `--terminal <handle>` | retained master per repo | Brief must name the PM route. Busy master: hold the wake in a per-repo queue until the active dispatch settles (section 6). |
| Tier 4 reviewer | `codex` | `worker-start --agent codex --run` with `roles/codex-commands.md` prepended | one-shot, released after verdict | Read-only review of an unapplied diff; never runs tests. |
| Tier 2 manager helpers | `claude` | `worker-start --agent claude --run` | one-shot | Replaces bare `orca agent launch` so the session is Run-bound and can report (Q97 finding). |
| Antigravity (Google) | `antigravity` | `orca agent launch --agent antigravity` with **no** `--prompt` | owner-driven | Never mapped in the bridge. Owner pastes the prompt (D12, OPEN-6). |

## 6. Orca setup gaps to close first

| Gap | Evidence | Fix |
|---|---|---|
| Masters do not survive an Orca restart | 2026-11-11: every retained terminal returned "handle belongs to the Orca server that issued them" | Bridge and watcher treat a dead handle as "no master": launch a new one, re-brief from the tracker. Record the handle per repo in the bridge state. |
| `dispatch-worker.sh` cannot re-prompt and retain | `--agent` with `--terminal` fails silently; retain runs only when `--agent opencode2` is in the arguments (`scripts/dispatch-worker.sh:40`). Retention is per dispatch: the Q134 master was released on 2026-11-10 after an unretained re-prompt. The script also exits 0 without checking for a dispatch id (`:36`). | Retain whenever the target is an OpenCode 2 terminal; fail on a missing dispatch id; surface `worker-start` errors (owner commits, S17). |
| Busy master refuses re-prompt | 2026-11-11 correction dispatches `failed` | Bridge holds the wake in a per-repo FIFO and re-prompts with `worker-start --terminal` once the active dispatch settles, so every unit has a dispatch id for status and cost. `orca terminal send` only answers a question inside an active dispatch; it creates no dispatch id. |
| Fresh masters skip PMs | Q135 and Q102 P1 masters, 2026-11-11 | Brief names the route; bridge checks the first route line in `worker-read` before marking `in_progress`. |
| No completion signal from sandboxed masters | `docs/specs/multi-tier-orchestration.md:137-138`; Q105 master "orca report is not working", 2026-11-10 | Choose the signal (`worker-list` state, `terminal wait --for tui-idle`, or a reviewed broker reporting tool) before the bridge outbound unit. |

## 7. Phases

Section 6 gaps come before the real task, not after it: phase 5 cannot reuse masters or see
completion without them.

1. **Install** (owner): Paperclip pinned, drop-in as section 3, authenticated mode; one company,
   one project per repository, agents of type `http` only. Check: creating a `claude_local` agent is
   refused with 422; an existing-agent probe answers the UNKNOWN in the review; one dummy `http`
   agent pointed at a loopback listener captures the real wake payload and timeout.
2. **Orca gaps** (OpenCode 2 masters, tests first with a fake `orca` on `PATH`): `dispatch-worker.sh`
   retain and dispatch-id check; a watch cursor; the completion signal decision.
3. **Bridge inbound** (OpenCode 2 master, in this repository): refusal paths, agent map, per-profile
   briefs, per-repo queue, one dry-run dispatch with Orca stubbed.
4. **Bridge outbound**: Run watch with cursor, status mapping, cost events, board approvals.
5. **One real task** across two repositories (Q119 description), with cost events and the macro
   issue kept in step with the repo tracker.

Order: 1 and 2 in parallel; 3 after the `dispatch-worker.sh` unit of 2; 4 after 2 and 3; 5 after 1
and 4. Every unit that touches `scripts/**` gets a Codex review with a SECURITY section, then the
owner commits.

## 8. Open questions for the owner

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

## 9. Review record

- 2026-11-11, Antigravity parallel plan (owner-pasted, read-only). Accepted after file checks: agent
  sessions hold no Paperclip key (section 2); Orca gaps before the real task (section 7); no raw
  `terminal send` dispatches (sections 5, 6); persisted watch cursor and completion signal (section
  4); per-profile briefs (section 4). Corrected in its plan: `verifier_manifest.py` takes `check`, not
  `--check`, and covers only the verifier modules; `verify-workflow.sh` is not a done check (it
  mutates the live config and runs paid probes); `release-settled-workers.py` already releases any
  settled, owned, unretained worker; its spike S-4 is answered (retention is per dispatch).
