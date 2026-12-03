# Q184 S3a fix cycle 1 (Tier 2, 03/12/26)

Worktree `~/ai-workspace/worktrees/workflow_optimisation/q184-s3`. Tier 2 applied result `a9df38ba` to the worktree; it is uncommitted. Start the fix from that state. Codex reviewed the diff: CHANGES REQUIRED (msg_531edd052346). Use the same `pm-odd` and the same `gentle-ai-worker` (the S3a writer) for this fix cycle. Fold in any post-code advice findings that are now in progress. Keep the change uncommitted.

## Codex findings (verbatim) — fix each one

- HIGH verify/62-section-11-summary.sh:9 and verify/10-env.sh:33–41,65–68 — use the verified V2 opencode.json and V2-root cli.json, not the legacy paths; keep the three-argument writer and verifier hash
- HIGH verify/10-env.sh:59 — resolve the default from the host home, not sandbox HOME; the V2 launcher sets HOME to the read-only overlay and exports the original home as OPENCODE_V2_RELAY_HOME; the plugin inherits that environment at workflow-health-check.ts:139–143
- HIGH tests/test_prune_aft_temp.py:120 — prove a real, otherwise eligible V2 package survives --apply with a valid approval; the current test has no package and no approval
- HIGH tests/test_cli_config_mirror.py:137–169 — drive the real environment and summary, then call configured_plugins and validate_approval for present and absent cli.json; change config bytes without changing references and assert refusal; use separate legacy, V2, and sandbox-home fixtures
- MEDIUM prune-opencode-plugin-cache.py:338–341 and tests/test_cli_config_mirror.py:67–79 — reject .service.d and the specified nested service case, and add a newline-terminated multiline positive control
- MEDIUM odd/tasks/q184-s3-v1-retirement.md:18,51,78 and ROUTER-LOG.md:68 — record isolated TUI-only byte identity separately from the full-candidate plugin-only delta, and update the tracker to describe the actual deletion gate.

"Tier 2 must fix these findings and regenerate the manifest and pin."

## After the fix

1. `python3 scripts/verifier_manifest.py update`, then `check`.
2. `python3 -m unittest discover -s tests` and `HOME="$(mktemp -d)" bun test tests/routing-guard`.
3. Print the report on screen: files changed, authored line delta of the fix, test results, post-code advice result and session ids. Then stop.

**Threat model (D41):** in scope: accidental breakage of the live V2 stack, loss of the V2 rollback point, verifier anchor breakage. Out of scope: hostile actors, compromised account, multi-user, symlink-alias edge cases.
