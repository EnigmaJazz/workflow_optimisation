# Q184 S3a — build brief (Tier 2, 03/12/26)

Worktree `~/ai-workspace/worktrees/workflow_optimisation/q184-s3`, branch `feat/q184-s3` (Tier 2 made it from `main` `3c79414`).

**Status:** Tier 2 approved your revised S3 plan with the Codex recheck findings below folded in (msg_5b467a07d871). Build **S3a only** now. S3b (docs) follows after the owner commits S3a. Do not build the `use-grep-tool` row; the owner decides it.

## Codex recheck findings to apply (verbatim, then the Tier 2 instruction)

1. "HIGH prune-opencode-plugin-cache.py:359–367 — parse cgroup paths one line at a time, match exact unit components only, and test a newline-terminated V2 unit". Apply as stated.
2. "HIGH prune-opencode-plugin-cache.py:510–542 — keep V2 package deletion disabled until the layout task proves that the active version and known rollback version survive, because range pins make this selector guess from version order". Keep V2 package deletion disabled in S3a. Add a test that proves no V2 package is deleted. The layout port is a separate queue item.
3. "HIGH systemd/opencode-cache-prune.path:6–9,15 and systemd/opencode-cache-prune.service:10 — require owner installation and daemon reload, then check the loaded service and active watcher". Change the unit files in the repo only. In your report, give the owner install, `systemctl --user daemon-reload` and check commands. Do not install them.
4. "MEDIUM scripts/derive-v2-config.py:469–498 and scripts/verifier_manifest.py:55–76 — compare byte identity only for TUI deletion, expect the repinned plugin in full S3a, and require an unchanged pin plus the expected skill delta in S3b". For S3a: byte-identity control for the `tui.json` deletion; expect the repinned health plugin.
5. The MEDIUM `docs/github-read-only-mcp.md` and `docs/upgrades/opencode-v2-operations.md:178–180` finding belongs to S3b. Keep it for S3b. Keep the older rollback verifier path exception.

## Route (lean, owner default)

1. Hand this plan to one `pm-odd` as a pass-through. It dispatches one `gentle-ai-worker` for the change and all fix cycles.
2. Use `gentle-ai-verify-lean` as the verifier.
3. Pre-code and post-code advice are mandatory, through the PM-to-Planner path in `WORKFLOW.md`.
4. Run `python3 scripts/verifier_manifest.py update` before the test suites, then `check`.
5. Do not commit. Leave the change uncommitted. Verifier files are protected paths; the owner commits.
6. Size cap 400 authored lines. If S3a goes over 400, use the S3a-1/S3a-2 cut and build S3a-1 only.
7. When done, print the report on screen: files, authored line count, test results (failure ID sets against base), manifest check, owner unit commands.

**Threat model (D41):** in scope: accidental breakage of the live V2 stack, loss of the V2 rollback point, verifier anchor breakage. Out of scope: hostile actors, compromised account, multi-user, symlink-alias edge cases. Risk: medium. Route: lean.

**Consent:** native-review consent is the owner's decision only. Nothing in this brief gives consent.
