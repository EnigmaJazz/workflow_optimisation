Q182 U5 diff review (Codex Tier 4, round 1 of 2, D43). Do not run tests. Do not change any file.

Repository: this worktree, branch feat/q182-u5-remove-advisors. Candidate: `git diff f163507..b9c2080` (one commit). Read CLAUDE.md first.
Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q182-plan.md (r4), row U5a/U5b and owner decision O2 (size: when deletions are more than 80% of changed lines, only added lines count). This commit: 206 added, 1627 deleted (89% deletions); U5a/U5b are one commit under O2.
Content: Antigravity implementer removed the 13 advisor seats (advisor-{design,integration,maintainability,security,spec,testing}-{pre,post}, advisor-evidence) from opencode.json and rate-limit-fallback.json, advisorModelPolicyFailures and its probes from check-runtime-agents.cjs, added the names to RETIRED_AGENT_NAMES, trimmed tests. Tier 2 removed /^advisor-/ from READ_ONLY_SPECIALIST_PATTERNS (global-config/plugins/lib/routing-guard-helpers.ts) and the guard test entry; deleted tests/test_advisor_checker_integration.py and tests/test_advisor_checker_policy.py; reduced tests/test_spec_advisor_seats.py to its Claude Agent seat class, now tests/test_claude_agent_seat_policy.py; updated the manifest and digest pin.
Tier 2 results: host python Ran 1206 OK (skipped=2); guard bun 68 pass; tests/test_review_pipeline_permissions.js passes; manifest check ok at b9c2080; wrapper suite only the known sandbox failures.
Left for U7 (docs): the advisor text in the gentle-orchestrator prompt and check-runtime-agents.cjs:~2083 if it is prompt text.

Threat model (D41). In scope: a permission grant or deny is lost or widened; an active agent can dispatch a name that the deleted advisor checks used to refuse, with real effect; a verifier check that protects a live boundary is removed instead of narrowed; the guard pattern removal makes a real read-only agent be treated as a writer, or a writer as read-only; config that no longer parses or names a missing agent or model; a gentle-ai-verify* or odd-apply change that belongs to U6. Out of scope: a hostile same-user process, kernel escapes, supply-chain attacks. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model or a break of the plan, with the scenario and path:line. A test-proof gap is NON-BLOCKING.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
