# Read-only check: instructions that depend on the removed routing guard

Repository: this worktree, detached at `main` (`c0a13352`). This is read-only work. Do not change, create, commit or stage files. Do not start a writer, a review or an ODD tracker.

Background: the plugin `systematic-routing-guard.ts` was removed on 23/12/26. It kept workflow keys, stage markers and tiny-fix permits, and it refused some generic dispatches. The sandbox plugin `00-routing-guard.ts` is a different plugin and stays.

Questions:
1. Which instructions in `WORKFLOW.md`, `global-config/AGENTS.md`, `global-config/skills/` and `global-config/prompts/` still tell an agent to depend on those keys, markers or permits? Give the path and line for each.
2. Does each instruction still work without the plugin?
3. Which section now holds the tiny-fix limits, and do the skills point to it?

Send the result to the Run with `worker_done`. Then stop.

Risk: low (read-only). Threat model: in scope: a stale instruction to an agent. Out of scope: hostile actors.
