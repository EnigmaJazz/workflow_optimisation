Q188 U1 diff review (Codex Tier 4, round 2 of 2, last round, D43). Do not run tests. Do not change any file.

Repository: this worktree, branch feat/q188-pace-route. Candidate: `git diff d63780a..f1ad3a2` (df69ff9 plus fix f1ad3a2, scripts/usage_ledger.py, scripts/usage-ledger.thresholds.json, tests/test_usage_ledger.py). Read CLAUDE.md first.
Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q188-plan.md (r4). Precedence: "Owner decision O1" > "r4 changes" > "r3 changes" > "r2 changes" > Design. U1 row and Design section A.

Tier 2 accepted three implementer readings; weigh them, report only a real failure:
1. Measured burn overrides pace only toward caution (high burn stops expiry; flat burn never hides an over-pace pool). Reason: r2 A2 and r3 B1 win over the Design text.
2. A fresh sample whose reset has passed gives pace unknown (rest), not 0.
3. Window hours are a code constant; only min_elapsed_hours is config.

Threat model (D41). In scope: routing sends work to a pool that is over pace or near its limit; a bad sample (expired, missing resets_at, mixed members) makes a pool look safe; codex or an illegal pool is chosen for implement; config load or the existing plan/question routes break. Out of scope: a hostile same-user process, tampered ledger data, enterprise adversaries. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model or a break of the plan, with the scenario and path:line. A test-proof gap is NON-BLOCKING.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.

Round 2 scope: check that your round-1 blockers (msg_95def1ce096c: state-1 pool ranked as expiring; projection changed without a new sample) are closed by f1ad3a2, and that the fix adds no new blocker.
