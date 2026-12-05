Q182 U3 diff review (Codex Tier 4, round 2 of 2, last round, D43). Do not run tests. Do not change any file.

Repository: this worktree, branch feat/q182-u3-remove-pms. Candidate: `git diff 97f50e2..d0249f7` (one commit; the r1 commits da7a68f and 47f6a40 are squashed into it). Read CLAUDE.md first. Your r1 verdict: msg_2e9cc4ebece6 (B1 pin at da7a68f; B2 guard writes .agent and skill-* markers).

Round 2 scope: check that B1 and B2 are closed, and that the fixes add no new blocker. Fix summary: persistLatestMessageAgent, reportedBindingWriteFailures, the skill-<name> marker write and skillMarkerName are removed from global-config/plugins/systematic-routing-guard.ts. The task-result hook now copies only artifact-* child markers to the parent (was artifact-|skill-); review this one-line change. Guard tests: 6 removed (.agent and skill-* and the pm-odd seat test), 2 V2 input tests now assert workflow-odd-secure.key, the synthetic route "workflow-systematic" renamed "workflow-alt".
Tier 2 results: bun guard 68 pass 0 fail; manifest check ok at d0249f7; host python suite Ran 1265 OK (skipped=2), base 97f50e2 Ran 1419 OK (skipped=2), no new failure.

Threat model (D41). In scope: a writer becomes dispatchable from an agent other than gentle-orchestrator (frontend writers also from the frontend lane); a permission grant or deny is lost or widened; a guard or verifier check that protects a live boundary (generic-task block, tracker stage, tiny-fix permit, artifact stage markers, workflow keys) is removed; config that no longer parses. Out of scope: a hostile same-user process, kernel escapes, supply-chain attacks. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model or a break of the plan, with the scenario and path:line. A test-proof gap is NON-BLOCKING. This is the last round: do not raise new findings on code unchanged since r1 as blockers.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
