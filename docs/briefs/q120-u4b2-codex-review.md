Q120 U4b review (Codex Tier 4). Do not run tests. Do not change any file.

Repository: /home/james/ai-workspace/worktrees/workflow_optimisation/q120-u4b-antigravity (branch feat/q120-u4b-antigravity).

This review has two parts.

Part A: U4b-1 recheck (round 2 of 2, D43). Commit b1d0788 (diff against 8c606db), scripts/usage_ledger.py and tests/test_usage_ledger.py.
Spec: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q120-u4b1-antigravity-quota.md.
Round 1 raised these blockers. Tier 2 fixed them in b1d0788:
1. A huge integer remaining_fraction was accepted.
2. Malformed groups or buckets containers caused a crash or a silent pass.
3. Two buckets for the same subscription and window were both stored.
4. A relative agy path was not resolved.
Check only that each fix is correct and that the fix broke nothing. Do not raise new findings on unchanged code (no third round).

Part B: U4b-2 review (round 1 of 2). Commit c7f9cb7 (diff against 09e4ce3): scripts/usage_ledger.py, tests/test_usage_ledger.py, new scripts/usage-ledger.thresholds.json.
Spec: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q120-u4b2-quota-thresholds.md (S# = its numbered requirements 1-5).
Evidence from the implementer: tests.test_usage_ledger and tests.test_usage_ledger_docs 101 OK; full suite 1337 OK (skipped=2); the new tests failed before the change (failures=4, errors=3). A live `check` with the real config printed one line for each pair and exit 2, because opencode-go month is at 97%. That is real data.
Implementer choices to assess: sample ts compared as parsed datetimes (stored formats mix .770Z and Z); the sample query does not filter on source; used_pct printed with {:g}.

Threat model: in scope = a wrong state from stale, missing or malformed quota samples; a bad config; a sync that corrupts other sources. Out of scope = hostile local processes, a hostile agy binary, a compromised account, other local users. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): raise a BLOCKER only for behaviour that is wrong in real use of the ledger, or that breaks the spec. Name the scenario. A test that could pass a wrong implementation is NON-BLOCKING.

Return: Part A, one line per fix (FIXED or NOT_FIXED with the scenario). Part B, a verdict per S# (MET, NOT_MET, NOT_VERIFIABLE), then findings with file:line under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE. End with "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
