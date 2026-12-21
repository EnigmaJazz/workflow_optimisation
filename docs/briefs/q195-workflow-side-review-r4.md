# Q195 workflow side: Codex review, round 4 (recheck of one blocker)

Recheck round 3 blocker 3 (with S5 and S8) in `git diff e4fe5036..09284ab41c16b337efe857828b17dc318a0fc451`, in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q195-codex-review-route`. The criteria are in `docs/briefs/q195-workflow-side-review.md`
(tracker worktree `~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec`). Examine only this blocker. A new finding
blocks only if it is a severe failure in real use (D43).

Risk class: high
Threat model: in scope: role or prompt text that lets a candidate miss an owed Codex review, lets the master skip native review or consent, retry a refusal, or read a receipt as a verdict, and contradictions between the prompt, roles, skill and `WORKFLOW.md`. Out of scope: the sandbox broker code, hostile models, same-user changes to live config, enterprise adversaries.

Correction: `roles/tier-2.md` step 4, `WORKFLOW.md:57` and the `workflow-odd-secure` skill now say that Tier 2 dispatches Codex when the head
tree has no broker test record. `tests/test_q195_codex_review_route.py` requires this text in each reader.

Evidence: full suite on this candidate: 1632 tests, OK, 1 skipped. `python3 scripts/verifier_manifest.py check` passes.

Do not edit, commit, run tests or build. Give a verdict for blocker 3, S5 and S8, then `PASS` or `FLAWS_FOUND`, with a SECURITY section.
