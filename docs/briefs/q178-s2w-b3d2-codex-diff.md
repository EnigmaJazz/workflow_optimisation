# Codex diff review: Q178 S2w B3d-2 (direct route, D40)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none.

Threat model (D41): IN SCOPE - mistakes, stale or leftover state, symlinks and unexpected file types,
honest error reporting (every message names what landed). OUT OF SCOPE - a hostile process running as the
owner during the run, compromised account, multi-user attackers. Findings beyond it go under OUT_OF_SCOPE,
one line each, never blocking.

Review the UNCOMMITTED diff in ~/ai-workspace/worktrees/workflow_optimisation/q178-s2w against HEAD 0cb7edd:
`git diff 0cb7edd -- scripts/derive-v2-config.py tests/test_derive_v2_config.py` (19 lines). Do not run tests
(Tier 2 host: 1474 OK, skipped 1; manifest ok; the new test errors on 0cb7edd). Do not edit.

Change: `_linked_ancestor` treated every OSError on the path or a parent as "no symlink" and continued.
Now only FileNotFoundError/NotADirectoryError mean absent; any other OSError raises DeriveError naming
the path. Callers in planning/preflight now stop the run instead of returning a reason. Callers that can run
after an earlier file landed (`_publish_file` via refuse_unsafe_destination, the directory re-check near the
write) are wrapped by the B3d-1 main-mode `with_landed`, which strips "nothing was published" and names landed
paths; confirm that holds, and that no reviewer-mode caller can raise after a landed rename with a false
"nothing was published".

Scope is deliberately this one fix (owner trimmed B3d-2 under D41/YAGNI). Output: APPROVE or CHANGES
REQUIRED (in-scope only, severity + file:line), OUT_OF_SCOPE list, short SECURITY section.
