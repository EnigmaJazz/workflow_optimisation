Q188 U2 diff review (Codex Tier 4, round 1 of at most 2, D43). Do not run tests. Do not change any file.

Repository: this worktree, branch feat/q188-tier3-impl. Candidate: `git diff fa03fd0..a205056` (6b50b45 U2a hook implement mode; a205056 U2b bwrap test wrapper scripts/tier3-run-tests.sh). Read CLAUDE.md first.
Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q188-plan.md (r4). Precedence: "Owner decision O1" > "r4 changes" > "r3 changes" > "r2 changes" > Design. U2 row and Design section B. Your plan round-2 result: docs/briefs/q188-plan-codex-r2.txt in that checkout.

U3 (dispatch-worker.sh, slot writer, roles) is not in this candidate. Do not report its absence.

Tier 2 accepted these implementer choices; weigh them, report only a real failure:
1. invoke_subagent is denied in implement mode (draft mode keeps tier3_explorer).
2. edit_file and read_file argument keys are assumptions; an unknown key denies. U4 confirms them live.
3. Implement mode keeps the draft read-only git forms (diff, show, log, rev-parse, ls-files); only status changed. Check whether any of these forms can write the index or other files in the linked gitdir; if yes, that is a blocker.
4. Test-only override TIER3_RUN_TESTS_BWRAP (the hook tokenizer does not let the agent set environment variables).
5. When Tier 2 runs the host suite inside the wrapper, nested bwrap tests skip; U3 states this.

Threat model (D41). In scope: an Antigravity implementer writes outside its tier3-impl worktree (symlink, `..`, hard link, `.git/`, agent config, other worktrees, real HOME), commits, pushes, reaches Orca or the network from a test run, or runs derive, restart or a live verifier; a test run under the wrapper changes host files; draft mode behaviour changes. Out of scope: a hostile same-user process outside agy, kernel or bwrap escapes, supply-chain attacks. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model or a break of the plan, with the scenario and path:line. A test-proof gap is NON-BLOCKING.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
