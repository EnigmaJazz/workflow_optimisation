# Q193: replace the deprecated model muse-spark-1.3-contributor (lean route)

Repository: workflow_optimisation. Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q193-muse-ember.
Branch: fix/q193-muse-ember. Tier 2 made the branch from main eb0d873.

Owner decision (18/12/26): use opencode-go/muse-ember-1.1, variant high, in place of
opencode-go/muse-spark-1.3-contributor. The provider deprecated the old model:
"AI.Error: Model muse-spark-1.3-contributor has been deprecated. Use muse-ember-1.1 instead."

Outcome: no live config, verifier check or test names the old model; every seat that used it uses the new one
with the same variant as before.
Known places (main eb0d873; grep the whole tree, these may be incomplete):
- global-config/opencode.json: agents review-readability (834), asi-review-readability (1357), stage-review (1523);
  the provider model entry "muse-spark-1.3-contributor" (2505, API http://127.0.0.1:8788/v1). Rename the entry key
  and "name" to the new model; keep the other fields unless you find evidence they differ.
- global-config/systematic.jsonc:166 project-standards-reviewer.
- global-config/rate-limit-fallback.json:610 (the fallback chain key for the model).
- verify/checkers/check-runtime-agents.cjs:144 (allowed variants).
- tests: test_q90_t30_fallback_repair, test_model_variants, test_grok_seat_policy, test_q90_t30_kimi_removal,
  test_stage_review, test_review_pipeline_permissions(.py/.js), test_claude_agent_seat_policy, test_q142_retire_mimo,
  test_model_independence.
Checks:
1. Confirm the provider at 127.0.0.1:8788 lists muse-ember-1.1 (GET /v1/models). If it does not, stop and report.
2. Model independence rules still hold (tests/test_model_independence.py). If the new model breaks a rule, stop
   and report; do not move other seats.
3. If the verifier entry or a module changes, run `python3 scripts/verifier_manifest.py update`.
Verification: run the affected test files only (list them), plus `python3 scripts/verifier_manifest.py check`.
Do not run the full suite. Use gentle-ai-verify-lean.
Threat model: in scope: an agent seat that fails at run time or loses model independence. Out of scope: hostile
actors. Risk: medium (seat policy others consume). Route: lean.
Commit on the branch with host_git_commit (Conventional Commits, suffix
"— ROUTED: global-tooling-change@lean (18/12/26)"). Then report the commit id and the test results.
Do not deploy. Tier 2 and the owner deploy.
