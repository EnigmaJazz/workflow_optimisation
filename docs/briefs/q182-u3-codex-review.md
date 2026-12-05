Q182 U3 diff review (Codex Tier 4, round 1 of 2, D43). Do not run tests. Do not change any file.

Repository: this worktree, branch feat/q182-u3-remove-pms. Candidate: `git diff 97f50e2..47f6a40`. Read CLAUDE.md first.
Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q182-plan.md (r4), row U3a/U3b and notes B1, B4, R2.
Commits: da7a68f (Antigravity implementer: remove pm-odd and pm-systematic from opencode.json, rate-limit-fallback.json, systematic.jsonc, normative-ledger.md; checker blocks in check-runtime-agents.cjs; writer allowlist orchestrator only; retire workflow-systematic and pm-handoff in verify/55, verify/58, check-prompt-references.py; tests; archive copy of the pm-handoff spec). 47f6a40 (Tier 2: delete the two skill folders, the old spec and seven PM-only test files; drop workflow-systematic from ADAPTER_WORKFLOW_SKILLS in the guard; manifest and digest pin).
Size: most lines are deletions (141 added, 4597 removed). Tier 2 accepts one unit instead of U3a/U3b because the deletions are mechanical.
Tier 2 results: wrapper Python suite has only the known sandbox failures (test_opencode_v2_db_swap, test_codegraph_ensure, test_cli_config_mirror; fixed on the tracker by Q188 U5, not on this base). Guard bun tests 74 pass. tests/test_review_pipeline_permissions.js fails with the same assertion on main (host_plan_write tools-map key), so it is pre-existing. Manifest check ok.

Threat model (D41). In scope: a writer becomes dispatchable from an agent other than gentle-orchestrator (frontend writers also from the frontend lane); a permission grant or deny is lost or widened; a verifier check that protects a live boundary is removed instead of narrowed; config that no longer parses or names a missing agent; a planner, advisor-*, gentle-ai-verify* or odd-apply change that belongs to U4-U6. Out of scope: a hostile same-user process, kernel escapes, supply-chain attacks. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model or a break of the plan, with the scenario and path:line. A test-proof gap is NON-BLOCKING.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
