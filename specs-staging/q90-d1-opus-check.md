# Q90-D1 — Opus plan check (advisor ladder step 1, trigger 3), 2026-11-22

Input: `specs-staging/q90-d1-tier2-plan.md`. Read-only check; evidence, not approval.

## Verdict: LOCK WITH AMENDMENTS

Both levers are sound and Lever B is the one that fixes the review problem. The plan is wrong
about three things: what is safe to move (the consent section), how much the change touches
(roughly 15 reader sites, not "pins and verifier assertions"), and how it fails (a dangling
include or an unloaded skill must fail closed). Amendments A1-A14 below are binding.

## 1. Problem statement and Lever B

- Confirmed. The prompt is physical line 920 of `global-config/opencode.json`, 68,113 chars
  (the assembled text is 67,643 bytes over 431 lines). One edit therefore puts about 136K
  (removed + added) into one file's diff.
- Two budgets apply. The total cap is 200 KiB of serialized input (`WORKFLOW.md:270`). The
  per-file cap is 1,500 realized diff lines or 46,080 bytes per file (prompt Native Review
  Boundary "Slice at…"; refusal evidence `docs/TODO.md:3082`). The single line breaks the
  per-file cap on any split (`docs/TODO.md:2374`).
- Lever B fixes this for every later edit: `assembled.md` has 431 lines, so a one-rule edit
  shows up as a few lines in `overlay.md` plus the same few in `assembled.md`.
- Lever B breaks every reader of `agent["gentle-orchestrator"].prompt`, which today expects
  inline text:
  - verifier `verify/20-helpers.sh:12-55` (equality check);
  - `verify/checkers/check-runtime-agents.cjs:1461` (brief pointer), `:2285-2318` (digest,
    host-tool clauses), `:2340-2430` (about 60 needles, plus retired-fragment checks that look
    for absence);
  - tests `test_orchestrator_prompt_source.py:348,779,938,969,1058,1092,1129`,
    `test_tiny_fix_route.py:250`, `test_pm_layer_prompts.py:440-468`,
    `test_q108_daily_review_consent.py:226,278`, `test_review_pipeline_permissions.py:903`,
    `test_review_pipeline_permissions.js:296-299`, and others.
- Trap: the absence checks pass *vacuously* on an unresolved include literal.
- Derive needs no new work. It already copies `prompts/` (`scripts/derive-v2-config.py:35`)
  and refuses unresolved includes (`:166-183`). Plan risk (3) is therefore a test assertion,
  not a work item.
- V1 would dangle. `~/.config/opencode/prompts/` holds only `frontend/` and `vision.md`. Q70
  (`docs/TODO.md:1312-1322`) records that a dangling include silently yields an empty body,
  which fails open.

## 2. Lever A: what moves, what stays

Must stay always-on (each is also pinned by tests or the verifier):
- Read-only Boundary, Always-Delegate + Triggers, Technical-Lead, Project Registration.
- Route Loading (`skill({name:"workflow-route"})`).
- ODD protocol core, including the canonical coordinator rule, exactly once (test:983).
- PM brief pointers `pm-unit-brief/v1` + `docs/specs/pm-handoff.md` (cjs:1461).
- Fixed host-tool fragments (test:136, cjs v3Required), Safety, Magic Context headings.
- **Daily Review Pre-Approval.** It *is* the consent-is-the-owner's rule; the
  `test_q108_daily_review_consent.py` SHARED_RULES pin it in the orchestrator prompt. The plan
  wrongly moves it to the review skill.
- The core Lossless Blocking Prompts rule. It governs every PM/sub-agent question relay, not
  only review envelopes.

Safe to move: the Provider Defect Handoff procedure (7.8K, upstream `base.md:58`), the
Native Review lifecycle and relay detail, and the ce:review helper detail (≈ lines 215-227 of
the assembled text).
- Much of the review detail already lives in
  `global-config/skills/workflow-odd-secure/references/odd-and-review.md:40-71`. A third copy
  is contract drift.

