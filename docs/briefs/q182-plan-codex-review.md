Q182 plan review (Codex Tier 4, round 1 of at most 2, D1 and D43). Do not run tests. Do not change any file.

Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q182-plan.md (r2).
Inputs it folds in: docs/briefs/q182-opus-check.md, docs/briefs/q182-tier3-draft.md, docs/briefs/q182-lean-evidence.md (same folder).
Repository under change: /home/james/ai-workspace/workflow_optimisation-main at main ee7f95a. Read CLAUDE.md there first.

Goal (owner, 05/12/26): the orchestrator dispatches the writer directly; the PM layer, the planner and all advisor seats are removed; gentle-ai-verify-lean is the only verifier. Native review and review consent stay.

Threat model: as stated in the plan. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.
Blocker bar (D43): a BLOCKER only for a plan that (a) breaks config load, dispatch, derive, the verifier or native review at a deploy point, (b) removes a check the threat model keeps (broker gates, host mutation approvals, review consent, global denies), or (c) misses the owner's goal. Name the scenario with path:line. A test-proof gap is NON-BLOCKING.

Check especially: the unit order and the two deploy points; that every verifier check that names a removed agent moves in the same unit; the writer-dispatcher allowlist that replaces the PM-only writer check; surfaces the plan does not list.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, each with the plan section, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
