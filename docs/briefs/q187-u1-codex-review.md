Q187 U1 diff review (Codex Tier 4, round 1 of at most 2, D43). Do not run tests. Do not change any file.

Candidate: commit HEAD of /home/james/ai-workspace/worktrees/workflow_optimisation/q187-use-before-reset (branch feat/q187-use-before-reset), diff against c64bf2c: scripts/usage_ledger.py, tests/test_usage_ledger.py, scripts/usage-ledger.thresholds.json.
Spec: section U1 of /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q187-plan.md (revision r3; steps 0-8 are the S#). You reviewed r1 and r2 of this plan.
Evidence: RED before code (5 failures, 22 errors); tests.test_usage_ledger 125 OK; full suite 1373 OK (skipped=2), one earlier background run had 1 unreproduced error; real route question: ranked claude,codex,opencode; real route --task plan: ranked antigravity,claude,codex; antigravity in route_tasks.question dies with exit 3 (Tier 2 probe).
Implementer choices to assess: the "60% weekly, 8% 5h" test uses 5h at 85% used (92% would be skip-tier3); each "resets in" part optional; negative burn floored at 0; pool with unknown surplus is not expiring; tie order = task list order; route_tasks replaces a default task list.

Threat model: as in the plan (D41). Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.
Blocker bar (D43): a BLOCKER only for a wrong route in real use, a wrong stored reset, or a break of the spec. Name the scenario. A test-proof gap is NON-BLOCKING.

Return a verdict per S# (MET, NOT_MET, NOT_VERIFIABLE), then findings with file:line under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
