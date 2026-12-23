# Read-only check: instructions that still use the retired OpenCode V1 paths

Repository: this worktree, detached at `main` (`ed6fa173`). This is read-only work. Do not change, create, commit or stage files. Do not start a writer, a review or an ODD tracker.

Background: OpenCode V1 is retired since 28/11/26. V2 reads its config from `~/.local/share/opencode-v2/config/opencode`. The V1 config root was `~/.config/opencode`.

Questions:
1. Which instructions in `WORKFLOW.md`, `CLAUDE.md`, `global-config/AGENTS.md` and `global-config/skills/` still tell an agent to use a file below `~/.config/opencode`? Give the path and line for each.
2. Which of them are wrong now, and which are correct history or a correct source path?
3. What is the correct V2 path for each wrong one?

Send the result to the Run with `worker_done`. Then stop.

Risk: low (read-only). Threat model: in scope: a stale instruction to an agent. Out of scope: hostile actors.
