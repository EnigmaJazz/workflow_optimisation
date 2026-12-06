# R3 U4 fix 1: Codex diff review r1 findings

Repository: workflow repo. Change ID: r3-u4-fix1.
Worktree: /home/james/ai-workspace/worktrees/workflow_optimisation/tier3-impl-r3-u2
Branch: feat/r3-u2-engram-config. Base commit: 7312aa5. Read CLAUDE.md in the worktree first.

Codex reviewed U2 to U4 and returned CHANGES REQUIRED. Its blockers, verbatim:
"verify/checkers/check-runtime-agents.cjs:2287 misses a second engram* server without Engram in its command; verify/checkers/check-runtime-agents.cjs:2327 trusts reader alias names without checking derivation; verify/checkers/check-runtime-agents.cjs:2373 accepts missing effective runtime denies; verify/checkers/check-runtime-agents.cjs:2249 omits session writes such as engram_mem_session_end."

## Fix spec (change only the Engram predicates and their tests)

1. Second server: fail `ENGRAM_MCP_INVALID` for any MCP server other than `engram` whose name matches `/engram/i` or whose command names engram (keep the command check).
2. Reader aliases: accept `<reader>-astra` as a reader only when the alias's Engram-related `tools` and `permission` entries (every key matching `/^(engram_|mem_)/`) equal those of its base reader exactly. Otherwise treat it as a non-reader. Apply the same rule to runtime (`debug agents`) aliases.
3. Runtime denies: for every runtime non-reader, require the effective action of each of the three read tools and each write probe to be exactly `deny`. A missing or unknown action fails `ENGRAM_READER_SET_INVALID`.
4. Write tools: a write is any `engram_mem_*` or `mem_*` name that is not one of the three read tools. Probe at least: `engram_mem_save`, `engram_mem_update`, `engram_mem_delete`, `engram_mem_session_start`, `engram_mem_session_end`, `engram_mem_session_summary`, `engram_mem_session_finalize`, `engram_mem_save_prompt`, `engram_mem_capture_passive`, `engram_mem_judge`, `engram_mem_judge_many`, `engram_mem_compare`, `engram_mem_pin`, `engram_mem_unpin`, `engram_mem_consolidate`, `engram_mem_review`, `mem_save`. Also fail for any config key matching `/^(engram_)?mem_/` that is not a read tool and is allowed by last match.
5. Tests in `tests/test_engram_verifier.py`, one failing mutation per finding: a server named `engram-copy` with an unrelated command; a `gentle-ai-worker-astra` or a fake `explore-astra` with an extra Engram allow its base does not have; a runtime non-reader with no Engram rule at all (missing deny); `engram_mem_session_end: allow` on `gentle-orchestrator`. Keep the existing good-config pass test.

Do not edit `verify-workflow.sh` or `global-config/plugins/workflow-health-check.ts`; Tier 2 updates the manifest and pin.

## Checks

Run the host suite in the pinned wrapper. Baseline: 21 failures and 4 errors (`test_opencode_v2_db_swap`, `test_codegraph_ensure`); manifest tests may also fail until Tier 2 updates the pin; name them. Do not commit; Tier 2 commits.
