Q182 U4 diff review (Codex Tier 4, round 1 of 2, D43). Do not run tests. Do not change any file.

Repository: this worktree, branch feat/q182-u4-remove-planner. Candidate: `git diff d0249f7..f163507` (one commit). Read CLAUDE.md first.
Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q182-plan.md (r4), row U4 and notes A7, B4.
Content: Antigravity implementer removed planner and planner-evidence from opencode.json, plannerAdvisorVisibilityFailures and the planner agent checks in check-runtime-agents.cjs (the planner-handoff block keeps only PLANNER_GLOBAL_HOST_DENY_CHANGED, with a positive control), added both names to RETIRED_AGENT_NAMES, and edited tests. Tier 2 deleted tests/test_q90_planner.py and tests/test_planner_advisor_visibility.py, removed fallbackModels["opencode/hy4-flash-free"] from rate-limit-fallback.json (planner was its only user; the checker refused an inactive source), updated test_q182_v2_policy_entry.py:90, and updated the manifest and digest pin.
Tier 2 results: host python Ran 1241 OK (skipped=2); guard bun 68 pass; tests/test_review_pipeline_permissions.js passes; manifest check ok at f163507; wrapper suite only the known sandbox failures.

Threat model (D41). In scope: a permission grant or deny is lost or widened (above all global host_plan_write, host_gate_verdict, host_task_mark stay deny, and no active agent gains them); a verifier check that protects a live boundary is removed instead of narrowed; config that no longer parses or names a missing agent or model; an advisor-*, gentle-ai-verify* or odd-apply change that belongs to U5-U6. Out of scope: a hostile same-user process, kernel escapes, supply-chain attacks. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model or a break of the plan, with the scenario and path:line. A test-proof gap is NON-BLOCKING.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
