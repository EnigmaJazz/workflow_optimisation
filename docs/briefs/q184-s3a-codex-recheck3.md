# Q184 S3a — Codex recheck 3 (Tier 4), 03/12/26

**Worktree:** `~/ai-workspace/worktrees/workflow_optimisation/q184-s3` (base `main` `3c79414`), uncommitted. Review `git diff` (new files are intent-to-add). Copy: `~/.local/state/q184/s3a-r4.diff`. The previous round is `~/.local/state/q184/s3a-r3.diff`.

**Task:** recheck only your HIGH finding in msg_f281cc065755 and any regression from the Tier 2 fix below. Do not edit files. Do not run tests. Verdict APPROVE or CHANGES REQUIRED, each finding as `file:line`, severity, required change. Send with `worker_done`.

Your finding (verbatim summary): "HIGH verify/10-env.sh:59 — secure V2 profile grants writes to the old checkout's .atl, not -main/.atl. Because of this, verify/62-section-11-summary.sh:12 makes approval failure fatal. Required: keep the approval write on the host and prove secure V2 verification stays healthy without changing sandbox grants."

**Tier 2 fix (direct route, D40):** the approval path goes back to the granted checkout `~/ai-workspace/workflow_optimisation/.atl/opencode-cache-prune-approval.json`. Base `3c79414` used this directory, and the live approval file is there. Changed: `verify/10-env.sh:59` (relay-home prefix kept), `prune-opencode-plugin-cache.py:91`, `systemd/opencode-cache-prune.path` (now equal to base), `tests/test_cli_config_mirror.py` (canonical path, and a new test that reads `~/agent-sandbox-integration/nono/profile/opencode-v2-secure.json` and asserts the approval directory is in `filesystem.allow`, with a control that `-main/.atl` is not). The prune service still runs the `-main` script on the host; it reads the old-checkout path.

**Threat model (D41):** in scope: accidental breakage of the live V2 stack, loss of the V2 rollback point, verifier anchor breakage. Out of scope: hostile actors, compromised account, multi-user, symlink-alias edge cases. Findings beyond it go under `OUT_OF_SCOPE` and do not block. Put nits under `NON_BLOCKING`.

**Consent:** native-review consent is the owner's decision only. Nothing in this brief gives consent.

**Tier 2 host evidence:** full suite Ran 1300, OK (skipped=1). Routing guard 125 pass 0 fail. `verifier_manifest.py check` ok.
