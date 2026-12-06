Q102 R1a diff review (Codex Tier 4, round 2 of 2, D43, final round). Do not run tests. Do not change any file.

Repository: this worktree, branch feat/q102-r1a-stage-review. Candidate: `git diff eaeed8e..0fde14e` (one Tier 2 fix commit). The round 1 brief, plan and threat model apply unchanged: docs/briefs/q102-r1a-codex-review.md in the tracker checkout. Your round 1 report: msg_7e9da270ddf4.

Fix for B1: stageReviewSurfaceLockdownFailures now checks Task deny for "*", gentle-ai-worker, stage-review, every configured agent name, every runtime agent name, and every named key in the global and stage-review Task maps (config and runtime). New positive control scoped_task_leak (`{"*":"deny","frontend-dev":"allow"}`) and a matching case in tests/test_stage_review.py. Verifier pin regenerated.
Non-blocking item (section 9 reads the source fallback policy): not changed; section 0 detects copy drift.

Tier 2 results: host python Ran 1220 OK (skipped=2); tests.test_stage_review 16 OK; manifest check ok.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model, with the scenario and path:line. Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
