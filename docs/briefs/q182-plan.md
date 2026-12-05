# Q182 initial plan r1: lean route becomes the deployed default (05/12/26)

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
5. Native review where the route requires it (unchanged). Owner commits, derives and restarts.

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

## Units (each one commit; behaviour change first, removal after)

| Unit | Content | Estimate (authored, incl. deletions) |
|---|---|---|
| U1 | Direct dispatch: orchestrator task map allows `gentle-ai-worker` (and `odd-apply` per P3); guard drops the writer-dispatch warning, `PM_ONLY_WRITERS`, the advice stage and the advice record check; guard tests (bun) adapted. PM seats still exist but are unused. | ~350 |
| U2 | Prompts and skills: orchestrator overlay, normative ledger, base and template text for the lean flow; `workflow-route`, `workflow-odd-secure`, `workflow-systematic` (P2), `pm-handoff` skill removed; `WORKFLOW.md` sections (PM 66, Planner 169-196, advice 542-591, 637-643); prompt regeneration and the nonprompt digest pin. **Deploy point 1** (owner derive + restart). | ~400 |
| U3 | Remove PM seats: `pm-odd`, `pm-systematic` definitions, task maps, fallback chains, `check-runtime-agents.cjs` PM checks, PM test files, guard PM identity and key code; verifier manifest and pin. | large deletion, see P5 |
| U4 | Remove planner and advisors: definitions, task maps, fallback list, `REQUIRED_VISIBLE` and advisor checker, planner/advisor tests; verifier manifest and pin. | large deletion, see P5 |
| U5 | Retire `gentle-ai-verify` and `-routine`: definitions, astra alias rule for them, tests (`test_verify_lean`, `test_verify_routine`, `test_spec_advisor_seats` pins), `READ_ONLY_SPECIALIST_PATTERNS`. **Deploy point 2.** | ~250 |
| U6 | Docs: archive `docs/specs/pm-handoff.md`, Gate 1/2 parts of `multi-tier-orchestration*.md`, `routing-guard-q03.md` stage text; repo `CLAUDE.md` advice rule; tracker `roles/`; Claude-side rules that name OpenCode advisors (`~/.claude/rules/advisor.md` "advisor-spec-pre", Tier 2 memory `brief-advice-explicitly`) through the change-set tool or owner edit. | ~200 |

Order: U1 → U2 → deploy 1 → one real lean unit as a smoke test → U3, U4, U5 (independent after U2; serialise where
files collide: `opencode.json`, `check-runtime-agents.cjs`, `rate-limit-fallback.json`) → deploy 2 → U6.

## Done means

1. The deployed orchestrator dispatches `gentle-ai-worker` with no PM hop and no guard warning; a writer still cannot install to the host without the broker gates (positive control: a `sandbox_apply` still prompts).
2. No config, guard, verifier, derive, fallback, prompt or skill references a removed agent (a scripted name scan over `global-config/`, `verify/`, `scripts/`, with a positive control that finds a planted name).
3. `python3 -m unittest discover -s tests`, `HOME="$(mktemp -d)" bun test tests/routing-guard`, `scripts/verifier_manifest.py check` pass; `derive --apply` and the V2 verifier report no drift; OpenCode loads the config (plugin load check).
4. Native review start and consent behaviour unchanged (existing Q173 tests pass untouched).

## Open points for the Opus check and the Codex spec

- **P1 Stage gates.** After the advice stage goes, does `ROUTE_STAGES` keep any stage (tracker)? Proposal: keep the tracker stage only if a test shows it catches something in lean; else remove `ROUTE_STAGES` stages for writers and keep the generic-task block.
- **P2 Route skills.** `pm-systematic` had zero sessions in 21 days. Proposal: retire `workflow-systematic` and make `workflow-route` select the lean route (rewritten `workflow-odd-secure`) for all task classes. `workflow-sdd-secure`: check whether it is still live; remove only if dead.
- **P3 `odd-apply`.** 8 sessions after 28/11 (sandbox, before its lean rule). Proposal: retire it; `gentle-ai-worker` is the one writer; tiny-fix route re-pointed to `gentle-ai-worker`.
- **P4 Deploy point 1 safety.** Between U1/U2 and U3–U5, removed-in-prompt but still-defined seats are harmless; confirm no prompt or skill still routes to them.
- **P5 Size.** U3 and U4 are mostly deletions (agent blocks ~300 and ~700 lines plus tests). Proposal: owner size exception for pure-deletion units, with the name scan as the proof, instead of splitting deletions across many commits.
- **P6 Verifier.** `check-runtime-agents.cjs` is large; prefer deleting whole checks over editing them, and keep `ASTRA_REVIEW_ACTOR` and native-review checks.
- **P7 Absorbed items.** Q182 absorbs Q05, Q09, Q11, Q16–Q20, Q28, Q56, Q57, Q60, Q61, Q71, Q72, Q74, Q75, Q77, Q80–Q84, Q91, Q113, Q127, Q129, Q130, Q144 (bodies in `docs/TODO-DONE.md`). Close each that the lean route makes void; keep only what survives.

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
