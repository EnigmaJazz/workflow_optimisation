Q183 U1 delta recheck (Codex Tier 4, round 2 of 2, D43, last round). Do not run tests. Do not change any file.

Repository: /home/james/ai-workspace/worktrees/workflow_optimisation/q183-route. Candidate: commit cfa13fd (diff against c9b77d0) only.
Your round 1 (msg_2ded504dc79f) blockers and the Tier 2 fixes:
1. route created or migrated the ledger. Now `connect_read_only()`: an existing ledger opens with sqlite mode=ro and no migrate; a future user_version is refused; a missing ledger or missing quota table reads as an empty in-memory quota table (all unknown, choice none, exit 2).
2. route accepted any pool. Now route_pools allows only opencode, codex and claude; anything else dies with exit 3.
Tier 2 evidence: Route 16 OK; full suite 1359 OK (skipped=2); with the code change reverted, the 2 new tests fail; live route exit 0.

Check only that each fix is correct and breaks nothing. Do not raise findings on code that cfa13fd did not change (no third round).
Threat model and blocker bar: as in round 1 (D41, D43). A test gap is NON-BLOCKING.

Return one line per fix (FIXED or NOT_FIXED with the scenario), then BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
