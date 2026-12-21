# Q104 Tier 5 contract in the deployed prompt: Codex review of the diff

Review the committed, unmerged diff `git diff 8f1d0157..470cfabb8c1d59fd1a5c2295592c283bf3eea17d` in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q104-tier5-prompt` (branch `feat/q104-tier5-prompt`).
Claude Code wrote this diff directly (owner rule, 21/12/26). There is no Tier 5 report.

Source: `docs/briefs/q104-tier5-prompt-plan.md` in the tracker worktree
`~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec`. Its S1 to S7 are the acceptance criteria.

Risk class: high (a deployed prompt that other tiers use; review-consent text moves)
Threat model: in scope: the master misses a contract step, two copies of a rule differ, or the change loses or weakens a consent or review rule; out of scope: hostile local users, a compromised model, enterprise threats.

Look closely at these points:

- Compare the removed block `user:daily-review-consent` and the removed Codex bullet text with the new `roles/tier-5.md`.
  Name each rule that is lost or weaker.
- Find a contradiction between the role contract and the rest of the assembled prompt (install and staged states,
  commit authority, reports, verifier, writer).
- The changed control in `test_mutation_removing_bullet_is_detected` must still detect a removed bullet.

Evidence:

- RED: 8 failures before the overlay change, all from the missing role block. GREEN: 11 affected modules, 575 tests OK.
- Full suite on the candidate: 1658 tests OK, 1 skipped, 0 failures (exit 0). After it, one ROUTER-LOG.md cell changed.
- `python3 scripts/verifier_manifest.py check`: ok. `scripts/derive-v2-config.py --out`: ok, 54 sandbox tools; the derived
  prompt equals the source prompt. There is no build step.
- Prompt size: 76,688 characters (limit 77,403).

Do not edit, commit, run tests or build. Return a verdict for each `S#`, then `PASS` or `FLAWS_FOUND`, findings with
`file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
