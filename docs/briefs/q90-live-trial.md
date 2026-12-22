# Live trial unit: step references in roles/tier-5.md

Task: add one test to `tests/test_roles.py`, class `Tier5Flow`. The test fails when the text of `roles/tier-5.md` names a step
("step 3", "step 4") that is not a numbered step of its `## Flow` section. Add a positive control: the same check finds a
reference to a missing step in a synthetic text. Reuse the helpers in the file.

Worktree: `/home/james/ai-workspace/worktrees/workflow_optimisation/q90-live-trial`, branch `test/q90-live-trial`, base `11348aef`.
Run id: `run_699dda9dd007`. Queue items: Q90-D1, Q199, Q111.
Risk class: low (test-only). Threat model: in scope: a test that passes without a check; out of scope: all else.

Constraints:

- Change only `tests/test_roles.py` and `ROUTER-LOG.md`. Do not change a file in `roles/`.
- This unit is also the live trial of the orchestrator route. Run `gentle-ai-verify-lean` on the diff, although the budget does
  not require it. After the work-unit commit, load the `orchestrator-native-review` skill and run the assessment. Start a native
  review only if the assessment says that it is due.
- No Codex review: do not call `host_codex_review`.
- Before you dispatch the writer, send one question to Tier 2 with `host_orca_report` (type ask): "Which name must the new test
  have?" Continue when the answer arrives. Use the name from the answer.
- While a subagent runs, Tier 2 sends you one short question in this session. Answer it at once, then continue.

In the result report, also give: the result of the `WORKFLOW.md` read, the skills that you loaded, the subagents that ran, and the
status that the ask returned.
