# Q90-D1 U1 fix and U2 skills: Codex review of the diff

Review the committed, unmerged diff `git diff 660ffaaf..74434245` in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q90-d1-lean` (branch `feat/q90-d1-lean`).
Read the files with `git show 74434245:<path>`. A later unit changes the working tree during the review.
A Claude Code subagent wrote this diff (owner rule, 21/12/26). There is no Tier 5 report.

Source, in the tracker worktree `~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec`:
`docs/briefs/q90-d1-u2-spec.md` (S1 to S8) and `docs/briefs/q90-d1-lean-plan.md` (r2 changes). Two more criteria:

- F1: your U1 finding is closed. `check-q182-v2.cjs` refuses each orchestrator prompt that the sweep cannot read (`24a4ab98`).
- F2: `74434245` changes the spec text in two places, by Tier 2 decision. The gate stub says "Before you apply them", has a reload
  sentence and a safe default. The skill says that the risk tier never removes the lean verifier pass.

Risk class: high (shared prompt contract; consent and review rules)
Threat model: in scope: a rule or consent boundary lost or weaker in the move, a procedure done from memory because its skill did
not load, a verifier check that no longer reads the moved text; out of scope: hostile local users, a compromised model, enterprise
threats.

Look closely at these points:

- Compare the removed prompt text with the two skills, the kept stubs and `odd-and-review.md`. Name each lost or weaker rule.
- Find a contradiction between the stubs, the skills, the Advisory Lifecycle and the Tier 5 contract.
- The ledger rows U2-1 to U2-21 must agree with the diff.

Evidence:

- RED: U1 fix, 5 subtest failures. U2, 24 tests: 11 failures and 18 errors. Follow-up, 25 tests: 3 failures.
- GREEN: 13 focused modules, 639 tests OK at `74434245`. A wider set of 57 modules, 1,368 tests OK at `de6aac2a`.
- Tier 2 compared the old prompt line by line with the new prompt and the skills at `de6aac2a`. Only the "RDD on" bullet, the
  removed heading, the PM bullet and the `ce:review` bullet had no verbatim copy. The spec changes these four.
- `verifier_manifest.py check`: ok. Derive dry run: ok, and the two skills are byte-equal in the output. Prompt: 63,933 characters.
- Known failures: none in these modules. There is no build step.
- Not done: the full suite (one run, on the final candidate), the verifier on the live V2, and a live skill load. U4 does these.

Do not edit, commit, run tests or build. Return a verdict for each `S#` and `F#`, then `PASS` or `FLAWS_FOUND`, findings with
`file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
