# Q189 Codex review r2 (round 2 of 2, last round, D43)

Recheck your r1 findings only. Do not run tests. Do not edit files.

r1 (verbatim): "U1 scripts/usage_ledger.py:1381 can rank Sonnet before eligible Gemini or Codex; :1373 permits Codex in advise. Fix both routes, reject advice at scripts/dispatch-worker.sh:69, and remove medium Opus from dispatch:118 and scripts/antigravity-tier3-hook.py:53 before recheck."

Fixes:
1. Workflow worktree /home/james/ai-workspace/worktrees/workflow_optimisation/q189-u1-route, commit 25e4aa0 (diff against cb94892): `plan` ranks eligible `antigravity` and `codex` before any other pool; `advise` accepts only `antigravity-claude` and `claude`. New tests: test_plan_ranks_eligible_gemini_or_codex_before_steady_sonnet, test_antigravity_and_codex_are_refused_in_advise.
2. Tracker /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec, commit 6d095a9 (diff against d2f5d30): advise allowlist is `claude-opus-5-5-high` only, in dispatch and hook; the D42 gate refuses a --plan-draft under ~/orca/advice/ (test_advice_file_is_not_a_plan_draft, with a positive control).

Threat model and blocker bar as in docs/briefs/q189-codex-review.md. Findings outside the threat model go under OUT_OF_SCOPE and do not block.

Output: start the body with "VERDICT: APPROVE" or "VERDICT: CHANGES REQUIRED", then BLOCKERS with file:line, SECURITY, NON-BLOCKING. Send worker_done.
