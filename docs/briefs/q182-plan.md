# Q182 plan r4: lean route becomes the deployed default (05/12/26)

Owner request 05/12/26: "let the orchestrator directly send to the apply subagents and remove all of the
setup around pm layer, planner and advice that is no longer used". Evidence: `docs/briefs/q182-lean-evidence.md`.
Inventory: section "Inventory" below (Haiku Explore, read-only, `workflow_optimisation-main` at `ee7f95a`).

Repository: `~/ai-workspace/workflow_optimisation-main` (main `ee7f95a`). Route: Tier 2 plan → Opus check
(large/high) → Codex D1 spec → OpenCode master (lean) or Claude implementer per unit → Tier 2 host suite →
Codex diff review (D43, two rounds) → owner commit, `derive --apply`, restart.

**Threat model (D41).** In scope:
1. A writer change lands without the checks that stay: Tier 2 host suite, `gentle-ai-verify-lean`, Codex diff review, owner commit.
2. Host mutation outside the sandbox. The sandbox broker gates (`sandbox_apply`, `host_*` approvals) do not change and must still apply to a writer dispatched by the orchestrator.
3. Availability: a removed agent name that is still referenced (task map, fallback, guard, verifier, derive, prompt) breaks config load, a dispatch, the verifier or derive.
4. Native review and review consent (Q173, Q108) do not change.
Out of scope: a hostile same-user process, enterprise adversaries, model prompt-injection beyond the existing sandbox boundary. Findings outside this go under OUT_OF_SCOPE and do not block.

**Risk:** high (routing guard, task permissions, route contract, verifier).

## Target flow (owner 27/11/26 and 05/12/26)

1. `gentle-orchestrator` (the master) plans. Tier 2 and Codex check the plan.
2. The master dispatches one writer (`gentle-ai-worker`; `frontend-apply` for frontend work) directly. Fix cycles go to the same writer.
3. The master dispatches `gentle-ai-verify-lean`.
4. Tier 2 runs the host suite; Codex reviews the diff.
5. Native review where the route requires it (unchanged). The orchestrator commits in the feature worktree through the ask-gated host_git_commit (owner approval); the owner merges to main, derives and restarts.

## What goes

| Group | Items |
|---|---|
| PM layer | `pm-odd`, `pm-systematic`, skill `pm-handoff`, guard PM concepts (`COORDINATOR_PATTERNS`, `PM_ONLY_WRITERS`, `PM_ROUTE_ADAPTER_SKILLS`, PM key minting, PM adapter-key gate, "orchestrator dispatched writing specialist" warning), `check-runtime-agents.cjs` PM checks, PM fallback chains, PM tests |
| Planner | `planner`, `planner-evidence`, Gate 1 / Gate 2 text, planner task map, planner tests |
| Advice | all `advisor-*` seats and `advisor-evidence`, the advice route stage in `ROUTE_STAGES`, the advice record check, advisor fallback list, advisor checker and tests, advice text in `WORKFLOW.md`, prompts and route skills |
| Verifiers | `gentle-ai-verify` (Sol), `gentle-ai-verify-routine`, their `-astra` alias; `gentle-ai-verify-lean` becomes the only verifier (owner 05/12/26: "We should be using the lean verifier anyway") |
| Writers | `odd-apply` if no route still needs it (open point P3) |

## What stays

Native review seats (`asi-review-*`, `review-*`, `jd-*`), `explore`, `gentle-ai-explore`, `general`, `vision`,
`frontend-dev*`, `frontend-apply*`, `gentle-ai-worker`, `gentle-ai-worker-local`, the sandbox broker gates,
the generic-task block in the guard, workflow keys, the tiny-fix route (re-pointed if it names removed seats).

## r2 changes (05/12/26)

Inputs: Opus check `docs/briefs/q182-opus-check.md` (LOCK WITH AMENDMENTS, A1-A8) and the Tier 3 draft
`docs/briefs/q182-tier3-draft.md` (Antigravity, independent). D17 comparison: both agree on scope. Material
differences and the r2 choice:
- Tier 3 keeps `odd-apply` as a second writer. Opus and Tier 2: retire it (same model `hy4-flash` as
  `gentle-ai-worker`; 8 sessions since lean). r2 retires it; one writer, `frontend-apply` for frontend work.
