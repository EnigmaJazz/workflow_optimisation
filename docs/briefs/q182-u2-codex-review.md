Q182 U2 diff review (Codex Tier 4, round 1 of at most 2, D43). Do not run tests. Do not change any file.

Repository: this worktree, branch feat/q182-lean-default. Candidate: `git diff 86602b0..2364036` (commits 72e8750 U2-1, d921476 U2-2, a0e8eae U2-3, 2364036 U2-4). U1a is approved. U1b has an open fix in progress; do not review U1b. Read CLAUDE.md first.
Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q182-plan.md (r4: "Target flow", U2 row, r3 B3, r4 changes, "Implementation notes").

U2 is the last unit before Deploy 1 (owner merges, derive --apply, restart; then one real lean unit as a smoke test). After Deploy 1 the live orchestrator prompt sends work to gentle-ai-worker (frontend-apply for frontend work) directly and dispatches gentle-ai-verify-lean. The PM, planner, advisor and old verifier seats still exist in config until U3-U6, but no prompt or route skill may send work to them. workflow-systematic and pm-handoff are not retired in U2 (pm-systematic still needs them).

Implementer notes to weigh: two fragments that check-runtime-agents.cjs pins (v3Required "#### Secure Advisory Lifecycle (MANDATORY)", technicalLeadContractRequired advisor/deliberation sentence) were kept in the prompt with lean meaning (U2-3); the host_plan_write relay sentence stays (pinned); anchor id workflow.pm-brief-readback keeps its name; WORKFLOW.md PM, planner and advice sections are marked legacy until U3-U5.

Threat model (D41). In scope: a writer change lands without the checks that stay (Tier 2 host suite, gentle-ai-verify-lean, Codex diff review, owner commit); host mutation outside the sandbox (broker gates do not change and still apply to a writer that the orchestrator dispatches); a removed name still referenced breaks load, dispatch, derive or the verifier; native review and consent do not change. Out of scope: a hostile same-user process, enterprise adversaries, prompt injection beyond the sandbox boundary. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model or a break of the plan: after Deploy 1 the orchestrator or a route skill sends work to a PM, planner, advisor or old verifier seat, or skips gentle-ai-verify-lean; a prompt or skill text contradicts the native review or consent rule; config load, derive or the verifier breaks; a pinned digest is stale. Give the scenario with path:line. A test-proof gap is NON-BLOCKING.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
