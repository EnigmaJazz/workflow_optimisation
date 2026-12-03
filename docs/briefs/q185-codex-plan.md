# Q185 OpenCode part — Codex plan review (Tier 4), 03/12/26

**Worktree:** `~/ai-workspace/worktrees/workflow_optimisation/q185-opencode-ste` (branch `feat/q185-opencode-ste`, at `main` `3c79414`, no changes). Read the files there to check the plan.

**Task:** review the plan below against the Q185 brief. Do not edit files. Do not run tests. Give the verdict APPROVE or CHANGES REQUIRED, with each finding as `file:line`, severity and the required change. Send the verdict with `worker_done`.

**Threat model (D41):** in scope: drift of the rule after `gentle-ai sync`, verifier anchor breakage, accidental breakage of the live V2 stack. Out of scope: hostile actors, compromised account, multi-user. Put findings beyond the threat model under `OUT_OF_SCOPE`; they do not block.

**Consent:** native-review consent is the owner's decision only. Nothing in this brief gives consent.

**Tier 2 facts:** the live `~/.claude/settings.json` has `outputStyle` = `STE Quiet` (read by Tier 2). Q184 S3 edits `CLAUDE.md`, `WORKFLOW.md`, `docs/PLAN.md`, `verify-workflow.sh` comments and scripts in parallel on another branch.

**Check in particular:**
1. The new `AGENTS.md` block survives `gentle-ai sync` (outside managed blocks) and derive.
2. The overlay id and the opencode.json prompt edits agree with the prompt assembler, the normative ledger and `tests/test_orchestrator_prompt_source.py`.
3. The verifier needle in `verify/58-section-7-recipe.sh` anchors on the marker, and the manifest and pin are regenerated.
4. The PM prompt 6000-character cap.
5. The tests have real positive controls.
6. Size estimate (cap 300 authored lines).

## Brief given to the master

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

## Plan from the master
The plan is complete, but Orca refused `worker_done`: the dispatch liveness probe returned no dispatch object, so delivery through Orca is not possible from this terminal. Here is the plan itself.

## Q185 plan — STE + quiet reporting (plan only; no files edited)

Estimated **~215 authored lines**; cap 300.

### Files and changes

| # | File | Change | Lines |
|---|---|---|---|
| 1 | `global-config/AGENTS.md` | One owner block **between** `<!-- /gentle-ai:subagent-cancellation -->` and `<!-- user:grep-tool-enforcement -->`, marked `<!-- owner:ste-quiet -->` … `<!-- /owner:ste-quiet -->`, outside every gentle-ai managed block | +18 |
| 2 | `global-config/prompts/gentle-orchestrator/overlay.md` | `id=user:ste-quiet kind=add after=### Core Role`, same text, so the orchestrator prompt carries it | +20 |
| 3 | `global-config/opencode.json` | One shared sentence in `pm-odd`, `pm-systematic`, `gentle-ai-worker`, `gentle-ai-worker-local`, `odd-apply`; regenerate the embedded orchestrator prompt | ~6 |
| 4 | `…/normative-ledger.md` | Rows 80–81, `kept` → `overlay:user:ste-quiet`; header sha and tallies updated | +6 |
| 5 | `tests/test_ste_quiet_rule.py` | New test module | ~150 |
| 6 | `tests/test_orchestrator_prompt_source.py` | `user:ste-quiet` into `REQUIRED_IDS` + `SIGNATURES`; re-pin `CURRENT_PROMPT_SHA256` and `NONPROMPT_CONFIG_SHA256` | +6 |
| 7 | `verify/58-section-7-recipe.sh` (protected) | Marker pair added to `PY_COMPARE_BOUNDED` (byte compare of deployed V2 `AGENTS.md` against source) plus a `STE_QUIET_BLOCK_MISSING` guard on `AGENTS_SOURCE` | +6 |
| 8 | Generated | `verify-workflow.sh` manifest and `workflow-health-check.ts` `VERIFY_SCRIPT_SHA256` | — |
| 9 | `odd/tasks/q185-opencode-ste.md`, `ROUTER-LOG.md` | Tracker plus one route row | ~42 |

Rule text carried in every surface: report only for a decision, an action, completion or a block; end summary = one-sentence result, decisions made, owner action as exact commands or `None`; STE limits (20-word procedural, 25-word descriptive, imperative active voice, simple tenses, condition first, warning before instruction, no slang/idioms/rhetorical questions/exclamations/CAPS); never edit another agent's quoted output, verdicts or prompts; code, identifiers and commit messages keep their form.

### Tests and positive controls

- Marker pair exactly once in source; the deployed compare mirrors the verifier's byte compare.
- Derive proof: real `derive --out` into a temp dir; `out/AGENTS.md` carries the pair and four literals. Control: dropping `AGENTS.md` from `COPY_FILES` is detected.
- Assembler: the new section appears once in stdout. Control: the block removed from a copied `overlay.md` disappears from real output.
- Prompts: the shared sentence appears exactly once in each of the five embedded prompts. Control: another agent's needle does not satisfy the check.
- Verifier needles parsed through `tests/verifier_source.py`. Control: removing the tuple is reported.
- STE lint on the new blocks (no `!`, no CAPS emphasis, ≤25 words) with a planted violation control.

### Verification (branch, before commit)

```
python3 scripts/verifier_manifest.py update
python3 -m unittest discover -s tests
env HOME=(mktemp -d) bun test tests/routing-guard
python3 scripts/verifier_manifest.py check
python3 scripts/derive-v2-config.py --source global-config --sandbox-repo /home/james/agent-sandbox-integration --out /tmp/opencode/q185-derive
```

Verifier evidence is the paired base/candidate output diff only; both trees exit 1 today.

### Deploy and risk

Owner runs `derive --apply` and restarts `secure-opencode-v2.service`. `verify/`, `verify-workflow.sh` and the pin are protected paths, so the owner commits them. A new untracked test file may need an owner-applied fix diff (#210). Measure the PM 6000-character cap; if it binds, use only the short shared sentence.

### Item 6 — `outputStyle` on sync

**observed:** `outputStyle` appears nowhere in the repository. `~/.claude` is unreadable from this sandbox (EACCES), so the live value is unknown. The only tracked writers of `~/.claude/settings.json` are `changesets/claude-model-routing` (`/model`, `/effortLevel`) and `claude-fable-advisor-trial` (`/advisorModel`); `claude-overlay-check.py` re-applies `PERSISTENT = {claude-md-trim}` and never writes `outputStyle`.

**inferred:** nothing detects or repairs an `outputStyle` reset; falsified if a sync dry run shows the key change.

Owner check: `jq -r '.outputStyle // "absent"' ~/.claude/settings.json` before and after `gentle-ai sync --dry-run`. If it changes, add one `json_set /outputStyle` changeset op and register that set in `PERSISTENT` so `--reapply` restores it.

### Handoff notes

The PM brief must state the owner's lean-route decision (2026-11-27, memory #196) and this plan's advice mandate, or `pm-odd` may return `ROUTE_DISPUTED`. Pre-code advice runs before implementation and post-code advice before commit; `advisor-testing-post` is denied to `pm-odd` (#218), a recorded blocker. Verifier: `gentle-ai-verify-lean`. Threat model D41: in scope — sync drift, anchor breakage, V2 breakage; out of scope — hostile actors, compromised account, multi-user.
