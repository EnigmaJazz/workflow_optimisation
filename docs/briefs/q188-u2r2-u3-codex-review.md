Q188 diff review (Codex Tier 4). Two scopes in one dispatch. Do not run tests. Do not change any file.

Repository: this worktree, branch feat/q188-tier3-impl. Read CLAUDE.md first.
Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q188-plan.md (r4). Precedence: "Owner decision O1" > "r4 changes" > "r3 changes" > "r2 changes" > Design.

Scope A: U2 round 2 of 2, last round (D43). Candidate: `git diff bd58dc2..b2fb626` (53ad316 B1 fix, b2fb626 B2 fix). Check that your U2 round-1 blockers (msg_c117345bfdde, docs/briefs/q188-u2-codex-r1.txt in the tracker checkout) are closed and that the fixes add no new blocker. Tier 2 accepted: a split-index worktree is refused at dispatch (git 2.56.1 updates sharedindex.* mtime on any index read; the agent cannot enable split index because update-index and config writes are denied). The `-c` value is single-quoted because the draft tokenizer does not accept `=`.

Scope B: U3 round 1 of at most 2. Candidate: `git diff a205056..bd58dc2` (dispatch-worker.sh --tier3-mode implement, slot tier3Mode, release-settled-workers.py validation, roles/tier-3-implementer.md, roles/tier-3.md, roles/tier-2.md routing rule and line-27 owner step). Production implement dispatch needs --tier3-impl-live, which Tier 2 passes only after U4 and owner confirmation.

Threat model (D41). In scope: an Antigravity implementer writes outside its tier3-impl worktree, writes a git directory, commits, pushes, reaches Orca or the network from a test run, or runs derive, restart or a live verifier; a test run changes host files; draft mode behaviour changes; implement dispatch starts without the hook, the wrapper or the live flag; a role text lets Tier 2 skip the host suite, Codex review or the owner merge. Out of scope: a hostile same-user process outside agy, kernel or bwrap escapes, supply-chain attacks. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model or a break of the plan, with the scenario and path:line. A test-proof gap is NON-BLOCKING.

Return findings under "Scope A" and "Scope B", each with BLOCKER, NON-BLOCKING, OUT_OF_SCOPE and a "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED" line. Send worker_done with the full report in the body.
