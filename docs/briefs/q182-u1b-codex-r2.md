Q182 U1b fix recheck (Codex Tier 4, round 2 of 2, last round, D43). Do not run tests. Do not change any file.

Repository: this worktree, branch feat/q182-lean-default. Candidate: `git diff 2364036..029bc4f` (commits 32e53a0, 029bc4f). These fix your U1b round-1 blockers (msg_0319c42f15ad): (1) writer checks ignored V2 rule order (last match wins); (2) the V2 verifier skipped the U1b checks. Commits 72e8750..2364036 are U2, under a separate review; ignore them. Read CLAUDE.md first.

The fix: lastTaskRule (last matching exact, "*" or glob rule wins) in writerDispatcherFailures and the two Python tests; NONPROMPT digest keeps key order; new verify/checkers/check-q182-v2.cjs runs the writer allowlist, family pairs and retired-name sweep on the V2 runtime config and fallback file, called from the V2 branch of verify/59 (fail "Q182_V2_POLICY_CHECK_FAILED"); the full V1 checker stays skipped.

Check only that the two round-1 blockers are closed and the fix adds no new real-use failure. Same threat model and blocker bar as round 1. A test-proof gap is NON-BLOCKING. Do not raise new findings on code outside the fix unless it is a real-use failure.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
