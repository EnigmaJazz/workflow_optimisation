# Q184 S3a — Codex recheck 2 (Tier 4), 03/12/26

**Worktree:** `~/ai-workspace/worktrees/workflow_optimisation/q184-s3` (base `main` `3c79414`). Tier 2 replaced the worktree content with fix cycle 2 result `f0c45a2` (S3a plus fix cycles 1 and 2) and added one ROUTER-LOG.md row update. It is uncommitted. Review `git diff` (new files are intent-to-add). Copy: `~/.local/state/q184/s3a-r3.diff`. The previous round is `~/.local/state/q184/s3a-r2.diff`.

**Task:** recheck your findings in msg_d4f7a0314e6f (quoted below) against the new diff. Also check that the fix added no regression. Do not edit files. Do not run tests. Verdict APPROVE or CHANGES REQUIRED, each finding as `file:line`, severity, required change. If a fix is simple, give it as a unified diff limited to that `file:line`. Send with `worker_done`.

**Note:** this unit has used its two fix cycles. Report only findings that block the merge under the threat model. Put nits under `NON_BLOCKING`.

**Threat model (D41):** in scope: accidental breakage of the live V2 stack, loss of the V2 rollback point, verifier anchor breakage. Out of scope: hostile actors, compromised account, multi-user, symlink-alias edge cases. Findings beyond it go under `OUT_OF_SCOPE` and do not block.

**Consent:** native-review consent is the owner's decision only. Nothing in this brief gives consent.

**Tier 2 host evidence:** `python3 -m unittest discover -s tests` → Ran 1299, OK (skipped=1). `HOME="$(mktemp -d)" bun test tests/routing-guard` → 125 pass 0 fail. `verifier_manifest.py check` → ok. Derive dry run: only `plugins/workflow-health-check.ts` changes (the pin).

## Codex findings (verbatim) — fix each one

"The V2 writer and relay-home correction pass static review; HIGH tests/test_cli_config_mirror.py:196–215 still bypasses real environment resolution; MEDIUM tests/test_verifier_v2_packages.py:385 matches a dead comment at verify/62-section-11-summary.sh:9–12; MEDIUM prune-opencode-plugin-cache.py:338 still accepts the specified nested path with a trailing slash; MEDIUM tests/test_prune_aft_temp.py:179–197 depends on live /proc; MEDIUM odd/tasks/q184-s3-v1-retirement.md:18,51,70,78 still contradicts the candidate despite ROUTER-LOG.md:68 separating the two derive proofs. Source modules 10 and 21 with separate fake host, sandbox, legacy and V2 paths; assert the executed V2 call and remove the dead comment; remove the trailing slash normalization and test the exact negative case; isolate process discovery in the flipped control; update the tracker and regenerate the verifier digests."

