# Q90-D1 U1 orchestrator prompt include: Codex review of the diff

Review the committed, unmerged diff `git diff 5ac6896c..660ffaaf` in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q90-d1-lean` (branch `feat/q90-d1-lean`).
Read the files with `git show 660ffaaf:<path>`. A later unit can change the working tree during the review.
A Claude Code subagent wrote this diff (owner rule, 21/12/26). There is no Tier 5 report.

Source: `docs/briefs/q90-d1-lean-plan.md` in the tracker worktree
`~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec`. Read U1 and the r2 changes. Acceptance criteria:

- S1: `assembled.md` equals the assembler output. The prompt text does not change from `5ac6896c`.
- S2: the config holds exactly `{file:./prompts/gentle-orchestrator/assembled.md}`. No other config value changes.
- S3: the static verifier and `check-runtime-agents.cjs` fail on an inline prompt, a different target, and a missing, empty
  or stale file.
- S4: the V2 branch of `verify/59-section-8-9-config-runtime.sh` compares the prompt that V2 resolved with the source.
- S5: `derive-v2-config.py` refuses an empty include. `install-multi-tier-v2.sh` searches `assembled.md`.
- S6: no content check or absence check reads the include string in place of the prompt text and then passes.
- S7: the manifest and the health-check pin agree with the changed files.

Risk class: high (shared prompt contract; consent and review rules)
Threat model: in scope: a missing or empty include that gives an empty prompt without a warning, a source and live
mismatch, a check that passes with no prompt text; out of scope: a hostile process with the owner's user ID, symlink and
path-escape attacks on the owner's own config tree, enterprise threats.

Evidence (Tier 2 ran these checks on 22/12/26):

- RED: the new tests with the `5ac6896c` source, 4 modules, 496 tests: 35 failures and 6 errors.
- GREEN: the changed Python test modules, 579 tests OK.
- The old inline prompt and `assembled.md` are equal: 77,124 characters. The other config values are equal.
- `python3 scripts/verifier_manifest.py check`: ok. A derive dry run to a temporary folder: ok, 54 sandbox tools.
- Known failures: none in these modules. There is no build step.
- Not done: the full suite (it runs one time, on the final candidate of all units), the verifier on the live V2, and the
  empty and missing include probe on the installed V2 2.5.1. The U0 probe used 2.2.5. U4 does these live checks.

Do not edit, commit, run tests or build. Return a verdict for each `S#`, then `PASS` or `FLAWS_FOUND`, findings with
`file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
