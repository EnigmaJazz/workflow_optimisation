# Q90-D1 U2 spec: move two event-only procedures to skills

Base: `feat/q90-d1-lean` `660ffaaf` in `~/ai-workspace/worktrees/workflow_optimisation/q90-d1-lean`.
Plan: `docs/briefs/q90-d1-lean-plan.md` (U2 and the r2 changes 2, 3, 4, 7, 9, 10, 12).

Risk class: high (shared prompt contract; consent and review rules)
Threat model: in scope: a rule or consent boundary lost in the move, a procedure done from memory because its skill did not
load, a verifier check that no longer reads the moved text; out of scope: hostile local users, a compromised model.

## S1. Skill `global-config/skills/orchestrator-defect-handoff/SKILL.md`

Frontmatter in the format of `work-unit-commits`, with the description: "Report a Gentle AI defect after the classification
test. Trigger: a Gentle AI invocation itself failed or refused, before the consent envelope." Body: the complete bullet list of
`#### Gentle AI Provider Defect Handoff (MANDATORY)` (from "Ask the user first" to "Resume after an installed published fix"),
verbatim.

## S2. Defect Handoff section in the prompt

Change it through a sha-bound `replace` block in `overlay.md`. Keep the first three paragraphs verbatim. Replace the bullet list
with this text:

> Before you present the handoff envelope, load the skill `orchestrator-defect-handoff` and follow it. Load it again after
> compaction. Without the loaded skill, do the safe default: perform no GitHub operation and no decline invocation, preserve all
> consumer state, and STOP.
>
> - Never search, create, comment or label on GitHub without explicit consent and a final privacy scan.
> - Never synthesize the decline command, target, token, or consumer continuation from prose.
> - Do not turn RDD off or on within this handoff.

## S3. Skill `global-config/skills/orchestrator-native-review/SKILL.md`

Description: "Assess a candidate and run the native Gentle AI review. Trigger: before `gentle-ai review assess`, review START, a
lens dispatch, or a native correction." Body sections, moved verbatim except where S5 says otherwise:

1. **Verification gate detail**: the RDD input paragraph, the `on` branch paragraph, and the two bullets "RDD on" and "RDD off
   or unknown". In "RDD on", replace "A separate verifier stays on-demand only — …" with: "The `gentle-ai-verify-lean` pass of the
   Advisory Lifecycle still applies. An additional verifier is on-demand only — …" and keep the listed conditions.
2. **Checking contract**: all bullets of `#### Native Checking Contract`.
3. **Routes and transport**: the bullets of `#### Secure Native Review Boundary` from "Committed work route" to "Native review
   always uses". Do not move the PM bullet (S5) or the `ce:review` bullet (S6).

## S4. Prompt text that stays

Combine the gate, the checking contract and the review boundary into the existing headings
`#### Delegated Verification Gate (MANDATORY)` and `#### Secure Native Review Boundary (MANDATORY)`. Remove the heading
`#### Native Checking Contract` through a sha-bound block. The `user:verification-lifecycle` block needs a new anchor.

Gate, complete text:

> Two inputs decide the verification of a delegated writer's work: the RDD state (`gentle-ai review mode status`) and the native
> risk tier from `gentle-ai review assess`. A failed read is `unknown`; a failed assessment is `high`. Neither lowers a tier.
> Before you read them, load the skill `orchestrator-native-review` and follow it.
>
> - On any `CONSENT_*` refusal, stop and report to Tier 2; do not follow the RDD off path. The RDD off path applies when START or
>   STATUS refuses with a non-`CONSENT_*` reason, when the human declines this candidate, or when RDD is off for the clone. An
>   unknown outcome is treated as not closed, never as terminal.
> - (verbatim) the bullets "The parent spot check", "The writer receives `## Verification`" and "Exploration stays a separate
>   delegation".
> - Every writer runs the `## Verification` commands in the foreground and reports `<command>: <observed result>`.
> - Run every source-mutating normalizer before the commit and before review START. After START, only check-only commands may run.

Review boundary, complete text:

> (verbatim) the opening paragraph.
>
> Before `gentle-ai review assess`, review START, a lens dispatch, or a native correction, load the skill
> `orchestrator-native-review` and follow it. Load it again after compaction. If it does not load, do not start or continue the
> review: treat the candidate as due, preserve its state, stop and report to Tier 2.
>
> - (verbatim) the bullet "A failed or unavailable assessment never lowers risk".
> - Invoke one foreground Task for each lens input, on the mapped `asi-review-*` lane only, and copy `provider_task.prompt`
>   unchanged. Never set a background flag. Never grant review lanes to implementation workers or isolated reviewers.
> - Never bypass a budget guard, and never use a transport substitute or `externalLenses: true`.
> - The native provider owns risk, lens selection and the receipt. Never select lenses or author PASS.
> - Systematic `ce:review` is advisory when selected. Its helper contract is in
>   `workflow-odd-secure/references/odd-and-review.md`; read it before a helper runs. Launch the three baseline reviewers and the
>   screened reviewers in one independent wave, and validate raw results before you persist them.

## S5. PM bullet

"Native review is separate from the PM post-code budget" goes. The Advisory Lifecycle already holds the rule ("Native review is a
separate authority: one scoped native correction plus a targeted native validator, then closure"). Record it in the ledger.

## S6. `ce:review` helper contract

It is already in `odd-and-review.md`. Compare the two clause by clause. If the prompt has a clause that the reference does not
have, add that clause to the reference. Do not make a third copy.

## S7. `WORKFLOW.md:246`

It lets a passive candidate finish without the lean verifier. Add: "The `gentle-ai-verify-lean` pass that the task-type budget
owes still applies." Do not change other text there.

## S8. Checks

- `v3Required` in `check-runtime-agents.cjs`: a fragment that moved is now required in the skill file. No fragment is dropped.
  The check fails if the skill file is missing or empty. Kept fragments stay required in the prompt.
- A V2 check: `check-orchestrator-prompt-v2.py`, or a check beside it, fails if a skill that the prompt names with "load the
  skill" is missing or empty in the live V2 `skills/` folder, or differs from the source.
- Add the two skills to `verify/58-section-7-recipe.sh` in the pattern that is there, and to `ROUTE_SKILL_PATHS`.
- Each test that pins moved wording reads the skill. Drop no assertion without a ledger row.
- New tests, RED first: each stub has the pointer, the reload sentence and its safe default; each `CONSENT_*` rule is in the
  prompt; every sentence of the old sections is in the prompt or a skill, except the sentences that this spec changes (compare
  with `git show 660ffaaf:.../assembled.md`, or a fixture).
- `normative-ledger.md`: a U2 table. One row for each moved, changed or removed sentence group, with its destination.
- Set `PROMPT_CHARACTER_LIMIT` to the new size. Update `CURRENT_PROMPT_SHA256`, then the manifest and the pin.

## Limits

Edit only `global-config/`, `verify/`, `verify-workflow.sh`, `tests/` and `WORKFLOW.md` in that worktree. Do not edit
`roles/` or the Tier 5 contract block. Do not run `derive --apply`, the verifier, or a restart. Do not touch another prompt section.
