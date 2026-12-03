# Q184 S3a — Codex diff review (Tier 4), 03/12/26

**Worktree:** `~/ai-workspace/worktrees/workflow_optimisation/q184-s3` (branch `feat/q184-s3`, base `main` `3c79414`). Tier 2 applied the frozen result `a9df38ba` to the worktree; it is uncommitted. Review `git diff` plus the untracked `odd/tasks/q184-s3-v1-retirement.md`. A copy is at `~/.local/state/q184/s3a-r1.diff`.

**Task:** review the diff against the S3a build brief (below) and your recheck findings (msg_5b467a07d871). Do not edit files. Do not run tests. Verdict APPROVE or CHANGES REQUIRED, each finding as `file:line`, severity, required change. If a fix is simple, give it as a unified diff limited to that `file:line`. Send with `worker_done`.

**Threat model (D41):** in scope: accidental breakage of the live V2 stack, loss of the V2 rollback point, verifier anchor breakage. Out of scope: hostile actors, compromised account, multi-user, symlink-alias edge cases. Findings beyond it go under `OUT_OF_SCOPE` and do not block.

**Consent:** native-review consent is the owner's decision only. Nothing in this brief gives consent.

**Tier 2 decisions:** S3a lands as one unit at about 446 authored lines (cap 400; the 104-line tracker is included in that count). Tier 2 accepts the overage instead of a hand-sliced split. `use-grep-tool` is not in S3a (open for the owner).

**Tier 2 host evidence:** `python3 -m unittest discover -s tests` → Ran 1294, OK (skipped=1). `HOME="$(mktemp -d)" bun test tests/routing-guard` → 125 pass 0 fail. `verifier_manifest.py check` → ok. Derive dry run: only `plugins/workflow-health-check.ts` would change (the pin).

**Check in particular:** cgroup parse per line with exact unit components; V2 package deletion stays disabled, with a test; the writer → reader approval round trip with real functions and a changed-config failure; `write_cache_prune_approval` arguments at `verify/62-section-11-summary.sh`; every `TUI_CONFIG_FILE` consumer updated; `changeset.py` with no default root and the explicit `~/.claude` roots in `claude-overlay-check.py`; unit files point at `-main`; manifest and pin regenerated; tests have real positive controls.
## Codex recheck findings to apply (verbatim, then the Tier 2 instruction)

1. "HIGH prune-opencode-plugin-cache.py:359–367 — parse cgroup paths one line at a time, match exact unit components only, and test a newline-terminated V2 unit". Apply as stated.
2. "HIGH prune-opencode-plugin-cache.py:510–542 — keep V2 package deletion disabled until the layout task proves that the active version and known rollback version survive, because range pins make this selector guess from version order". Keep V2 package deletion disabled in S3a. Add a test that proves no V2 package is deleted. The layout port is a separate queue item.
3. "HIGH systemd/opencode-cache-prune.path:6–9,15 and systemd/opencode-cache-prune.service:10 — require owner installation and daemon reload, then check the loaded service and active watcher". Change the unit files in the repo only. In your report, give the owner install, `systemctl --user daemon-reload` and check commands. Do not install them.
4. "MEDIUM scripts/derive-v2-config.py:469–498 and scripts/verifier_manifest.py:55–76 — compare byte identity only for TUI deletion, expect the repinned plugin in full S3a, and require an unchanged pin plus the expected skill delta in S3b". For S3a: byte-identity control for the `tui.json` deletion; expect the repinned health plugin.
5. The MEDIUM `docs/github-read-only-mcp.md` and `docs/upgrades/opencode-v2-operations.md:178–180` finding belongs to S3b. Keep it for S3b. Keep the older rollback verifier path exception.

