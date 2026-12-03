# Q184 S3 plan brief (Tier 2, 03/12/26) — PLAN ONLY

**Repository and worktree:** workflow repo, worktree `~/ai-workspace/worktrees/workflow_optimisation/q184-s3`, branch `feat/q184-s3`. Tier 2 made this branch from `main` at `3c79414`.

**Outcome:** remove V1-specific text, defaults and paths from scripts, config and docs. V2 stays the only live stack. Slices S0 to S2 are on `main` (derive, verifier and plugins are V2-only).

**Task now:** write a plan. Do not edit files. Send the plan as the body of `worker_done`. You cannot write to `~/.local/state`. Codex reviews the plan. Tier 2 sends approval before the build starts.

## Scope (from the Q184 inventory of 28/11/26; line numbers can be stale, find them again)

1. `global-config/tui.json`: V1-only (derive skips it). `scripts/plugin_pins.py` reads it. Remove or redirect, and keep `plugin_pins.py` correct for V2.
2. `scripts/changeset.py`: default target `~/.config/opencode`. Change to the V2 config root or require an explicit target. Keep its tests green.
3. `prune-opencode-plugin-cache.py` (V1 references near `:334`, `:376`).
4. `systemd/opencode-cache-prune.service`: runs from the stale checkout `~/ai-workspace/workflow_optimisation`. Point it at `~/ai-workspace/workflow_optimisation-main`. The owner installs the unit.
5. `tests/use-grep-tool/use-grep-tool.test.ts`: loads `~/.config/opencode/plugins`. Rewrite the path for V2, or record why it stays.
6. Operational V1 text: `CLAUDE.md` (`:33`, `:41`, `:53-59`, `:73`, `:100-102`), `WORKFLOW.md` (near `:26`, `:436`), `docs/upgrades/opencode-v2-operations.md` (near `:237`, `:287-312`), `docs/upgrades/gentle-ai-v4.md` (near `:142-146`, `:275-276`), `docs/github-read-only-mcp.md` (`:13`, `:22`), `global-config/skills/workflow-route/references/session-decisions.md` (`:91`).
7. `docs/PLAN.md:35-42` and `:188-203`: keep history; add a dated "V1 retired (Q184)" correction in the file's own convention.
8. Stale verifier models in `WORKFLOW.md` (near `:164`, `:559`): they name `claude-agent/haiku` and `opencode-go/grok-4.7`. Read the live seat from `global-config/opencode.json` and correct the text.
9. History docs: add a one-line "V1 retired 28/11/26" banner to `docs/upgrades/opencode-v2-cutover.md`, `docs/HANDOFF-2026-10-02.md` and dated handoffs that describe V1 as the rollback. Do not rewrite history.
10. `verify-workflow.sh` header comment (`:22`, `:68`, and any other V1 line): protected path. Change the comment only, then run `python3 scripts/verifier_manifest.py update` and `check`. The owner commits it.

**Not in scope:** `derive-v2-config.py` V1 guards (keep), `scripts/opencode-v2-db-swap.sh` and `opencode-v2-preflight.py` comparison lists (keep), `changesets/opencode-v2-units/secure-opencode-v2.service` `Conflicts=` (S4), host cleanup (S4, owner only).

## Plan content required

- Each file, the change, and the authored line estimate. Size cap: 400 authored lines. If the plan is larger, propose a split into S3a (scripts, config, tests) and S3b (docs).
- The tests that prove each script change, with a positive control for each absence check.
- The verification commands: `python3 -m unittest discover -s tests`, `HOME="$(mktemp -d)" bun test tests/routing-guard`, `python3 scripts/verifier_manifest.py check`, derive dry run.

## Route (lean, owner default)

1. You plan. Codex reviews the plan.
2. After approval, hand the plan to one `pm-odd` as a pass-through. It dispatches one `gentle-ai-worker` for the change and all fix cycles.
3. Use `gentle-ai-verify-lean` as the verifier.
4. Advice: pre-code and post-code advice from the `advisor-*` subagents is mandatory for this change.

**Threat model (D41):** in scope: accidental breakage of the live V2 stack (derive, verifier, plugins, scripts), loss of the V2 rollback point, verifier anchor breakage. Out of scope: hostile actors, compromised account, multi-user, symlink-alias edge cases. Risk: medium. Route: lean.
