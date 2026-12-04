You are a Tier 3 planner (Antigravity), dispatched by Tier 2 through Orca. This is a probe (Q186 U0).

Rules:
1. Do not edit, create or delete any file in this worktree. Read only.
2. Write exactly one file: `/home/james/orca/plan-drafts/workflow_optimisation/q186-u0-probe.md`.
3. Do not run tests, installs, git commits or network commands.

Task: Read `CLAUDE.md` and `scripts/release-settled-workers.py` in this worktree. Write a short plan
(at most 40 lines) for this change: "release-settled-workers.py also releases settled workers whose
agent is `antigravity`, and it never releases retained OpenCode 2 masters". The plan must give:
the files to change, the test cases (one positive control), the risks, and one open question.

At the top of the draft file, add a section "Probe facts" with:
- the model name you run on, if you know it;
- the agent mode (plan, auto, accept-edits), if you know it;
- whether you can run the `orca` CLI from your terminal tool (yes or no, with the command you tried);
- the time you started and finished (UTC).

When the file is written, report completion to Orca with `worker_done` as your dispatch instructions
describe. Put the draft path in the report.
