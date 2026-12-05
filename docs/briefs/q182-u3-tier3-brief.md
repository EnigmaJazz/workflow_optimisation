# Q182 U3: remove the PM seats pm-odd and pm-systematic, retire two skills

Repository: workflow repo. Change ID: q182-u3-remove-pms.
Worktree: /home/james/ai-workspace/worktrees/workflow_optimisation/tier3-impl-q182-u3
Branch: feat/q182-u3-remove-pms. Base commit: 97f50e27681160de124fb059a948b7902ff2a3cd.
Read CLAUDE.md in the worktree first.

## Context

Q182 makes the lean route the default. The orchestrator `gentle-orchestrator` now dispatches writers itself
(U1a, U1b, U2 are on main). The PM layer is now dead. U3 removes it. Later units remove `planner` (U4),
the `advisor-*` seats (U5) and the old verifiers (U6). Do not touch those in U3.

## Unit spec (plan r4, row U3)

Remove the PM seats `pm-odd` and `pm-systematic`:
1. `global-config/opencode.json`: remove both agent definitions, every task-map entry that names them,
   every fallback-chain entry that names them. Set `coordinatorAgents` to `gentle-orchestrator` only.
2. `verify/checkers/check-runtime-agents.cjs`:
   - remove the PM checker blocks (PM grants, PM writer-grant assertions, "both PMs dispatch planner"
     assertions);
   - remove the PM entries from the writer-dispatcher allowlist, so the writer list is `gentle-orchestrator`
     only (frontend writers also from the frontend lane);
   - remove the `ADAPTER_WORKFLOW_SKILLS` entry `workflow-systematic`.
   Keep every check that does not depend on a PM.
3. Retire the skills `workflow-systematic` and `pm-handoff` in the same change:
   - add both names to `retiredWorkflowSkills` in `verify/55-section-3-skills.sh`;
   - remove the rows in `verify/58-section-7-recipe.sh` that require them;
   - remove them from REQUIRED_SKILLS in `verify/checkers/check-prompt-references.py`;
   - delete `global-config/skills/workflow-systematic/` and `global-config/skills/pm-handoff/`.
4. Move `docs/specs/pm-handoff.md` to `docs/specs/archive/pm-handoff.md`. Create the folder if it does not exist.
5. Tests:
   - delete the test files that exist only for the PM layer, for example `tests/test_pm_layer_prompts.py`,
     `tests/test_pm_handoff_spec.py`, `tests/test_pm_handoff_skill.py`, `tests/test_pm_writer_visibility.py`,
     `tests/test_pm_git_head_grants.py`, `tests/test_q90_pm_reassign.py`,
     `tests/test_q138_pm_advisor_ownership.py`;
   - in `tests/test_review_pipeline_permissions.py`, remove only the PM entries;
   - in the other tests that name `pm-odd` or `pm-systematic`, remove or change only the PM parts;
   - in `tests/test_q182_no_retired_agents.py`, add `pm-odd`, `pm-systematic`, `workflow-systematic` and
     `pm-handoff` to the names whose absence is asserted. Keep the positive control.

Do not change:
- `planner`, `planner-evidence`, any `advisor-*` seat, `gentle-ai-verify*`, `odd-apply`;
- the frontend-apply grants of the design lanes;
- `global-config/plugins/` (the guard was done in U1a);
- `verify-workflow.sh` and the manifest (Tier 2 updates the digest pin after you finish).

If a file needs a change that this spec does not cover, do not make it. Report it.

Risk: medium (permissions config and verifier checks). Codex reviews the diff after you finish.

## Dispatch

Test command (run it from the worktree, exact form):
/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/scripts/tier3-run-tests.sh py

Report with `worker_done`:
- the output of `git --no-optional-locks --no-pager status --short`;
- the wrapper result (tests run, pass or fail, skips);
- each `pm-odd`, `pm-systematic`, `workflow-systematic` or `pm-handoff` reference you left, with the reason;
- anything left open.
Write the report in ASD-STE100 Simplified Technical English.
