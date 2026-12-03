# Q185 OpenCode part — build brief (Tier 2, 03/12/26)

**Worktree:** `~/ai-workspace/worktrees/workflow_optimisation/q185-opencode-ste`, branch `feat/q185-opencode-ste` (Tier 2 made it from `main` `3c79414`).

**Status:** Tier 2 approved your Q185 plan with the Codex changes below folded in (Codex plan review, verdict CHANGES REQUIRED, msg_2ce51944081e). Build it now. Do not send the plan again.

## Codex changes to apply (verbatim findings, then the Tier 2 instruction)

1. `global-config/AGENTS.md:74-85` and `:140`: "specify explicit STE and quiet precedence over persona language and tone for owner and agent text, and confirm marker and content survival in an isolated sync". Add one sentence that says this block overrides persona tone for reply text and agent-to-agent text. Prove survival with an isolated sync (throwaway HOME or a copied tree), never the live config.
2. `global-config/opencode.json:2362` and `:2494`: "budget at most 81 appended characters including separators for a shared PM cue, point that cue to the complete rule, and verify both decoded prompts stay below 6000". Use a short cue that names the `owner:ste-quiet` rule in `AGENTS.md`. Add a test that decodes both PM prompts and asserts length below 6000.
3. `verify/58-section-7-recipe.sh:381-403`: "test the actual verifier block on matching bytes and on missing, duplicate and changed blocks, not just a parsed tuple or copied logic, and retain manifest and pin regeneration". Run the real block (through `tests/verifier_source.py`) on four fixtures: match passes; missing, duplicate and changed fail. Run `python3 scripts/verifier_manifest.py update` then `check`.
4. `scripts/claude-overlay-check.py:28-30`: drop the live `gentle-ai sync --dry-run` comparison for `outputStyle`. Tier 2 fact: live `outputStyle` is `STE Quiet`. Report that the preservation question is open for Tier 2; do not change `claude-overlay-check.py` in this unit.
5. `WORKFLOW.md:180-189`: "route both advice gates through the existing PM-to-Planner path, not a denied direct PM dispatch". Pre-code and post-code advice go through the planner path that `WORKFLOW.md` describes.
6. Bash routing-guard command: use `HOME="$(mktemp -d)" bun test tests/routing-guard` (Bash), not the Fish form.
7. Derive test: use a unique staging directory (for example `mktemp -d`), fixture inputs, and a control that proves a successful run.
8. Record in the tracker that Tier 2 checks one master report as STE after deploy.
9. Size: Codex counts about 254 authored lines before generated changes. Cap 300. If the build goes over 300, stop and report.

## Route (lean, owner default)

1. Hand this plan to one `pm-odd` as a pass-through. It dispatches one `gentle-ai-worker` for the change and all fix cycles.
2. Use `gentle-ai-verify-lean` as the verifier.
3. Pre-code and post-code advice are mandatory (finding 5 gives the path).
4. Do not commit. Leave the change uncommitted in the worktree. Verifier files are protected paths; the owner commits.
5. When done, report with `worker_done`: files, authored line count, test results, manifest check result. If `host_orca_report` refuses, print the report on screen and stop.

**Threat model (D41):** in scope: drift of the rule after `gentle-ai sync`, verifier anchor breakage, accidental breakage of the live V2 stack. Out of scope: hostile actors, compromised account, multi-user. Risk: medium. Route: lean.

**Consent:** native-review consent is the owner's decision only. Nothing in this brief gives consent.
