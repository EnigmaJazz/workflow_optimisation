# Q90-D1 U3 fixes: Codex recheck

Recheck your U3 findings (Orca seq 2219). Review only `git diff a0ed376e..e013c686` in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q90-d1-lean` and the text that it touches.
Spec: `docs/briefs/q90-d1-u3-fix-spec.md` in the tracker worktree
`~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec`. A Claude Code subagent wrote the fix.

- R1: the prompt requires the exact fixed tool that the provider returns, or the specifically authorized delegated executor. A
  positive test pin and a verifier check protect the rule.
- R2: `orchestrator-native-review/SKILL.md` permits the one authorized native correction with the targeted validator, and does not
  start a new review for it.
- R3: `odd-and-review.md` no longer blocks completion because of the suspended mirror.
- R4: the ledger agrees with the diff. The second size test is gone.
- R5: the fix adds no new conflict and makes no consent, review or permission rule weaker.

Risk class: high (shared prompt contract; consent and review rules)
Threat model: in scope: a rule lost or weaker after the shorter wording, a duplicate rule that now has two meanings, a verifier
check that no longer has a target; out of scope: hostile local users, a compromised model, enterprise threats.

Evidence: RED, 4 failures of 8 tests. GREEN at `e013c686`: 34 affected modules, 964 tests OK, 1 skipped. Manifest check and derive
dry run: ok. Prompt: 47,975 characters. The full suite runs at the same time as this review. U4 does the live V2 checks.

Do not edit, commit, run tests or build. Return a verdict for each `R#`, then `PASS` or `FLAWS_FOUND`, findings with `file:line`
and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
