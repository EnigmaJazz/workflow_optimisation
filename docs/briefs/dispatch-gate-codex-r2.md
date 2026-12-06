D42 dispatch gate diff review (Codex Tier 4, round 2 of 2, D43, final round). Do not run tests. Do not change any file.

Repository: this worktree. Candidate: the uncommitted `git diff -- scripts/dispatch-worker.sh tests/test_q186_tier3.py` and the untracked `tests/test_dispatch_draft_gate.py`. The brief, purpose and threat model of round 1 apply unchanged: docs/briefs/dispatch-gate-codex-review.md. Your round 1 report: msg_002cffa95820.

Changes since round 1:
- B1: the gate scan is positional. The argument after a value-taking flag (--spec, --agent, --run, --terminal, --tier3-mode, --task-title, --change-id, --base-commit, --environment, --model, --worktree, --profile, --plan-draft, --routine) is always that flag's value. An unknown flag is treated as boolean, so a value after it is scanned as a flag (over-refusal only).
- B2: flag presence is tracked apart from its value. An empty --routine on an ungated dispatch exits 2; on a gated dispatch it exits 3.
- Non-blocking items: new tests for the B1 case, empty routine, empty draft file, Tier 3 implement refusal, and a successful terminal re-prompt with a routine reason.
- tests/test_q186_tier3.py: implement, opencode2 and terminal dispatches now pass --routine.

Tier 2 results: test_dispatch_draft_gate Ran 13 OK. test_q186_tier3 Ran 104, one failure (test_hook_command_must_name_the_tracker_checkout_not_the_callers), which also fails on HEAD without this change (base failure). bash -n clean.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model, with the scenario and path:line. Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
