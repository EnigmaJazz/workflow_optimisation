# Q198: Codex review of the V2 plugin cache prune

Review the committed, unmerged diff `git diff 45d4d545..9d6ba90f65351eae26a470eb2ac8b7fd0b234d9a` in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q198-v2-cache-prune` (branch `fix/q198-v2-cache-prune`).
Claude Code wrote this diff directly (owner rule, 21/12/26).

Outcome (owner request): the weekly cleanup removes old plugin copies from the OpenCode V2 cache without manual
work. It keeps the active copy and one rollback copy.

Cache shape: `~/.local/share/opencode-v2/cache/opencode/npm/<package>@<reference>/<epoch-ms>/node_modules/<package>`.
OpenCode V2 loads the newest numeric directory that has no `<epoch-ms>.rejected` marker. A reference that leaves
the configuration stays on disk. The previous script used V1 paths, or V2 paths with the V2 package pass disabled.
It also needed a config-bound health approval, which each plugin update made invalid. Thus each weekly run skipped.

Risk class: high (the script deletes directories without a prompt)
Threat model: in scope: deletion of the active copy, of a copy that a running OpenCode process uses, of the rollback copy, or of a path outside the exact cache shape; a symlink that redirects a delete; a race between selection and deletion; a silent permanent skip that defeats the outcome. Out of scope: hostile plugins or same-user processes that attack the script, multi-user hosts, enterprise adversaries.

## Acceptance criteria

- S1: with no options, the script uses the V2 config and cache directories and reads `plugins` from `opencode.json` and `cli.json`.
- S2: for each configured package, it keeps the newest loadable copy below each configured reference. If a configured reference has no loadable copy, it deletes nothing for that package.
- S3: it keeps each copy that a running OpenCode process with this cache can have loaded. If it cannot establish this, it skips with exit 0 and a reason.
- S4: it keeps `--keep-rollback` copies of a version different from the active version.
- S5: it deletes old timestamp copies below a configured reference and below a reference that is no longer configured, if they are older than `--minimum-age-days`.
- S6: it deletes only real directories with the exact cache shape and a matching package name. It does not touch packages that are not configured. It selects again before each delete.
- S7: dry-run is the default. The AFT temp file pass does not change behaviour and runs first.
- S8: the service runs the script without an approval. The verifier still writes the approval; the path unit uses it only as a start signal.
- S9: the tests pin S1 to S8. The removed tests covered only removed behaviour.

## Decision to check

The health approval gate was removed from the prune. Reason: it does not protect the active copy, and it caused each
weekly run to skip. State if this removal loses a protection that is in the threat model.

## Evidence

- `python3 -m unittest tests.test_cli_config_mirror tests.test_prune_aft_temp tests.test_prune_v2_cache`: 49 tests OK.
- Full suite on this content: 1614 tests, 11 not OK. The same 11 are not OK on a clean checkout of `45d4d545`
  (`host_codex_review` has no permission rule, and one stale config digest). The Q195 branch fixes them.
- Dry-run on the live V2 cache: 6 copies, about 343 MiB, all stale. No delete has run.

Do not edit, commit, run tests or build. Return a verdict for each `S#`, then `PASS` or `FLAWS_FOUND`, findings with
`file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
