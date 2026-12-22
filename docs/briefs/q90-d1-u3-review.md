# Q90-D1 U2 fixes and U3 (duplicates removed): Codex review of the diff

Review the committed, unmerged diff `git diff 74434245..a0ed376e` in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q90-d1-lean` (branch `feat/q90-d1-lean`). There are five commits:
`dbcb6192` (your U2 findings), `12c78bc4` (U3a), `c4b57a35` (U3b), `a1dc72b5` (U3 correction) and `a0ed376e` (U3c).
A Claude Code subagent wrote this diff (owner rule, 21/12/26). There is no Tier 5 report.

Source, in the tracker worktree `~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec`:
`docs/briefs/q90-d1-u3-spec.md`, `docs/briefs/q90-d1-u3c-spec.md` and `docs/briefs/q90-d1-lean-plan.md` (r2 changes).
Acceptance criteria:

- F1: your U2 findings are closed in `dbcb6192`. Normalisation occurs before functional verification. After START, the authorised
  native correction is permitted. The U2 ledger rows are correct.
- F2: Tier 2 rejected your U2 finding about the live `odd-and-review.md`. `verify/50` runs a derive dry run, which compares the
  V2 config with the source, and the deploy step updates the live copy.
- S1: each rule in the old prompt (`74434245`) has an equivalent in the new prompt, a skill, or a ledger row with a reason.
- S2: no consent, review, permission, stop or delegation rule is weaker.
- S3: no two kept rules conflict, in the prompt, the two skills, `odd-and-review.md` and the Tier 5 contract.
- S4: each moved verifier check and test pin still protects its rule. No check lost its target.
- S5: `assembled.md` equals the assembler output and has 48,000 characters maximum. The manifest and the digest agree.
- S6: the ledger tables (U3 and U3c) agree with the diff.

Risk class: high (shared prompt contract; consent and review rules)
Threat model: in scope: a rule lost or weaker after the shorter wording, a duplicate rule that now has two meanings, a verifier
check that no longer has a target; out of scope: hostile local users, a compromised model, enterprise threats.

Decisions that Tier 2 made; report one only if it breaks S2 or S3:

- The new text stops when no delegation mechanism is available. The old text also permitted a degradation path.
- The writer-dispatch sentence is shorter in the prompt than in `WORKFLOW.md`. Both keep "no coordinator seat".
- U3c C15 removed the bullet "Run a provider-issued lifecycle command only through the exact provider-returned fixed tool …". Check
  that the Read-only Boundary, the Verification Gate and the Tier 5 step 3 keep the full rule.
- The live orchestrator cannot read `WORKFLOW.md` (Q199). Do not accept that file as the only location of a rule.

Evidence:

- RED: fix commit, 1 failure of 25. U3a, 13 failures. U3b, 6 failures. U3c, 18 failures, then 3 for C14, C15 and the size.
- GREEN at `a0ed376e`: 18 main modules and related modules, 683 tests OK. Other modules that read changed files, 279 tests OK,
  1 skipped. `bun tests/test_review_pipeline_permissions.js`: passed.
- `verifier_manifest.py check`: ok. Derive dry run: ok. Prompt: 47,850 characters (77,124 at the start of Q90-D1).
- Known failures: none in these modules. There is no build step.
- Not done: the full suite (one run, on the final candidate), the verifier on the live V2, and a live skill load. U4 does these.

Do not edit, commit, run tests or build. Return a verdict for each `F#` and `S#`, then `PASS` or `FLAWS_FOUND`, findings with
`file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
