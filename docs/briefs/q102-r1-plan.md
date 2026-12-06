# Q102 R1 plan r3: stage-review agent and the Tier 1 review flow (06/12/26)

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
| R1b | sandbox (sandbox Tier 2) | Broker: (1) a bounded read-only stage diff for the stage-review role: the pinned baseline-to-result content diff of one stage (new `host_stage_diff`, or a diff field on `host_stage_show`), size-capped with an explicit truncation marker, no shell or worker; (2) admit `gentle-orchestrator` (broker-derived identity) to `stageList`/`stageShow` only (not the diff, not a decision; exempt only those two from the shared stage-review set, `service.ts:242-261`, `validation.ts:1041-1042`); decisions stay `stageReviewAgents`-only; fragment comment and `docs/staging/plan.md`, `docs/threat-model.md` amended for O4; broker tests. |
| R1c | workflow | After R1b installs: `gentle-orchestrator` `host_stage_list`/`show` allow; orchestrator overlay: confirm the chain and stage before work, never call a decision tool; verifier assert updated. |
| R1d | workflow (docs) | `roles/tier-1.md` and `roles/README.md`: the O3 flow and the broker stage states (`BUILDING`, `READY`, `APPROVED`, `REJECTED`, `STALE`, `APPLYING`, `APPLIED`, event `APPLY_REFUSED`). |

Order: R1a and R1b in parallel, but the review flow works only after R1b (1) is deployed, because the existing stage tools return commit IDs and paths, not file content (Codex r1 B1); R1c after R1b is installed; R1d with R1a or after it. Each unit: lean route, Codex diff review with a SECURITY section (R1a, R1b, R1c). Deploy (owner): derive --apply and V2 restart after R1a and after R1c; broker restart after R1b.
Done means: Tier 1 opens a `stage-review` session on a real staged chain, a decision call shows the owner's prompt, the broker records the decision; the orchestrator lists stages but a decision call from it is refused (positive and negative controls).

## r2 changes (Codex plan check r1, msg_720813027d25)

- B1: the walk-through needs the content diff. R1b (1) adds a bounded read-only stage diff for `stage-review`; R1a grants it once it exists (allow, read-only). Tier 1 does not supply diffs.
- R1a verifier asserts go into the V2 verifier path (`verify/59-section-8-9-config-runtime.sh:165-185`, `check-q182-v2.cjs`): effective rule order and resolved Task maps including plugin agents; the exact `stage-review` deny follows any matching wildcard; no `stage-review-astra` from either Astra path (`derive-v2-config.py:341-366`, `astra-sol-upgrade.ts:97-105`). Manifest and pin after each checker change.
- Fallback: the existing Muse chain (`rate-limit-fallback.json:610`) falls back to DeepSeek, the orchestrator's family. `stage-review` gets no fallback (fail closed: a missing reviewer is a missing opinion), so O2 holds.
- Owner 06/12/26: every Muse Spark 1.3 Contributor request goes to OpenCode Go through the proxy, never to Command Code. Proxy change `72117f2` (opencode-go-proxy `feat/muse-spark-contributor-go-only`): go-only, no cc backend. The `opencode-go` provider base URL is the proxy (`http://127.0.0.1:8788/v1`).
- Deployment check: the active broker `BROKER_STAGE_REVIEW_AGENTS` includes `stage-review` (a set but empty value replaces the default, `broker/src/config.ts:445-448,505`).
- Order: R1c after R1a and R1b deployment.
- Done means (amended): one new stage with a visible content change; the agent shows its diff; a refused prompt writes no event; an allowed prompt records the exact pinned commit; the stage meets the approval gate (`staging-chain.ts:724-742`); the orchestrator lists stages and a decision call from it is refused.

## r3 changes (Codex plan check r2, msg_68e5c6c74678; D43 cap reached, Tier 2 fix by rule, no third round)

- B1: R1b (1) is a diff field on `host_stage_show` (`stageShow`), not a new tool. The broker fills it only for the broker-bound `stage-review` identity; `gentle-orchestrator` gets `stageShow` without the field. No new tool spec, derive rule, installer entry or V2 plugin install. The review flow (O3) is ready only when R1a and R1b are both deployed.
- B2: the diff is complete or the stage cannot be decided. If the content diff exceeds the broker cap (one large file included), the field says `truncated`, and the broker refuses `approve` and `apply` for that stage, the same as for a cut path list (`staging-chain.ts:645-668`). Tier 1 then asks for the stage to be rejected and rebuilt smaller. No paging.
- B3: R1a adds `stage-review` to `noFallbackAgents` in `rate-limit-fallback.json` (mandatory), with a verifier assert, so the shared Muse-to-DeepSeek chain never applies.
- NB carried: decision tools must be effective `ask` on V2 (assert it); fix the `docs/threat-model.md:362` wording (the prompt shows commit and paths, not the diff) in R1b; prove Task exclusion of `stage-review` with a plugin agent and a positive target; test both O4 reads and all four decision denials; check the live `BROKER_STAGE_REVIEW_AGENTS`; on a client timeout, Tier 1 and the agent check stage history before a retry (state it in the prompt and `roles/tier-1.md`).
