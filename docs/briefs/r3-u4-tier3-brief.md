# R3 U4: verifier checks for read-only Engram

Repository: workflow repo. Change ID: r3-u4-engram-verifier.
Worktree: /home/james/ai-workspace/worktrees/workflow_optimisation/tier3-impl-r3-u2
Branch: feat/r3-u2-engram-config. Base commit: 6b372e9 (U3, committed by Tier 2). Read CLAUDE.md in the worktree first.

## Context

U2 added the read-only Engram MCP server `mcp.engram` and permissions; U3 changed the rule text. U4 makes the verifier enforce it on V1 and V2. Today `verify/checkers/check-runtime-agents.cjs:2246` fails `ENGRAM_UNEXPECTEDLY_ENABLED` when `mcp.engram.enabled` is true. V2 does not run `check-runtime-agents.cjs` (`verify/59-section-8-9-config-runtime.sh` skips it); V2 runs `verify/checkers/check-stage-review-v2.cjs`, which extracts shared predicates from `check-runtime-agents.cjs` with `vm`. Use the same pattern.

## Unit spec

1. In `check-runtime-agents.cjs`, replace line 2246 with shared Engram predicate functions (named functions that the V2 runner can extract), then call them on V1. The predicates fail with one stable code each:
   - `ENGRAM_MCP_INVALID`: `mcp.engram` not local or not enabled; command not exactly `["/home/linuxbrew/.linuxbrew/bin/engram","mcp","--tools=mem_search,mem_get_observation,mem_context"]`; `environment.ENGRAM_DATA_DIR` not `/home/james/.engram`; any other MCP server whose command names `engram`.
   - `ENGRAM_CODEMODE_ON` (V2 only): `mcp.engram.codemode` is not `false`.
   - `ENGRAM_GLOBAL_DENY_MISSING`: top-level `tools["engram_*"]` not false, or top-level `permission["engram_*"]` or `permission["mem_*"]` not `deny`.
   - `ENGRAM_READER_SET_INVALID`: an agent other than `gentle-orchestrator`, `explore`, `gentle-ai-explore` (and their `-astra` aliases on V2) allows any `engram_*` or `mem_*` tool by last match; or a reader does not allow all three read tools.
   - `ENGRAM_WRITE_ALLOWED`: any agent allows `engram_mem_save`, `engram_mem_update`, `engram_mem_delete`, `engram_mem_session_start`, `engram_mem_capture_passive`, `engram_mem_judge` or `mem_save` by last match.
   On V2, when the debug-agent directory is given, apply the reader and write checks to the `debug agents` output too, as `check-stage-review-v2.cjs` does.
2. New `verify/checkers/check-engram-v2.cjs` (V2 runner, same usage shape as `check-stage-review-v2.cjs`), wired in `verify/59-section-8-9-config-runtime.sh` next to the stage-review runner, with fail code `ENGRAM_V2_POLICY_CHECK_FAILED`.
3. Tests (new `tests/test_engram_verifier.py`, or the file that tests `check-stage-review-v2.cjs`): run the checker on a good config (passes) and one mutated config per code, each failing with its code. Mutations: `--tools=agent`; `mem_save` added to `--tools`; a second engram server; `codemode: true`; `ENGRAM_DATA_DIR` absent; global `engram_*` deny absent; global `mem_*` deny absent; `"engram_*": "allow"` last on `explore`; `engram_mem_search` allowed on `stage-review`; `engram_mem_save` allowed on `gentle-orchestrator`; `engram_mem_search` absent on `gentle-orchestrator`.
4. Do not edit `verify-workflow.sh`'s manifest or `global-config/plugins/workflow-health-check.ts`. Tier 2 runs `python3 scripts/verifier_manifest.py update` after you finish. Tests that check the manifest will fail until then; name them in your report.

## Checks

Run the host suite in the pinned wrapper. Baseline: 21 failures and 4 errors (`test_opencode_v2_db_swap`, `test_codegraph_ensure`). Report any other failure. Keep the change under about 400 changed lines. Do not commit; Tier 2 commits.
