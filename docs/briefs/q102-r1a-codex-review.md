Q102 R1a diff review (Codex Tier 4, round 1 of 2, D43). Do not run tests. Do not change any file.

Repository: this worktree, branch feat/q102-r1a-stage-review. Candidate: `git diff 97330f4..eaeed8e` (one commit). Read CLAUDE.md first.
Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q102-r1-plan.md (r3; unit R1a, and the "r3 changes" B1-B3). Tier 3 brief: docs/briefs/q102-r1a-tier3-brief.md in the same tracker checkout.
Content: new primary agent `stage-review` (model opencode-go/muse-spark-1.3-contributor, prompt global-config/prompts/stage-review.md). It may read, grep, glob, host_stage_list and host_stage_show (allow); host_stage_approve/reject/apply/reconcile are "ask". All other surfaces deny. Every other agent denies task "stage-review" and host_stage_*. stage-review is in noFallbackAgents. Verifier checker verify/checkers/check-stage-review-v2.cjs and check-runtime-agents.cjs functions with positive controls; section 9 wiring in verify/59. Tier 3 built it; Tier 2 regenerated the verifier pin.
Size: 1225 added lines, of which tests/test_stage_review.py is 567 and the checker 116. Tier 2 accepts the size for one permission unit; do not block on size.
Tier 2 results: host python Ran 1220 OK (skipped=2); guard bun 68 pass; node tests/test_review_pipeline_permissions.js exit 0; manifest check ok; git diff --check clean.

Threat model (D41). In scope: an agent other than `stage-review` calls a decision tool; a decision runs without the owner's prompt; the orchestrator or a writer dispatches `stage-review` as a subagent; the orchestrator's read grant widens to a decision tool; `stage-review` gets a worker, write, shell or mutation tool; a muse request falls back to another model family; a verifier check is vacuous (no positive control) or not executed. Out of scope: a hostile same-user process, compromised credentials, prompt injection through diff content beyond the owner's prompt gate, the broker side (R1b, sandbox repo). Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model or a break of the plan, with the scenario and path:line. A test-proof gap is NON-BLOCKING.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
