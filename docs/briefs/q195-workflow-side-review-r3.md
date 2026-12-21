# Q195 workflow side: Codex review, round 3 (recheck)

Recheck the four round 2 blockers in `git diff 1dfeb6a7..e4fe5036d83562411a105e5e271f22ec88be4df7`, in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q195-codex-review-route`. The criteria S1 to S8 are in
`docs/briefs/q195-workflow-side-review.md` (tracker worktree
`~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec`). Examine only the listed blockers. A new finding blocks only if it
is a severe failure in real use (D43).

Risk class: high
Threat model: in scope: an agent other than `gentle-orchestrator` that can call `host_codex_review`, an `allow` that removes the Tier 2 prompt, a verifier check that does not detect these, role or prompt text that lets the master skip native review or consent, retry a refusal, or read a receipt as a verdict, and contradictions between the prompt, roles, skill and `WORKFLOW.md`. Out of scope: the sandbox broker code, hostile models, same-user changes to live config, enterprise adversaries.

## Round 2 blockers (ctx_7ca22ac22c0f) and the corrections

1. V1 runtime grants: `verify/checkers/check-runtime-agents.cjs` passes each registered runtime agent to `codexReviewGrantFailures`, with a positive control. `verify/59-section-8-9-config-runtime.sh` probes each registered agent.
2. Conflicting order: the `**Order**` rule in `overlay.md` no longer says that the committed sequence ends at risk assessment. A test refuses the old text.
3. Exact-head test record: the prompt and `roles/tier-5.md` step 5 require a broker test record for the head tree. Without it, the master does not call the tool and Tier 2 dispatches the review. The broker writes a tree-bound record only in `collectStageTestEvidence` (`~/agent-sandbox-integration/broker/src/staging-chain.ts:589`).
4. Candidate match: `roles/tier-2.md` step 4 reuses a dispatch only if it is a diff review of the same base and head commits.

## Evidence

- Full suite on this candidate: `python3 -m unittest discover -s tests`: 1632 tests, OK, 1 skipped.
- `python3 scripts/verifier_manifest.py check` passes. `scripts/derive-v2-config.py --out` passes (54 tools).
- Limit: the V1 checker was not run against a live V1 runtime. The installed runtime is V2.

Do not edit, commit, run tests or build. Give a verdict for each blocker and each `S#`, then `PASS` or `FLAWS_FOUND`,
findings with `file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
