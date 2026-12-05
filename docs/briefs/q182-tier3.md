# Q182 lean route as the deployed default (Tier 3, independent plan draft)

Change ID: q182-lean-default. Repository: workflow_optimisation. Base commit: ee7f95ac7b9c64e42e4741c10a989d3797b22ea6.

Do not edit any file in this checkout. Read with `view_file` and the read-only search tools.

## The change, as the owner selected it (05/12/26)

The owner wrote: "let the orchestrator directly send to the apply subagents and remove all of the setup around pm layer, planner and advice that is no longer used".

Facts:
- This repository holds the global OpenCode workflow config. `global-config/` is the source; `scripts/derive-v2-config.py` deploys it. `verify-workflow.sh` and `verify/` check it. Read `CLAUDE.md` first.
- Since 28/11/26 the work runs a "lean route": the orchestrator (`gentle-orchestrator`) plans; one writer (`gentle-ai-worker`) makes the change; `gentle-ai-verify-lean` verifies; outside reviewers check the plan and the diff. Today a `pm-odd` session sits between the orchestrator and the writer only because the deployed routing guard and task permissions require it.
- In the last 7 days the planner, the `advisor-*` agents and `gentle-ai-verify` (Sol) were almost unused. The owner wants `gentle-ai-verify-lean` as the only verifier.
- Native review (`asi-review-*`, `review-*`) stays. The sandbox broker gates and review consent stay.

Threat model: in scope are a change that lands without the checks that stay, host mutation outside the sandbox, and a removed agent name that is still referenced and so breaks config load, dispatch, derive or the verifier. Out of scope: a hostile same-user process and enterprise adversaries.

## Task

Write an independent implementation plan for this change:
1. List every surface to change or remove (file and line), grouped: PM layer, planner, advice, verifiers, writers, guard, route skills, prompts, verifier checks, fallback config, derive, tests, docs.
2. List what must stay and why.
3. Split the work into commits of at most about 400 changed lines. Give the order, and the points where the owner must deploy (derive and restart). Say which commit changes behaviour first.
4. For each commit, give the tests that prove it, and one check that would fail if a removed agent name is still referenced.
5. List the risks and the open decisions.

## Output

Write one Markdown file with `write_file` at `/home/james/orca/plan-drafts/workflow_optimisation/q182-lean-default.md`. If a permission prompt appears for that write, wait for it. Maximum 200 lines.

Then send `worker_done` once, with your model, the draft path and a three-line summary.

Stop if a forbidden command runs or if the hook is absent.
