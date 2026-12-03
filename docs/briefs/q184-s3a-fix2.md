# Q184 S3a fix cycle 2 (Tier 2, 03/12/26)

Worktree `~/ai-workspace/worktrees/workflow_optimisation/q184-s3`. Tier 2 replaced the worktree content with your fix result `89b0e07b`; it is uncommitted. Start from that state. Codex rechecked: CHANGES REQUIRED (msg_d4f7a0314e6f). Use the same `pm-odd` and the same S3a writer. Keep the change uncommitted. This is fix cycle 2 of 2.

## Codex findings (verbatim) — fix each one

"The V2 writer and relay-home correction pass static review; HIGH tests/test_cli_config_mirror.py:196–215 still bypasses real environment resolution; MEDIUM tests/test_verifier_v2_packages.py:385 matches a dead comment at verify/62-section-11-summary.sh:9–12; MEDIUM prune-opencode-plugin-cache.py:338 still accepts the specified nested path with a trailing slash; MEDIUM tests/test_prune_aft_temp.py:179–197 depends on live /proc; MEDIUM odd/tasks/q184-s3-v1-retirement.md:18,51,70,78 still contradicts the candidate despite ROUTER-LOG.md:68 separating the two derive proofs. Source modules 10 and 21 with separate fake host, sandbox, legacy and V2 paths; assert the executed V2 call and remove the dead comment; remove the trailing slash normalization and test the exact negative case; isolate process discovery in the flipped control; update the tracker and regenerate the verifier digests."

## Tier 2 notes

- If `host_sandbox_result_install` refuses because the worktree diverged from the baseline, do not retry. Print the result ref and stop. Tier 2 applies it.
- The tracker `## Log` append: if `PLAN_ROOT_PROTECTED` refuses it, put the log text in your report; Tier 2 adds it.
- After the fix: `python3 scripts/verifier_manifest.py update`, then `check`; `python3 -m unittest discover -s tests`; `HOME="$(mktemp -d)" bun test tests/routing-guard`.
- Print the report on screen: files changed, test results, result ref. Then stop.

**Threat model (D41):** in scope: accidental breakage of the live V2 stack, loss of the V2 rollback point, verifier anchor breakage. Out of scope: hostile actors, compromised account, multi-user, symlink-alias edge cases.
