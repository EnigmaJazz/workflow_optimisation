Q182 U1a diff review (Codex Tier 4, round 1 of at most 2, D43). Do not run tests. Do not change any file.

Repository: this worktree, branch feat/q182-lean-default. Candidate: `git diff ee7f95a..223b38d` (three commits 700b733, e14de87, 223b38d). Read CLAUDE.md first.
Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q182-plan.md (r4, U1a row and "Implementation notes").

U1a removes from the routing guard: the PM own-route key gate and PM key minting, PM_ONLY_WRITERS, isCoordinator, the orchestrator writer-dispatch warning, the advice stages and advice-record warning, the workflow-systematic stage and its review-stage check. It keeps the generic-task block, workflow keys (TTL, ancestor inheritance), the workflow-odd-secure tracker stage, the tiny-fix permit, and native-review handling. The PM seats still exist until U3; deferred items are listed in the plan notes.

Threat model (D41). In scope: a writer change lands without the checks that stay; host mutation outside the sandbox (broker gates do not change); a removed name still referenced breaks load or dispatch; native review and consent do not change. Out of scope: a hostile same-user process, enterprise adversaries, prompt injection beyond the sandbox boundary. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model or a break of the plan: guard fails to load, a kept block or gate no longer fires, a dispatch that must resolve is refused, native review or consent handling changes. Give the scenario with path:line. A test-proof gap is NON-BLOCKING.

Check especially: that the generic-task block, the tracker stage and the tiny-fix permit behave as before; that no removed symbol is still referenced; that host_review_* calls still need a workflow key.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
