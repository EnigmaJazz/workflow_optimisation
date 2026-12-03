# Q185 OpenCode part plan brief (Tier 2, 03/12/26) — PLAN ONLY

**Repository and worktree:** workflow repo, worktree `~/ai-workspace/worktrees/workflow_optimisation/q185-opencode-ste`, branch `feat/q185-opencode-ste`. Tier 2 made this branch from `main` at `3c79414`.

**Outcome:** every OpenCode agent writes in ASD-STE100 Simplified Technical English and reports quietly. Owner rule (29/11/26): "Across all tiers i only need to know when I'm needed and final output." Agents use STE between agents and for owner output. No updates about delegation or answered agent questions until a short end summary.

**Task now:** write a plan. Do not edit files. Send the plan as the body of `worker_done`. You cannot write to `~/.local/state`. Codex reviews the plan. Tier 2 sends approval before the build starts.

## Rule text to carry (reference: the Claude Code and Codex parts are done)

- Write to the owner only when the owner must decide or act, or when work is complete or blocked.
- End summary: result in one sentence; decisions made; owner action as exact commands, or "None".
- STE rules: approved words, one meaning per word, procedural sentences 20 words maximum, descriptive 25; imperative, active voice, simple tenses; condition first; warnings before the instruction; no slang, idioms, rhetorical questions, exclamations or CAPS for emphasis.
- Do not edit quoted tool output, verdicts, or prompts from other agents. Code, identifiers and commit messages keep their own form.

## Done means (queue Q185)

1. `global-config/AGENTS.md` carries an STE and quiet-reporting section outside the gentle-ai managed persona block, so `gentle-ai sync` keeps it. Use a stable marker, for example `<!-- owner:ste-quiet -->`.
2. The `gentle-orchestrator` overlay and the PM and worker prompts state the same rule, with normative-ledger rows.
3. Verifier needles anchor on the stable marker, not on prose. Verifier files are protected paths: the owner commits them; run `python3 scripts/verifier_manifest.py update` and `check` after any verifier edit.
4. Deploy is by derive `--apply` and an owner restart (not part of your work).
5. Tier 2 checks one master report as STE after deploy.
6. Check whether `gentle-ai sync` resets `outputStyle` in `~/.claude/settings.json`. Read only; report what you find. If it resets it, propose a recovery step.

## Plan content required

- Each file, the change, and the authored line estimate. Size cap: 300 authored lines.
- The tests (and positive controls) that prove the section survives derive and that the needles find it.
- Verification commands: `python3 -m unittest discover -s tests`, `HOME="$(mktemp -d)" bun test tests/routing-guard`, `python3 scripts/verifier_manifest.py check`, derive dry run.
- Do not edit `CLAUDE.md`, `WORKFLOW.md` or `docs/PLAN.md` except for one new section if the plan requires it. Q184 S3 changes those files in parallel.

## Route (lean, owner default)

1. You plan. Codex reviews the plan.
2. After approval, hand the plan to one `pm-odd` as a pass-through. It dispatches one `gentle-ai-worker` for the change and all fix cycles.
3. Use `gentle-ai-verify-lean` as the verifier.
4. Advice: pre-code and post-code advice from the `advisor-*` subagents is mandatory for this change.

**Threat model (D41):** in scope: drift of the rule after `gentle-ai sync`, verifier anchor breakage, accidental breakage of the live V2 stack. Out of scope: hostile actors, compromised account, multi-user. Risk: medium (prompt contract that other agents consume). Route: lean.