- Tier 3 rewrites prompts and skills last (C7), after the PM seats go (C6). Then the deployed prompt routes to
  removed seats between the two deploys. r2 keeps the prompt rewrite before any removal (Opus D2, D3).
- Tier 3 splits the large deletions into commits under 400 lines. r2 adopts that, so no owner size exception (P5 closed).
Adopted from Tier 3: `RETIRED_AGENT_PRESENT` verifier sweep and `tests/test_q182_no_retired_agents.py` with a
positive control; keep every global `deny` (V2 allows unruled tools, `derive-v2-config.py:12-14`); trim, not delete,
`test_advisor_models_off_google.py` (Google-seat ceiling); update the Astra alias count (`test_derive_v2_config.py:208`);
drain OpenCode sessions before each restart; owner removes the stale live `skills/pm-handoff` at deploy
(derive never deletes, `derive-v2-config.py:484-498`), and verify/55 `retiredWorkflowSkills` detects it.

Open points settled: P1 keep the `workflow-odd-secure` tracker stage, drop advice stages, drop the
`workflow-systematic` stage and its review-stage check. P2 retire `workflow-systematic` (verify/55 list); the lean
route skill names the frontend path. P3 retire `odd-apply`; tiny fix points at `gentle-ai-worker`. P5 split instead.
P7 close an absorbed item only where `docs/TODO-DONE.md` shows a PM, planner or advisor subject.
`host_git_head`, `host_git_branch`, `host_task_mark`, `host_plan_write`, `host_gate_verdict*` stay globally denied;
no prompt asks for them (Opus D5).

## r4 changes (Codex recheck r2, msg_169936d7b95b, `docs/briefs/q182-plan-codex-r2.txt`; D43 cap reached, Tier 2 fix, no third round)

- **R2 blocker (Deploy 1 vs `pm-systematic`).** `pm-systematic` (`opencode.json:2499`) needs the `workflow-systematic` skill, and `cjs:1445-1453,1633-1635` check that. So U2 retires no skill. U2 rewrites the text of `workflow-route` and `workflow-odd-secure` only. U3 retires `workflow-systematic` and `pm-handoff` (verify/55 `retiredWorkflowSkills`, verify/58 rows, `check-prompt-references.py`) in the same commit that removes `pm-odd` and `pm-systematic`. This supersedes the r3 B2 timing.
- **R2 partial (cleanup named twice).** One place only: the owner removes the live `skills/workflow-systematic` and `skills/pm-handoff` folders at Deploy 2. The U6 row names that step; U2 and U3 do not. Deploy 1 removes no live folder.

## Implementation notes (05/12/26)

- U1a is three commits (U1a-1 PM key gate, U1a-2 PM dispatch concepts, U1a-3 advice and workflow-systematic stages): the full change was 844 lines, 93% deletions.
- Deferred to U3: `ADAPTER_WORKFLOW_SKILLS` keeps `workflow-systematic` until `pm-systematic` goes; the write-only `.agent` writer (`persistLatestMessageAgent`) and `skill-*` markers go with the PM labels in the guard tests. U5 or U6: `/^advisor-/` in `READ_ONLY_SPECIALIST_PATTERNS`. U6: `odd-apply` in `ODD_SPECIALIST_WRITERS`.
- U6 also removes the frontend-apply grants from the design lanes (`frontend-dev`, `frontend-dev-premium`) and their place in the U1b writer allowlist; from U2 the design lane returns to the orchestrator (Codex U2 r2).
- Between U1a and U3 a PM dispatch gets only the ordinary stage warnings (warnings, dispatch resolves). Accepted.

## r3 changes (Codex plan review r1, msg_a9b3c9855b86, `docs/briefs/q182-plan-codex-r1.txt`)

