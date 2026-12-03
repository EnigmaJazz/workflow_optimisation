# Q184 S3 — revise the plan (Tier 2, 03/12/26) — PLAN ONLY

Worktree `~/ai-workspace/worktrees/workflow_optimisation/q184-s3`. Do not edit files. Print the revised plan on screen when done; Tier 2 reads it there. Codex rechecks it.

**Tier 2 decisions on your open items:** (a) split accepted: S3a and S3b. (b) `use-grep-tool`: the owner decides; plan both options as a short conditional row, keep it out of the line count. (c) V2-layout plugin pruning: a separate queue item, not in S3.

**Codex plan review: CHANGES REQUIRED (msg_24f21e89a671). Verbatim findings — address each one in the revised plan:**

- HIGH scripts/claude-overlay-check.py:136–141 — pass explicit ~/.claude roots to status and reapply; preserve overlay tests; update current changeset command examples at docs/PLAN.md:177–179
- HIGH verify/62-section-11-summary.sh:9; prune-opencode-plugin-cache.py:78–84; systemd/opencode-cache-prune.path:15 — pass CACHE_PRUNE_APPROVAL, V2 config root and VERIFY_ENTRY_PATH to the writer; align the reader and watcher with the writer's -main path; test that the real writer's approval passes the real reader and changed config fails
- HIGH prune-opencode-plugin-cache.py:334–376 — match exact cgroup components and move the strict config-root check to secure-opencode-v2.service; test exact acceptance, near-match and V1 refusal, same-cache wrong config refusal, and foreign-cache skip
- MEDIUM tests/test_verifier_v2_packages.py:328,382–384; tests/test_verifier_v2_mode.py:416,448,466,480; tests/test_cli_config_mirror.py:45,69–88; tests/test_verifier_v2_sections.py:118 — update all removed-variable consumers, V2 plugin fixtures and the summary stub; make the stub assert all three arguments
- MEDIUM scripts/derive-v2-config.py:40,472–474; scripts/verifier_manifest.py:55 — require no delta for a tui.json-only control; expect the new health-plugin digest in full S3a and the edited skill in S3b; verify the manifest and matching owner deploy
- MEDIUM docs/upgrades/opencode-v2-operations.md:93,292; docs/github-read-only-mcp.md:13,22,27; verify-workflow.sh:2–18 — fix the missed pin source and stale active commands; retain the older rollback verifier path exception and the GitHub credential path; use V2 unit, -main verifier and authenticated V2 checks; mark the old upgrade runbook historical.

"Revise and recount both slices against 400 authored lines; S3a's rows total about 298 before omissions."

If S3a goes over 400 after the revision, split it again (for example S3a-1 prune and approval chain, S3a-2 the rest) and say so.

**Threat model (D41):** in scope: accidental breakage of the live V2 stack, loss of the V2 rollback point, verifier anchor breakage. Out of scope: hostile actors, compromised account, multi-user, symlink-alias edge cases. Risk: medium. Route: lean.