Advisory Lifecycle is **not** obsolete. It was already rewritten for Q90 decisions 2/4: the
Planner owns advisor dispatch (assembled text, lines 199-209).
- The orchestrator still owns the order (post-code → commit → assess), the advice-is-evidence
  rule, emitting the external lane, and structured test requests.
- The Finite-budget bullet is PM/Planner material, but about 50 terms are pinned on the
  orchestrator prompt (`ADVISORY_BUDGET_TERMS` test:86-134; cycle-gate tests :1084-1135).

Guard enforcement is not needed. The guard is warning-only apart from the one generic-task
block (`systematic-routing-guard.ts:1209-1227`), so a marker would only warn, and it costs a
plugin change. Real authority is already in permissions: the orchestrator has
`edit/write/bash: deny` and `review-*: deny`. Fail-closed prompt stubs plus a probe give the
needed assurance (A9).

## 3. Size target and ledger

- 30K is not realistic without cutting always-on text. The must-stay sections above already
  total about 27K. A realistic total cut is 22-28K, which lands at about 40-45K. Once Lever B
  is in place, size no longer decides reviewability, only token cost.
- The ledger only extracts MUST/NEVER/ALWAYS/"hard rule" sentences (79 rows; ledger header
  lines 3-7). Rules written as "Do not…", "only…", "refuse…" are invisible to it. A new class
  is unnecessary: `moved` already exists (`VALID_CLASSIFICATIONS`, test:84).

## 4. Units

- U1 first is right. Every cut in U2-U4 then shows as reviewable deleted lines, so security
  text removals get a real review instead of an exception.
- U1 as written is too big. It touches about 15 readers, a generated 431-line file, the
  `verifier_manifest` + `VERIFY_SCRIPT_SHA256` cascade and `NONPROMPT_CONFIG_SHA256`.
- Missing from the plan:
  - verify/58 overlay needles (`verify/58-section-7-recipe.sh:147-176`);
  - `REQUIRED_IDS/SIGNATURES` (test:46-75);
  - the verifier needle re-homing per moved section;
  - new skills in `verify/checkers/check-prompt-references.py` REQUIRED_SKILLS and in the
    V1 router-skill recovery manifest (`verify/31-recover-skills-agents.sh:14-16`);
  - removing the upstream base sections needs overlay `remove` blocks with sha
    (`base.md:49,58`).

## 5. Security risks

1. A dangling or overwritten include fails open (the Q70 precedent): the orchestrator runs
   without its boundary or consent text.
2. An absence check passes vacuously on the literal include.
3. An unloaded skill means the defect handoff (GitHub mutation, privacy scan, decline
   invocation) or the review relay runs from memory.
4. Moving the consent text into a skill.
5. A new tamper surface: the include file and the skills now form part of the effective
   prompt but sit outside the prompt digest.
6. Forked upstream text inside a skill misses gentle-ai updates.

## Binding amendments

- **A1 Acceptance #2.** `review assess` does not test admission. Prove the budget with a
  START/preflight on a one-rule candidate, or compute realized per-file diff bytes against
  46,080 and total input against 200 KiB. U0 records which cap binds.
- **A2 Order.** U0 → U1a → U1b → U2 → U3 → U4 → T. If U0 fails, stop and re-plan; do not run
  Lever A alone under per-unit exceptions without owner agreement.
- **A3 Split U1.**
  - U1a (behaviour-neutral, prompt still inline): one Python resolver in `tests/` and one in
    each of `20-helpers.sh` and `check-runtime-agents.cjs`, accepting inline or include; all
    readers switch to the resolver; manifest/pin cascade.
  - U1b: an assembler `--write`/`--check` mode generates `assembled.md`; `opencode.json`
    holds the include literal; `NONPROMPT_CONFIG_SHA256` re-pinned; `CURRENT_PROMPT_SHA256`
    unchanged (same bytes, asserted).
  - U1b's added file (67.6K) is over the per-file cap, so it carries the one last owner
    exception.
