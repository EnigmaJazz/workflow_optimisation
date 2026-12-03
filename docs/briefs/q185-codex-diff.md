# Q185 OpenCode part — Codex diff review (Tier 4), 03/12/26

**Worktree:** `~/ai-workspace/worktrees/workflow_optimisation/q185-opencode-ste` (branch `feat/q185-opencode-ste`, base `main` `3c79414`). The change is uncommitted in the worktree. Review `git diff` (two new files are intent-to-add). A copy is at `~/.local/state/q185/build-r1.diff`.

**Task:** review the diff against the build brief (below) and your plan findings (msg_2ce51944081e). Do not edit files. Do not run tests. Verdict APPROVE or CHANGES REQUIRED, each finding as `file:line`, severity, required change. If a fix is simple, give it as a unified diff limited to that `file:line`. Send with `worker_done`.

**Threat model (D41):** in scope: drift of the rule after `gentle-ai sync`, verifier anchor breakage, accidental breakage of the live V2 stack. Out of scope: hostile actors, compromised account, multi-user. Findings beyond it go under `OUT_OF_SCOPE` and do not block.

**Consent:** native-review consent is the owner's decision only. Nothing in this brief gives consent.

**Tier 2 host evidence:** `python3 -m unittest discover -s tests` → Ran 1287, OK (skipped=1). Base `3c79414` has the same empty failure set. `HOME="$(mktemp -d)" bun test tests/routing-guard` → 125 pass 0 fail. `verifier_manifest.py check` → ok. `json.tool opencode.json` ok. PM decoded prompts 5959 and 5973 chars.

**Master's own finding Q185-F1 (not fixed):** `overlay.md:94-95` has no blank line between two paragraphs, while `AGENTS.md` has one. `test_overlay_body_matches_reviewed_source_body` drops blank lines on both sides, so it cannot detect this. Say if this blocks.

**Check in particular:** the `AGENTS.md` block is outside every managed block; the overlay, ledger and prompt pin agree; the verifier tuple in `verify/58-section-7-recipe.sh` anchors on the marker and the manifest and pin are regenerated; the tests have real positive controls (missing, duplicate and changed block); the PM cue is 81 characters or less and points to the full rule; advice went through the PM-to-Planner path.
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