- **B1 (U1b/U3).** The U1b writer-dispatcher allowlist is temporary: `{gentle-orchestrator, pm-odd, pm-systematic}` for the writers, because the PM grants (`opencode.json:2453,2587-2591`) live until U3 and `cjs:1607-1654` checks them. U3 removes the PM entries from that list in the same commit that removes the PM grants and their dependent checks. Final list: `gentle-orchestrator` only (frontend writers also from the frontend lane).
- **B2 (U2, Deploy 1).** U2 adds `workflow-systematic` and `pm-handoff` to `verify/55` `retiredWorkflowSkills`, so the owner removes both live skill folders at Deploy 1 (exact commands in the U2 hand-off), not at Deploy 2. U2 also migrates `verify/58-section-7-recipe.sh:140-141,430-447`, which still requires `workflow-systematic`.
- **B3 (U2).** U2 updates `global-config/AGENTS.md:253-257` (old checkout, retired adapter) and `verify/checkers/routing-canonical.md:5-9` in the same commit, because `verify/58:358-377` requires an exact match.
- **B4 (U3/U4).** U3 moves out the PM writer-grant assertions (`cjs:1841-1862`) and the "both PMs dispatch planner" assertions (`cjs:2083-2084,2144-2145`). U4 retires `plannerAdvisorVisibilityFailures` (`cjs:605-637`, call at `:675`), not U5.
- **B5 (U6).** U6 removes `odd-apply` from the writer list at `cjs:1769-1794` and moves the verifier registration, read-only tool and `sandbox_bash` checks from the old verifiers to `gentle-ai-verify-lean`.
- **NB.** U1b updates `tests/test_pm_task_allowlists.py:57-66`. The retired-name sweep has a positive control (a planted exact retired name fails) and a negative control (`gentle-ai-verify-lean` passes). Each unit asserts absence only of the names it removed; U7 runs the final all-name absence check.

## Units r2 (each one commit, at most about 400 changed lines; strict order)

| Unit | Content |
|---|---|
| U1a | Guard: drop `PM_ONLY_WRITERS`, `isCoordinator`, PM adapter skills and key gate, the writer-dispatch warning, advice stages and the advice-record warning, the `workflow-systematic` stage and review-stage check; keep the generic-task block, tracker stage and tiny-fix permit. Bun guard tests adapted. |
| U1b | Permissions and verifier: orchestrator task map `allow` for `gentle-ai-worker`, `frontend-apply`, `frontend-apply-local` (A5); replace `pmOnlyWriterDispatchFailures` with a writer-dispatcher allowlist (writer only from `gentle-orchestrator`; frontend writers from the orchestrator and the frontend lane) with glob-leak positive controls (A1); family pairs `[gentle-ai-worker, gentle-ai-verify-lean]`, `[gentle-orchestrator, gentle-ai-worker]` (A7); add the `RETIRED_AGENT_PRESENT` sweep and `test_q182_no_retired_agents.py` skeleton with positive control; manifest and pin. |
| U2 | Prompts and skills: orchestrator overlay, normative ledger, assembled prompt; `workflow-route`, `workflow-odd-secure` and `odd-and-review.md` for the lean flow (frontend path, tiny fix to `gentle-ai-worker`, stale `gpt-6-luna` text); move the brief-contract pointer check (cjs:1462) (A2); no skill is retired here (r4); repoint stale `~/ai-workspace/workflow_optimisation/WORKFLOW.md` and `ROUTER-LOG.md` paths to the deployable checkout (A3); `WORKFLOW.md` lean sections; state the same-family rule (keep or drop explicitly). Digest pins. **Deploy 1**, then one real lean unit as a smoke test. |
| U3a, U3b | Remove the PM seats `pm-odd`, `pm-systematic` (definitions, task maps, fallback chains, `coordinatorAgents` = orchestrator only, PM checker blocks, PM test files; `test_review_pipeline_permissions.py` loses only PM entries, A8); `pm-handoff` spec archived; retire skills `workflow-systematic` and `pm-handoff` in the same commit (verify/55 `retiredWorkflowSkills`, verify/58 rows 140-141, 146, 172, 430-447, `check-prompt-references.py` REQUIRED_SKILLS) (r4, A2, A6). |
| U4 | Remove `planner`, `planner-evidence`: definitions, grants, planner-handoff checker block with the global-deny assertion (cjs:2151) kept (A7), tests. |
| U5a, U5b | Remove all `advisor-*` seats and `advisor-evidence`: definitions split over two commits, task denies, fallback list, advisor checkers, tests (trim the Google-seat test). |
| U6 | Retire `gentle-ai-verify`, `gentle-ai-verify-routine`, their `-astra` alias, and `odd-apply`; `READ_ONLY_SPECIALIST_PATTERNS`; cjs:1656, cjs:2498 lists; Astra count test. **Deploy 2**: the owner removes the live `skills/pm-handoff` and `skills/workflow-systematic` folders (only place this step is named). |
| U7 | Docs: repo `CLAUDE.md` advice rule, `roles/tier-2.md`, `roles/tier-5.md` (`test_roles.py`), specs archived, absorbed items closed (P7); Claude-side rules that name OpenCode advisors through the change-set tool or owner edit. |

