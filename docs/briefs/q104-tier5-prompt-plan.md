# Q104 remaining part: put the Tier 5 role contract in the deployed orchestrator prompt (r2, 21/12/26; Opus check LOCK WITH AMENDMENTS, all 11 folded in)

Repository: workflow_optimisation. Base: `main` 8f1d0157. Branch: `feat/q104-tier5-prompt`.
Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q104-tier5-prompt`.
Route: direct in Claude Code (owner window until 25/12/26 12:00). Codex reviews the diff.
Risk: item 3 (a deployed prompt that other tiers use) and item 2 (review-consent text moves).
Threat model: in scope: the master misses a contract step, two copies of a rule differ, or the change loses a consent rule; out of scope: hostile local users, a compromised model, enterprise threats.

## Facts (checked at 8f1d0157)

- `global-config/prompts/gentle-orchestrator/assemble-orchestrator-prompt.py` makes the prompt from `base.md` and `overlay.md`.
  `global-config/opencode.json` embeds the output. `tests/test_orchestrator_prompt_source.py` pins equality and the sha256.
  `scripts/derive-v2-config.py` copies the prompt to V2.
- The prompt has 72,403 characters. It does not name `roles/tier-5.md` and does not contain the hand-back contract.
- The prompt already restates two parts of `roles/tier-5.md`: block `user:daily-review-consent` (step 3) and the
  bullet "Codex diff review (Q195)" in block `user:verification-lifecycle` (step 5).
- `roles/tier-5.md` on `main` is version 2 (lean route). The tracker copy is version 1 (PM route) with the locked
  D40 staged-fix step and the minimality wording that the owner approved (tracker d1849d7f).
- The Q104 queue item asks for test counts, known failures, RED evidence and the build exit code in the Tier 5 report.
  `roles/tier-5.md` does not ask for them. Only the tracker copy of `roles/tier-4.md` expects them.
- Text conflicts: tier-5 "Report ONCE" against overlay line 149 "Report status at each boundary";
  tier-5 step 2 "staged and unapplied" against the lean route "verify on the installed candidate".

## Specs

- S1. The assembled prompt contains the text of `roles/tier-5.md` after its `version:` line, verbatim, one time.
  A new overlay block `user:tier5-role-contract` (kind=add) carries it. A test compares the block with the role file
  (blank edges stripped) and fails on any difference. The assembler does not change. The anchor is
  `after=#### Delegated tasks`, the last section, so the role headings stay as they are.
- S2. The prompt states each contract rule one time. Remove block `user:daily-review-consent`. Reduce the Codex bullet
  to the order sentence, "The orchestrator calls `host_codex_review` one time" and a pointer to the Send to Codex step. First move each rule that only the prompt has into
  `roles/tier-5.md`. No rule is lost: every `gentle-orchestrator` needle in `tests/test_q108_daily_review_consent.py`
  and every `prompt` clause in `tests/test_q195_codex_review_route.py` stays, unchanged, and passes.
- S3. `roles/tier-5.md` becomes version 3:
  - the contract applies to a turn that starts from a Tier 2 brief or an Orca dispatch.
  - a brief gives only what: the task, the spec and `S#` or the queue item, the worktree, the Risk class, and the Run id
    and scheduled label when they apply. Missing procedure text is not a reason to ask. A missing task or worktree is,
    and so is a brief with no spec, `S#` or queue item.
  - Change step: a phase on a staging chain stays staged and unapplied; other work is installed in the feature worktree
    through the ask-gated install and follows the overlay order (verifier, host suite, fixes, commit, assess, native, Codex).
    A feature-branch work-unit commit uses the ask-gated `host_git_commit`.
  - new step 4 "Staged-fix brief (D40)" from the tracker copy, without the PM words. Later steps renumber, and
    `roles/tier-2.md` "step 5" becomes "step 6".
  - Hand back: also test counts, known failures, RED evidence, build exit code and the native review verdict.
  - One result report for each dispatch. When Tier 2 has the next action, the master reports and stops.
  - Minimality: the owner-approved wording. `tests/test_roles.py` then expects the pending mark in the other four roles only.
- S4. Overlay line 149, `WORKFLOW.md` line 96 and `odd-and-review.md` line 28: "Report status at each boundary" becomes
  "Record status at each boundary in the tracker". Overlay line 179 points to the Tier 5 Assess and review step.
- S5. The spec `docs/specs/multi-tier-orchestration.md` section 5 records the daily rhythm: one interactive session a day
  with Tier 1 (summary, deeper review with the `stage-review` agent, approval and apply, plan for the next session);
  otherwise only "yes" to start. Planning runs several days ahead for each project. Tier 2 and Tier 4 refine the
  specification on the day; Tier 5 owns the code-level work of each phase. The Tier 5 row in section 3 and phase 5 in
  section 5 stop naming the Planner; the Q108 needles stay.
- S6. `REQUIRED_IDS` and `SIGNATURES` name the new block. Ledger row 84 and its note name it as the destination. The ledger, `CURRENT_PROMPT_SHA256`, the embedded prompt and the verifier manifest agree with the new text.
  Permissions, tools and models do not change (`NONPROMPT_CONFIG_SHA256` and `SCOPE_DIGEST` stay).
- S7. The prompt grows by 5,000 characters at most.

## Verification

- `python3 -m unittest` for the test files that read the prompt, the roles, `WORKFLOW.md` or the ledger.
- `python3 scripts/verifier_manifest.py check`; `python3 scripts/derive-v2-config.py --out <scratch>`.
- Full suite one time on the final candidate.
- After the owner deploys: a short-brief probe dispatch reaches the same terminal report (the last Q104 check).

## Not in this change

- Q90-D1 prompt reduction, the blocked channel (Q104a), other roles, permissions.
