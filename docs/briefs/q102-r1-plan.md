# Q102 R1 plan r1: stage-review agent and the Tier 1 review flow (06/12/26)

Owner decisions (06/12/26):
- O1. Install the `stage-review` agent (the unfinished P2 handover, sandbox `docs/staging/plan.md:214-255,340`).
- O2. Model: `opencode-go/muse-spark-1.3-contributor`. It differs from the orchestrator (`opencode-go/deepseek-v4.1-flash`) and the writers (`opencode-go/hy4-flash`).
- O3. The review flow, repeated for every repository with staged work:
  1. Tier 1 starts a `stage-review` session. The agent walks through each staged diff in turn. For each, it gives Tier 1 a summary and an opinion on whether the change is valid.
  2. The owner works through the diff with Tier 1.
  3. Tier 1 tells the agent which decision tool to call (`host_stage_approve`, `host_stage_reject` with a revision note, `host_stage_apply`, `host_stage_reconcile`).
  4. The owner allows or refuses the `ask` prompt for that tool call. The prompt is the owner's consent; Tier 1 never answers it.
- O4. The orchestrator gets read-only stage access (`host_stage_list`, `host_stage_show`) to confirm it works in the correct stage. This changes the sandbox design ("stage tools for stage-review only", `docs/staging/plan.md:241-255`, `docs/threat-model.md:361`).

Facts (git, 06/12/26):
- The broker admits decisions only from `stageReviewAgents` (`broker/src/config.ts:505`, default `stage-review`; `role-policy.ts:534-556`).
- The broker refuses `host_stage_list`/`show` from any other identity (`broker/src/service.ts:255-258`, `STAGE_REVIEW_ONLY`). So O4 needs a broker change.
- No agent definition or prompt for `stage-review` exists in either repository. The workflow config denies all `host_stage_*` globally (`global-config/opencode.json:1578-1583`) and grants them to no agent. The live V2 config has no `stage-review` agent.

Threat model (D41). In scope: an agent other than `stage-review` calls a decision tool; a decision runs without the owner's prompt; the orchestrator or a writer dispatches `stage-review` as a subagent; the orchestrator's read grant widens to a decision tool; `stage-review` gets a worker, write, shell or mutation tool. Out of scope: a hostile same-user process, compromised credentials, prompt injection through diff content beyond the owner's prompt gate.

## Units

| Unit | Repo | Content |
|---|---|---|
| R1a | workflow | `global-config/opencode.json`: agent `stage-review` (`mode: primary`, model per O2, `permission` starts from deny: only `read`/`grep`/`glob` on the project, `host_stage_list`/`show` allow, `host_stage_approve`/`reject`/`apply`/`reconcile` ask; no task, no sandbox, no edit, no bash, no host mutation); prompt `global-config/prompts/stage-review.md` (the walk-through and the summary-and-opinion output per stage, revision note on reject, never call a decision tool unless Tier 1 asks in the session, S17 stages are never applied here); an explicit `"stage-review": "deny"` in every other agent's `permission.task`; `rate-limit-fallback.json` entry if the checker requires one; derive (`scripts/derive-v2-config.py`) keeps the agent and its `-astra` alias rule; verifier checks in `check-runtime-agents.cjs` (the three P2 asserts: the deny entry for every agent, its precedence over any broader rule, `host_stage_*` enabled for `stage-review` only, with O4's two read tools also allowed for `gentle-orchestrator` once R1c lands); tests with positive controls; manifest and pin. |
| R1b | sandbox (sandbox Tier 2) | Broker: admit `gentle-orchestrator` (broker-derived identity) to `stageList`/`stageShow` only; decisions stay `stageReviewAgents`-only; fragment comment and `docs/staging/plan.md`, `docs/threat-model.md` amended for O4; broker tests. |
| R1c | workflow | After R1b installs: `gentle-orchestrator` `host_stage_list`/`show` allow; orchestrator overlay: confirm the chain and stage before work, never call a decision tool; verifier assert updated. |
| R1d | workflow (docs) | `roles/tier-1.md` and `roles/README.md`: the O3 flow and the broker stage states (`BUILDING`, `READY`, `APPROVED`, `REJECTED`, `STALE`, `APPLYING`, `APPLIED`, event `APPLY_REFUSED`). |

Order: R1a and R1b in parallel; R1c after R1b is installed; R1d with R1a or after it. Each unit: lean route, Codex diff review with a SECURITY section (R1a, R1b, R1c). Deploy (owner): derive --apply and V2 restart after R1a and after R1c; broker restart after R1b.
Done means: Tier 1 opens a `stage-review` session on a real staged chain, a decision call shows the owner's prompt, the broker records the decision; the orchestrator lists stages but a decision call from it is refused (positive and negative controls).
