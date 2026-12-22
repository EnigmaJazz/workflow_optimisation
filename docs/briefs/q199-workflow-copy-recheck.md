# Codex recheck: Q199 WORKFLOW.md copy

Review only. Do not run tests and do not edit files. Worktree diff against `main` 3c521925, tree `efe5cf26`.
Your round 1 found S1 NOT MET: `--source .` was refused, and a linked source directory selected a different recipe.
Fix: `scripts/derive-v2-config.py` `build()` now uses `source_dir.resolve().parent`. Regression test:
`WorkflowCopy.test_the_copy_comes_from_the_real_parent_of_the_source_directory` (two cases; both failed before the fix).
Full suite after the fix: 1739 tests OK (1 skipped).
Threat model: in scope: a master that reads an absent or stale recipe. Out of scope: secrets in the file, a hostile writer in the V2
config root. Put other findings under OUT_OF_SCOPE.

Check only S1 and the changed lines. Include a SECURITY section. End with `VERDICT: PASS` or `VERDICT: FLAWS_FOUND`.
