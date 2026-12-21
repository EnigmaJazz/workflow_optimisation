# Q104 Tier 5 contract in the deployed prompt: Codex recheck

Recheck the five blockers from your review of 470cfabb. Read `git diff 470cfabb..4ef6d49f03b50a772ed1eed65c71b50e339fb768`
in the worktree `~/ai-workspace/worktrees/workflow_optimisation/q104-tier5-prompt` (branch `feat/q104-tier5-prompt`).
Source: `docs/briefs/q104-tier5-prompt-plan.md` in the tracker worktree
`~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec` (S1 to S7).

Risk class: high (a deployed prompt that other tiers use; review-consent text moves)
Threat model: in scope: the master misses a contract step, two copies of a rule differ, or the change loses or weakens a consent or review rule; out of scope: hostile local users, a compromised model, enterprise threats.

| Blocker | Correction |
|---|---|
| Consent scope | `roles/tier-5.md` Purpose: step 3 applies to every native review and every consent prompt, whatever starts the turn. |
| Commit authority | Overlay execution rule and activity table: the fixed host tools are the exception. The master calls `host_git_commit` itself. |
| Staged verification | Step 2: the verifier checks the unapplied stage result, and the D30 test run replaces the host suite. If the verifier cannot read the result, the report says `not run` and Tier 2 decides. The lean summary puts native review before Codex. |
| D40 writer | Step 1 selects step 4 before a writer dispatch. Step 4 then does step 3 on the rebuilt stage. |
| Report without a dispatch | Feedback: without an Orca preamble, the final message is the result report. |

The change also removes two role sentences that the overlay repeats: the route source and "no PM, Planner or advice seat".

Evidence: RED 12 failed subtests in `test_prompts_reconcile_the_contract_with_the_other_rules`, then GREEN. Full suite:
1659 tests OK, 1 skipped. After it, one ROUTER-LOG.md row changed. Manifest check ok. V2 derivation ok. Prompt: 77,380 characters (limit 77,403).

Do not edit, commit, run tests or build. Say for each blocker: closed or open. Report a new finding only when this
correction causes it. Give a verdict for S2 and S3, then `PASS` or `FLAWS_FOUND`, with `file:line` and a SECURITY
section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
