# Verifier F1: stale gentle-ai state record must not fail the run

Outcome: in verify/51-section-1-gentle-ai.sh, GENTLE_AI_V4_SYNC_VERSION_DRIFT becomes a warning, not a fail.
The installed binary version (`gentle-ai --version`) stays the version that the check enforces (>= 4.0.0). The state record version is information only.
Owner decision 18/12: do not run `gentle-ai sync` (it overwrites user-owned Claude, Antigravity and OpenCode V1 files).
Repository: workflow_optimisation, worktree ~/ai-workspace/worktrees/workflow_optimisation/q193-muse-ember, branch fix/verifier-sync-drift-warn (off main 6bac2db0, already checked out).
Constraints: change only that check and its test (add a test with a fixture state file whose installed_binary_version differs: expect a warning and no fail; positive control: missing state still fails). Then run `python3 scripts/verifier_manifest.py update`. Under 60 authored lines.
Risk class: global-tooling-change, low.
Threat model: in scope: a false verifier failure on the owner's machine. Out of scope: hostile local users.
Commit with host_git_commit on the feature branch. Report with worker_done.