- **A4 Include fails closed.** The resolver errors on a missing target, a `..` or escaping
  path, a prompt that is not exactly the include literal (gentle-ai sync inline overwrite),
  or a file that differs from the assembler output. Every absence check runs on resolved text
  with a planted positive control. Each case gets a mutation test.
- **A5 U0 scope.**
  - On a throwaway V2 derived root, prove the runtime-resolved orchestrator prompt is
    byte-identical (sha) to the assembler output, quotes, backslashes and newlines included,
    via the runtime's agent dump.
  - Record the V1 decision: either V1 is retired for the orchestrator, or the V1 mirror copies
    `prompts/gentle-orchestrator/` and the V1 verifier checks it.
  - Add the same resolved-prompt marker check (boundary + consent strings) to the deployed
    verifier.
- **A6 No third copy.** Before creating `orchestrator-native-review`, run a semantic diff
  against `workflow-odd-secure/references/odd-and-review.md` and `WORKFLOW.md`. Move only
  route-independent, orchestrator-specific procedure into a new skill (Systematic also
  reviews), and point the rest at the existing reference. `orchestrator-defect-handoff` as a
  new skill is acceptable.
- **A7 Always-on list.** Freeze the "must stay" list in §2 in the Codex spec. Daily Review
  Pre-Approval and the CONSENT_* paragraph do not move. The core Lossless relay rule stays;
  only the answer-validation detail may move.
- **A8 Fail-closed stubs.** Each externalized section leaves 1-3 lines in the prompt:
  "Before <event> load `<skill>`; if it cannot be loaded, do not <act>, STOP and report to
  Tier 2." The stubs also restate the hard prohibitions inline:
  - no GitHub operation without consent and a final privacy scan;
  - never synthesize a decline invocation;
  - never `review capture-result --input`, `recover` or transport substitution;
  - never toggle RDD;
  - copy `provider_task.prompt` unchanged, foreground only.
- **A9 No guard change.** Instead:
  - add the new skills to `check-prompt-references.py` REQUIRED_SKILLS and to the router-skill
    recovery manifest, so they deploy and self-heal;
  - the T trial asserts the skill-load event in the event stream, modelled on the
    ODD_ROUTER_SKILL probe (test:841-880).
- **A10 Ledger.** Use the existing `moved` class with destination `skill:<name>#<heading>`.
  Add a test that every `moved` row's text exists in its destination file. For U2-U4, ledger
  every sentence removed from the assembled prompt (diff-derived), not only keyword matches.
- **A11 Target.** Hard target ≤ 45K; 30K is a stretch. Any rule loss fails the unit,
  whatever the size.
- **A12 Advisory Lifecycle.** Move the Finite-budget/fix-cycle text only where the
  PM/Planner surface (`pm-handoff` skill or PM prompts) already carries it verbatim, and
  retarget `ADVISORY_BUDGET_TERMS` and the cycle-gate tests to that surface in the same
  commit. Keep the orchestrator's order, evidence, external-lane and test-request bullets.
- **A13 Needles move with text.** Each unit that moves text moves its needles in the same
  commit: cjs:2340-2430, verify/58:147-176, test `REQUIRED_IDS/SIGNATURES`, test_q108. Then
  `python3 scripts/verifier_manifest.py update`, and count those lines in the ≤400 budget.
- **A14 Upstream and tamper.**
  - Remove upstream base sections only through sha-declared overlay `remove` blocks, and note
    a re-sync duty for forked upstream text on each gentle-ai update.
  - The V2 derive drift report and the V1 recovery must cover `assembled.md` and the new
    skills, as they cover `opencode.json`.
  - The Codex SECURITY section names risks 1-6 from §5.
