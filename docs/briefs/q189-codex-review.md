# Q189 Codex review r1 (round 1 of 2, D43)

Review two unapplied commits. Do not run tests. Do not edit files.

1. U1, workflow repo: commit cb94892 on branch feat/q189-u1-route in /home/james/ai-workspace/worktrees/workflow_optimisation/q189-u1-route (base 0fde14e). Files: scripts/usage_ledger.py, scripts/usage-ledger.thresholds.json, tests/test_usage_ledger.py.
2. U2, tracker: commit d2f5d30 on branch Enigmajazz/multi-tier-orchestration-spec in /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec (base: its parent). Files: scripts/dispatch-worker.sh, scripts/antigravity-tier3-hook.py, scripts/release-settled-workers.py, roles/tier-3-advise.md, roles/tier-2.md, tests.

Spec: docs/briefs/q189-plan.md (plan r2) in the tracker. Owner decision (verbatim): "1 as long as we keep use of gemini models for independent plan where appropriate".

Summary: a new route pool `antigravity-claude` (Antigravity Claude bucket, ledger subscription `antigravity-3p`) for task `plan` (after Gemini and Codex) and new task `advise` (before `claude`). An unused bucket ranks as steady. A new Tier 3 mode `advise` runs Claude Opus on Antigravity for one read-only advice task and writes only ~/orca/advice/<repo>/<cid>.md. Per-mode model allowlists in dispatch and hook.

Threat model (D41): in scope are a Tier 3 worker that writes outside its registered target; a model outside the mode allowlist; Antigravity Claude used for the independent D42 plan when Gemini or Codex is eligible; an advice file that satisfies a D42 --plan-draft; quota exhaustion mid-task. Out of scope: hostile actors, a compromised account, multi-user use. Findings outside the threat model go under OUT_OF_SCOPE and do not block.

Blocker bar (D43): a blocker is a real-use failure inside the threat model or a break of the spec. Everything else is NON-BLOCKING.

Output: VERDICT (APPROVE or CHANGES REQUIRED), BLOCKERS with file:line, SECURITY, NON-BLOCKING, OUT_OF_SCOPE. Keep it short. Then send worker_done with the verdict.
