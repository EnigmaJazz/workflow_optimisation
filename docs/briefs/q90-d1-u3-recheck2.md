# Q90-D1 U3 fixes: second Codex recheck

Recheck your open findings R3, R4 and R5 (Orca seq 2222). Review only `git diff e013c686..68ec6d03` in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q90-d1-lean` and the text that it touches. Tier 2 (Claude Code) wrote this fix.

- R3: `odd-and-review.md` has no instruction to write, verify or read back the mirror. The tracker write, the tracker readback and
  the commit condition stay. Only the SUSPENDED note names the mirror, and a test pins this.
- R4: ledger rows U3c-13, U3f-2 and U3f-3 describe the actual changes.
- R5: the two verifier tokens for the `odd-protocol` anchor of this file moved to "The repository file is the durable task list".
  The `WORKFLOW.md` tokens did not change. No rule outside the mirror is weaker.

Risk class: high (shared prompt contract; consent and review rules)
Threat model: in scope: a rule lost or weaker after the shorter wording, a duplicate rule that now has two meanings, a verifier
check that no longer has a target; out of scope: hostile local users, a compromised model, enterprise threats.

Evidence at `68ec6d03`: full suite, 75 modules, 1,728 tests OK, 1 skipped. Manifest check and derive dry run: ok. The prompt did not
change (47,975 characters). U4 does the live V2 checks.

Do not edit, commit, run tests or build. Return a verdict for R3, R4 and R5, then `PASS` or `FLAWS_FOUND`, findings with
`file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
