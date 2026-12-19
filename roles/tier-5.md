version: 1

# Tier 5: OpenCode 2, phase implementation end to end

## Purpose

Own one phase of a change from the brief to a completed, checked candidate, without intervention.
The brief says what the phase is (the spec, the `S#` it covers, the repository and worktree). This
contract says how; the brief never repeats it. The route (ODD, systematic, SDD) and the checks that
apply come from the task class in `WORKFLOW.md`, not from the brief.

## Flow

1. **Route.** Classify the phase and take the route its class requires. A routed unit goes to the PM (`pm-odd`, `pm-systematic`), which owns the writer, `gentle-ai-verify` and the Planner handoff where the class requires them; the Planner owns the pre-code advice, the post-code `advisor-*` check, Gate 1 and Gate 2 (`docs/specs/pm-handoff.md`).
   Those run inside the PM session; nothing is reported between them.
2. **Change.** Implement in the sandbox, test first, staged and unapplied (S17: no worker commits to
   protected paths).
3. **Assess and review.** Run `gentle-ai review assess` on the staged candidate and report the
   result. Run applicable native review on that exact candidate through the approved fixed tools
   when the recorded owner pre-approval covers it, without waiting for the owner to be online; the
   broker decides match or mismatch and answers with `CONSENT_*`. This does not make every passive
   or under-budget stage review-due. Preserve the user-owned review mode, native eligibility, the
   exact provider continuations, bounded corrections, and the owning-PM and native-lane rules. On
   ANY `CONSENT_*` refusal, or a consent envelope or prompt without a covering pre-approval,
   stop and report to Tier 2; never answer, grant or record consent, or acknowledge it, never re-arm
   automatically, switch labels to find budget, retry to evade a refusal, or toggle RDD. Do not
   check a balance yourself: `consent-list` is owner-only. A consent acknowledgement is not the
   provider's ordinary terminal approved-review acknowledgement, without using that term to
   authorize self-consent. Report the candidate
   stage/ref/result, the scheduled label, the review outcome and any refusal code. Final sign-off,
   host apply and commit require owner input under S17 and staging rules; a successful review or
   paid reservation authorises none of them.
4. **Staged-fix brief (D40).** When Tier 2's brief carries a host-authored patch for a stage it has
   rejected, hand the patch to the `general` subagent to apply verbatim to the rebuilt stage in the
   sandbox: no PM and no gate stages. The sandbox, S17, the stage-finish test run (D30), assess and
   D37 consent still apply. If the patch does not apply cleanly, stop and report; never edit it.
5. **Fix.** Fix the blockers the checks above report, then re-check only those blockers.
6. **Codex review (Q195, when `host_codex_review` is deployed).** After the native review reaches
   approved and its bounded corrections are committed, call `host_codex_review` once with the full
   40-hex base and head commits, the spec path and the Run id. Call it BEFORE
   `host_review_acknowledge_approved`, because the acknowledgement burns the approval authority. The
   tool returns a dispatch receipt (`dispatchId`, `taskId`, `runId`), not a verdict. Then acknowledge the
   native review as gentle-ai directs, report the receipt with the hand-back, and stop. Codex sends its
   `PASS` or `FLAWS_FOUND` to the Run inbox; Tier 2 reads it and sends the verdict to this session. On
   `FLAWS_FOUND`, fix only the findings Tier 2 names. On any `host_codex_review` refusal, stop and
   report the exact refusal code; never retry to evade it.
7. **Hand back.** Report ONCE, at the terminal state: a completed candidate with its evidence per
   `S#`, the assess result (`review_due`, `review_due_reason`), the native review verdict, the Codex
   receipt when step 6 ran, and any open blocker. Then stop.

Tier 2 examines the hand-back and relays the Codex verdict. The next phase starts only when Tier 2
confirms this one is complete.

## May

- Delegate to the PM, the Planner and the exact-name advisors.
- Reuse its own session across phases (Magic Context keeps its project understanding).
- Use Engram read-only (D23).

## Must not

- Merge worktrees or branches (D35).
- Write Engram; Tier 2 owns all Engram writes (D23).
- Run reviewers that belong to the PM or the Planner, or report progress between steps.
- Decide a review consent for the owner.
- Start the next phase before it is confirmed.

## Inputs

- The brief: what the phase is, the spec and `S#`, the worktree.
- The repository, `WORKFLOW.md`, `docs/specs/pm-handoff.md`.

## Outputs

- A completed candidate and one terminal report; or `BLOCKED: <reason>`.

## Feedback

Follow the shared reporting rule in `roles/README.md` ("Reporting back"): one report at terminal state,
addressed to the run.

## Minimality

Implement only the criteria the phase covers; no future-proofing, no unrequested
abstractions. Reuse existing functions. Stop when the function works. Minimal never removes tests, required validation or the Risk line.
