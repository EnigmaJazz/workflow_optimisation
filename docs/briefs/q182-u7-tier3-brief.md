# Q182 U7: docs and prompts for the lean route

Repository: workflow repo. Change ID: q182-u7-docs.
Worktree: /home/james/ai-workspace/worktrees/workflow_optimisation/tier3-impl-q182-u7
Branch: feat/q182-u7-docs. Base commit: 5f7e9865cb69e6fc47544646c74bc9856ef0a0da. Tier 2 made the branch.
Read CLAUDE.md in the worktree first.

## Context

Q182 makes the lean route the default. U3-U6 removed these agents and skills from the config:
`pm-odd`, `pm-systematic`, `planner`, `planner-evidence`, every `advisor-*-pre` and `advisor-*-post` seat,
`advisor-evidence`, `gentle-ai-verify`, `gentle-ai-verify-routine`, their `-astra` aliases, `odd-apply`,
and the skills `workflow-systematic` and `pm-handoff`. The lean route: the orchestrator dispatches
`gentle-ai-worker` (or `frontend-apply` for frontend work) and verifies with `gentle-ai-verify-lean`.
Tier 2 and Codex check the plan before the writer starts. No advice seat exists.
U7 removes the live text that still names the removed agents as current. This is the last unit.

## Unit spec (plan r4, row U7)

1. Prompts. `global-config/prompts/gentle-orchestrator/base.md:113` and
   `global-config/prompts/gentle-orchestrator/upstream/orchestrator.template.md:72` route verification to
   `gentle-ai-verify`. That agent does not exist now. Change the target to `gentle-ai-verify-lean`.
   If `tests/test_orchestrator_prompt_source.py` or a digest forbids the upstream edit, change only the
   overlay that produces the assembled prompt, and report it.
2. `CLAUDE.md` (repository):
   - line 80: remove `workflow-systematic` from the route skills that `workflow-route` selects;
   - lines 134-136 ("Advice is mandatory ... `advisor-*` subagents"): replace with the lean rule. Tier 2
     and Codex check the plan before the writer starts; there is no OpenCode advice seat.
3. `roles/tier-5.md`: rewrite step 1 "Route", the "May" line about the PM, Planner and advisors, and the
   "Inputs" line that names `docs/specs/pm-handoff.md` (now `docs/specs/archive/`). Use the lean route.
   Keep every section that `tests/test_roles.py` requires. Keep `version: 1`.
4. `WORKFLOW.md`: remove the legacy PM layer text. It says "retained until Q182 U3–U5" and that time
   has passed. This includes, at the base commit:
   - line 62 (the "Legacy PM layer" note) and line 84 (single owning PM session);
   - the Planner tier section (about lines 189-222);
   - line 244: state the agents that hold `host_review_acknowledge_approved` now. Read
     `global-config/opencode.json` for the fact; do not guess;
   - the legacy notes and `gentle-ai-verify` cells in "Verification and advice budget by task type"
     (about lines 566-599). Keep the budget table, but name `gentle-ai-verify-lean` as the verifier;
   - the section "Pre-code advice (advisors)" with the advisor model tables and the post-code advisory
     text (about lines 601-670). Keep any rule there that still applies to the lean route (for example
     "a failed check is a missing opinion, never an approval"). Move it to the lean section if needed.
   Do not change text that `verify/58-section-7-recipe.sh` anchors on (lines 109-124, 140, 162 of that
   script) or that a test reads. Run the tests to prove it.
5. `docs/specs/`: if a spec has a removed seat as its main subject, move it to `docs/specs/archive/`
   with `git mv`. Do not edit the other specs. List their references to removed names in the report.
6. `tests/test_q182_no_retired_agents.py`: add a final absence check over `WORKFLOW.md`, `CLAUDE.md`,
   `roles/*.md` and `global-config/prompts/**`. Match only a backtick-quoted exact name (for example
   `` `pm-odd` ``), so the words "planner" or "advisor" in prose do not fail. Keep the positive control
   (a planted backtick-quoted name fails) and the negative control (`` `gentle-ai-verify-lean` `` passes).
   If a surface keeps a removed name for a historical reason, report it; do not add an allowlist.

Do not change:
- `global-config/opencode.json`, `rate-limit-fallback.json`, `systematic.jsonc`, `global-config/plugins/`,
  `global-config/skills/`;
- `verify/`, `verify-workflow.sh`, the verify manifest. If a verify row fails, report it;
- `odd/`, `docs/TODO*.md`, `docs/handoffs/`, `docs/brainstorms/`, `docs/advisor/`, `docs/upgrades/`,
  `ROUTER-LOG.md` (history; Tier 2 owns the queue).
If a file needs a change that this spec does not cover, do not make it. Report it.

Risk: low (docs and prompt text). One prompt line changes a dispatch target. Codex reviews the diff after you finish.

## Dispatch

Test command (run it from the worktree, exact form):
/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/scripts/tier3-run-tests.sh py

Known sandbox failures on this base (not yours): test_opencode_v2_db_swap, test_codegraph_ensure,
test_cli_config_mirror.

When you finish, you must send `worker_done` with the orca command. Do not end your turn without it.
Report with `worker_done`:
- the output of `git --no-optional-locks --no-pager status --short`;
- the wrapper result (tests run, pass or fail, skips), with the failures that are not in the known list;
- the sections you removed from WORKFLOW.md, by heading;
- each reference to a removed name you left in a live surface, with the reason;
- anything left open.
Write the report in ASD-STE100 Simplified Technical English.