Every unit: full `unittest`, bun guard suite, `verifier_manifest.py check`, and the retired-name sweep.

## Done means (r2)

1. The deployed orchestrator dispatches `gentle-ai-worker` with no PM hop and no guard warning; the writer still prompts at `sandbox_apply` (positive control).
2. `RETIRED_AGENT_PRESENT` and `test_q182_no_retired_agents.py` find no removed name in source or derived config, fallback, guard, verifier, prompts or skills; their positive control finds a planted name.
3. Full suites, manifest check, `derive --apply` with no drift, plugin load check, V2 verifier pass.
4. Native review and consent: only PM entries leave `test_review_pipeline_permissions.py`; every orchestrator assertion stays byte-identical; Q173 tests pass.

## Inventory

Main surfaces (line numbers at `ee7f95a`): `global-config/opencode.json` agent blocks (verify 319-469, planner 568-741,
advisors 742-825 and 1822-2361, pm-odd 2362-2493, pm-systematic 2494-2633, odd-apply 2634-2697) and task maps
(orchestrator 847-912, second map 1514-1532, planner 642-654, pm-odd 2453-2460, pm-systematic 2587-2600);
`global-config/rate-limit-fallback.json` (pm 177, 198; advisor list 1075-1087);
`global-config/plugins/lib/routing-guard-helpers.ts` (26-140); `global-config/plugins/systematic-routing-guard.ts`
(468-481, 1013-1051, 1127-1183, 1273-1293); `global-config/plugins/astra-sol-upgrade.ts` (17, 59);
`global-config/prompts/gentle-orchestrator/*`; `global-config/skills/pm-handoff`, `workflow-*`; `WORKFLOW.md`;
`scripts/derive-v2-config.py` (248-251, 331-362); `verify/checkers/check-runtime-agents.cjs` (606-644, 1195-1600),
`verify/58-section-7-recipe.sh`, `verify/checkers/check-prompt-references.py`, `verify/57-section-6-plugin-mirrors.sh`.
Tests: `test_pm_*` (6 files), `test_q90_*`, `test_q138_pm_advisor_ownership`, `test_planner_advisor_visibility`,
`test_advisor_*` (3), `test_spec_advisor_seats`, `test_verify_lean`, `test_verify_routine`, `test_tiny_fix_route`,
`test_review_pipeline_permissions`, `test_derive_v2_config` (name pins), `test_astra_review_actors`,
`test_grok_seat_policy`, `tests/routing-guard/*.test.ts`.

## Owner decision O2 (05/12/26): size of deletion-dominated units

When deletions are more than 80% of a commit's changed lines, only the added lines count against the
about-400-line unit limit. This applies to the Q182 removal units (U3, U4, U5, U6). Codex U4 r1 B1 is closed by this decision.

Owner decision O3 (05/12/26): U6 (76bee5f, 237 added, 454 deleted) is accepted as one commit; only added lines count. Verifier checks are retargeted to gentle-ai-verify-lean, not dropped.
