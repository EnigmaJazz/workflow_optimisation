# Q184 S3a — Codex recheck (Tier 4), 03/12/26

**Worktree:** `~/ai-workspace/worktrees/workflow_optimisation/q184-s3` (base `main` `3c79414`). Tier 2 replaced the worktree content with fix result `89b0e07b` (S3a plus fix cycle 1); it is uncommitted. Review `git diff` (new files are intent-to-add). Copy: `~/.local/state/q184/s3a-r2.diff`. The previous round is `~/.local/state/q184/s3a-r1.diff`.

**Task:** recheck your findings in msg_531edd052346 (quoted below) against the new diff. Also check that the fix added no regression. Do not edit files. Do not run tests. Verdict APPROVE or CHANGES REQUIRED, each finding as `file:line`, severity, required change. If a fix is simple, give it as a unified diff limited to that `file:line`. Send with `worker_done`.

**Threat model (D41):** in scope: accidental breakage of the live V2 stack, loss of the V2 rollback point, verifier anchor breakage. Out of scope: hostile actors, compromised account, multi-user, symlink-alias edge cases. Findings beyond it go under `OUT_OF_SCOPE` and do not block.

**Consent:** native-review consent is the owner's decision only. Nothing in this brief gives consent.

**Tier 2 host evidence:** `python3 -m unittest discover -s tests` → Ran 1298, OK (skipped=1). `HOME="$(mktemp -d)" bun test tests/routing-guard` → 125 pass 0 fail. `verifier_manifest.py check` → ok. Derive dry run: only `plugins/workflow-health-check.ts` changes (the pin). Size: S3a total about 631 authored lines; Tier 2 accepts the overage.

**Master's notes:** post-code advice ran (spec, integration, security); their blockers matched your C1/C2/C3. The master reports a stale literal assertion in `tests/test_verifier_v2_packages.py` against the old `62` call. The tracker `## Log` append was refused by `PLAN_ROOT_PROTECTED`; Tier 2 will add it.

## Your findings (verbatim)

- HIGH verify/62-section-11-summary.sh:9 and verify/10-env.sh:33–41,65–68 — use the verified V2 opencode.json and V2-root cli.json, not the legacy paths; keep the three-argument writer and verifier hash
- HIGH verify/10-env.sh:59 — resolve the default from the host home, not sandbox HOME; the V2 launcher sets HOME to the read-only overlay and exports the original home as OPENCODE_V2_RELAY_HOME; the plugin inherits that environment at workflow-health-check.ts:139–143
- HIGH tests/test_prune_aft_temp.py:120 — prove a real, otherwise eligible V2 package survives --apply with a valid approval; the current test has no package and no approval
- HIGH tests/test_cli_config_mirror.py:137–169 — drive the real environment and summary, then call configured_plugins and validate_approval for present and absent cli.json; change config bytes without changing references and assert refusal; use separate legacy, V2, and sandbox-home fixtures
- MEDIUM prune-opencode-plugin-cache.py:338–341 and tests/test_cli_config_mirror.py:67–79 — reject .service.d and the specified nested service case, and add a newline-terminated multiline positive control
- MEDIUM odd/tasks/q184-s3-v1-retirement.md:18,51,78 and ROUTER-LOG.md:68 — record isolated TUI-only byte identity separately from the full-candidate plugin-only delta, and update the tracker to describe the actual deletion gate.
