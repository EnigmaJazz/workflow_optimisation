# R3 read-only Engram for OpenCode agents (Tier 3, independent plan draft)

Change ID: r3-engram-read. Repository: workflow_optimisation. Base commit: 828946fe61e20e0ea77e885cfd4a0c8e1cd03eae.

Do not edit any file in this checkout. Read with view_file and the read-only search tools.

## The change, as the owner selected it (06/12/26)

OpenCode agents must read the memories that Claude Code, Codex and Antigravity store in Engram. Writes to Engram stay with the Tier 2 coordinator (Claude Code). The owner selected this method: OpenCode runs `engram mcp` with read tools only, and the nono profile gets the grant that this needs.

Facts:
- OpenCode V2 runs under the nono profile `/home/james/agent-sandbox-integration/nono/profile/opencode-v2-secure.json` (sandbox repository; the owner installs profile changes). Launcher: `/home/james/agent-sandbox-integration/scripts/start-secure-opencode-v2`.
- `nono why` on `~/.engram/engram.db` returns DENIED `path_not_granted`. The Engram HTTP server on `127.0.0.1:7437` is not in `network.open_port`; the owner did not select the HTTP path.
- The Engram store is SQLite in WAL mode: `~/.engram/engram.db`, `engram.db-wal`, `engram.db-shm`, lock files. Engram 3.7.2 binary `/home/linuxbrew/.linuxbrew/Cellar/engram/3.7.2/bin/engram` is readable in the profile.
- `engram mcp --tools=<names>` exposes only the named tools. `--tools=mem_search,mem_get_observation,mem_context` lists exactly those three.
- In this checkout: `global-config/opencode.json` (MCP servers, per-agent tool permissions that deny `mem_*` and `engram_*` today, agent prompts with a "USER-OWNED MAGIC CONTEXT ADAPTER" block that forbids `mem_*` tools), `global-config/AGENTS.md`, `WORKFLOW.md` (Engram rule), `verify/checkers/check-runtime-agents.cjs`, `scripts/derive-v2-config.py` (builds the live V2 config from `global-config/`).

Threat model: in scope are an OpenCode agent (prompt-injected or confused) that writes, edits or deletes Engram memories, and an agent that follows a memory as an instruction. Out of scope: hostile code that already runs inside the OpenCode process, other local users, network attackers.

## Task

Write an independent implementation plan:
1. The nono profile change, the smallest grant that works, and its tests with positive and negative controls.
2. The OpenCode MCP configuration and the per-agent tool permissions.
3. The prompt, AGENTS.md and WORKFLOW.md rule changes.
4. The verifier checks, each denial with a positive control.
5. Split the work into commits of at most about 400 changed lines, in order, per repository, with the tests for each.
6. Risks and open decisions.

## Output

Write one Markdown file with write_file at /home/james/orca/plan-drafts/workflow_optimisation/r3-engram-read.md. If a permission prompt appears for that write, wait for it. Maximum 150 lines.

Then send worker_done once, with your model, the draft path and a three-line summary.

Stop if a forbidden command runs or if the hook is absent.
