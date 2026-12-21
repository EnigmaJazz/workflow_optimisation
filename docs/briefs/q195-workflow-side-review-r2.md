# Q195 workflow side: Codex review, round 2

Review the correction diff `git diff 1d8a0bf2da461af16d66c6fd0ee90161377101bc..1dfeb6a74895dfe4cd59ddbef3a56171bced0e5f` in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q195-codex-review-route`. Check it in the context of the full change from `890e0f3e`.
The criteria S1 to S8 and the sources are in `docs/briefs/q195-workflow-side-review.md` (tracker worktree
`~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec`). They did not change.

Risk class: high
Threat model: in scope: an agent other than `gentle-orchestrator` that can call `host_codex_review`, an `allow` that removes the Tier 2 prompt, a verifier check that does not detect these, role or prompt text that lets the master skip native review or consent, retry a refusal, or read a receipt as a verdict, and contradictions between the prompt, roles, skill and `WORKFLOW.md`. Out of scope: the sandbox broker code, hostile models, same-user changes to live config, enterprise adversaries.

## Round 1 findings and the corrections (ctx_3567dfa418ba)

1. V2 grant check: `verify/checkers/check-engram-v2.cjs` now runs `codexReviewGrantFailures` on the derived config and the runtime agents.
2. Rule order: `verify/checkers/check-runtime-agents.cjs` resolves global rules and then agent rules in order. The last match wins. An unresolved value fails.
3. One review order: the prompt, `WORKFLOW.md` and the `workflow-odd-secure` skill put Codex after native approval. A test reads each text for the old order.
4. Handoff: `roles/tier-5.md` step 5 names the exact commit pair and puts the call before the approved-review acknowledgement. The handback contains the complete receipt.
5. Duplicate dispatch: `roles/tier-2.md` step 4 tells Tier 2 to look for a Codex dispatch before a manual dispatch.
6. Role versions: both roles are now `version: 2`. `tests/test_roles.py` pinned `version: 1` against `roles/README.md`; it now accepts a positive integer.

## Evidence

- Full suite on this candidate: `python3 -m unittest discover -s tests`: 1632 tests, OK, 1 skipped.
- `python3 scripts/verifier_manifest.py check` passes. `scripts/derive-v2-config.py --out` passes. The V2 checker passes on the derived config.

Do not edit, commit, run tests or build. Give a verdict for each round 1 finding and each `S#`, then `PASS` or `FLAWS_FOUND`,
findings with `file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
