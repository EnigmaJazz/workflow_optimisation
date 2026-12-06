# R3 U2: read-only Engram MCP in the OpenCode config

Repository: workflow repo. Change ID: r3-u2-engram-config.
Worktree: /home/james/ai-workspace/worktrees/workflow_optimisation/tier3-impl-r3-u2
Branch: feat/r3-u2-engram-config. Base commit: 828946fe61e20e0ea77e885cfd4a0c8e1cd03eae.
Read CLAUDE.md in the worktree first.

## Context

OpenCode agents must read memories that Claude Code, Codex and Antigravity store in Engram. The owner selected this method: OpenCode runs `engram mcp` with three read tools only. No OpenCode agent writes to Engram. Later units do the prompt text (U3) and the verifier (U4). Do not touch prompts, AGENTS.md, WORKFLOW.md or verify/ in U2.

Facts (tested by Tier 2):
- The V2 server runs with HOME overridden. `ENGRAM_DATA_DIR=/home/james/.engram` makes `engram mcp` read the real store.
- `scripts/derive-v2-config.py` `expose_mcp_directly` sets `codemode: false` on every MCP server that has no `codemode`. Tool names become `engram_<tool>`.
- V2 permission rules take the last match.

## Unit spec

1. `global-config/opencode.json`, `mcp`: add server `engram`:
   - `type`: `local`; `enabled`: true;
   - `command`: `["/home/linuxbrew/.linuxbrew/bin/engram", "mcp", "--tools=mem_search,mem_get_observation,mem_context"]`;
   - `environment`: `{"ENGRAM_DATA_DIR": "/home/james/.engram", "ENGRAM_NO_UPDATE_CHECK": "1"}`. No other variable.
2. Global fail-closed defaults in the same file: top-level `tools["engram_*"] = false`; top-level `permission["engram_*"] = "deny"` and `permission["mem_*"] = "deny"`. Keep any existing equal entry; do not duplicate keys.
3. Reader agents `gentle-orchestrator`, `explore` and `gentle-ai-explore` only:
   - `tools`: `engram_mem_search`, `engram_mem_get_observation`, `engram_mem_context` set to true. Never `engram_*: true`.
   - `permission`: `"engram_*": "deny"` and `"mem_*": "deny"` first, then `"engram_mem_search": "allow"`, `"engram_mem_get_observation": "allow"`, `"engram_mem_context": "allow"`, in that key order. If an agent already has `mem_*` or `engram_*` deny, move it before the allows.
   - Every other agent keeps its current deny. Do not add Engram allows to any other agent.
4. Tests in `tests/test_derive_v2_config.py` (run derive on the real `global-config/` into a temp target, as the existing tests do):
   - the derived `mcp.engram` keeps the command, the two environment values and `codemode: false`;
   - the three reader agents allow exactly the three tools and deny `engram_mem_save`, `engram_mem_update`, `engram_mem_delete` by last match;
   - `stage-review`, `gentle-ai-worker` (or the current writer agent name), every `-astra` alias of a non-reader and every Systematic mirror deny `engram_mem_search`;
   - positive control: a mutated source with `"engram_*": "allow"` last on `explore` makes the write-deny assertion fail.

## Checks

Run the host suite in the pinned wrapper. Report counts. Keep the change under about 400 changed lines. Do not commit; Tier 2 commits.
