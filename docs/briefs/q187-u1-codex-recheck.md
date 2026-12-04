Q187 U1 delta recheck (Codex Tier 4, round 2 of 2, D43, last round). Do not run tests. Do not change any file.

Repository: /home/james/ai-workspace/worktrees/workflow_optimisation/q187-use-before-reset. Candidate: HEAD commit only (diff against e0f0aff).
Your round 1 (msg_d816ce855f66) blockers and the Tier 2 fixes (plan text updated to match):
1. Early Claude rollover: `statusline_reset` now adds the smallest shown unit of the countdown (1 m, 1 h or 1 d) to mtime + countdown, so the stored reset is never earlier than the real one. A Q183 rollover from it cannot come early.
2. Burn clamp: burn is now signed; surplus = long_headroom - burn * hours_left, kept in [0, long_headroom]. Your example (80 to 70 used, 20 h left) gives 30, the remaining quota; the plan states this cap.
3. Sparse samples: a known reset with unknown burn keeps hours_left; surplus null, expiring false.
4. Non-blocking taken: a non-object route_tasks dies with exit 3.
Tier 2 evidence: tests.test_usage_ledger 127 OK; full suite OK; with the code change reverted, 5 tests fail.

Check only that each fix is correct and breaks nothing. Do not raise findings on code the delta did not change (no third round).
Threat model and blocker bar: as in round 1 (D41, D43). A test gap is NON-BLOCKING.

Return one line per fix (FIXED or NOT_FIXED with the scenario), then BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
