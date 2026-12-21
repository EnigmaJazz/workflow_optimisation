# Q104 Tier 5 contract in the deployed prompt: Codex recheck 2

Recheck the two findings that your recheck of 4ef6d49f left open. Read `git diff 4ef6d49f..dde729eb7ceaae12646f5f3ea03ed864ce802a51` in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q104-tier5-prompt`.

Risk class: high (a deployed prompt that other tiers use; review-consent text moves)
Threat model: in scope: the master misses a contract step, two copies of a rule differ, or the change loses or weakens a consent or review rule; out of scope: hostile local users, a compromised model, enterprise threats.

1. S3, delegation exceptions (`overlay.md:24,84`): these lines, and line 167, now name the fixed host tools as the exception.
   The host-tool section stays the one list of those tools and their gates.
2. S2, duplicate report prohibition (`overlay.md:254,390`): `roles/tier-5.md` Feedback no longer repeats the prohibition.
   It gives only the route without a dispatch: the final message is the result report.

Evidence: full suite 1659 tests OK, 1 skipped, on this commit. Manifest check ok. V2 derivation ok. Prompt: 77,202 characters (limit 77,403).

Do not edit, commit, run tests or build. Say for each finding: closed or open. Report a new finding only when this
correction causes it. Then give `PASS` or `FLAWS_FOUND` for S1 to S7, with `file:line` and a SECURITY section.
