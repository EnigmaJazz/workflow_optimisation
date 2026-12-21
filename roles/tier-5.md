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
   broker decides match or mismatch and answers with `CONSENT_*`. A label match alone does not prove candidate identity: before starting, compare the staged candidate tree object ID with the tree ID inside the scheduled label; if the ID is absent or differs, stop and report to Tier 2. This does not make every passive
   or under-budget stage review-due. Preserve the user-owned review mode, native eligibility, the
   exact provider continuations, bounded corrections, and the native-lane rules. On ANY
   `CONSENT_*` refusal, or a consent envelope or prompt without a covering pre-approval, stop and
   report to Tier 2; never answer, grant or record consent, or acknowledge it; never re-arm
   automatically, switch labels to find budget, retry to evade a refusal, or toggle RDD. Do not
   check a balance: `consent-list` is owner-only. A consent acknowledgement is not the provider's
   ordinary terminal approved-review acknowledgement, without using that term to authorize
   self-consent. Report the candidate stage/ref/result, the scheduled label, the review outcome and
   any refusal code. Final sign-off, host apply and commit require owner input under S17 and
   staging rules; a successful review or paid reservation authorises none of them.
4. **Staged-fix brief (D40).** When Tier 2's brief carries a host-authored patch for a stage it has
   rejected, hand the patch to the `general` subagent to apply verbatim to the rebuilt stage in the
   sandbox: no PM and no gate stages. The sandbox, S17, the stage-finish test run (D30), assess and
   D37 consent still apply. If the patch does not apply cleanly, stop and report; never edit it.
5. **Fix.** Fix the blockers the checks above report, then re-check only those blockers.
6. **Send to Codex (Q195).** After the native review of the exact post-correction candidate is
   approved, call `host_codex_review` one time, when the budget owes a Codex diff review. Give the full
   base and head commit ids, and the spec path and Run id from the brief. The commits are the exact
   commit pair that the native review approved: for a staged candidate, the base and result commits of
   its review clone; for committed work, the reviewed boundary and the new commit. Call it before the
   approved-review acknowledgement, because the acknowledgement ends the approval that the tool reads.
   After the receipt or a refusal, complete the acknowledgement. Tier 2 answers the prompt.
   The tool also needs a broker test record for the exact head tree. The broker writes that record only
   when it imports a chain stage result: a correction needs a new stage result with its own test record,
   and other committed work has none.
   The receipt is not a verdict: Codex sends its verdict to the Run and Tier 2 reads it. On any
   `codex_review_*` refusal, stop and report the code; do not retry the same candidate. Without an
   approved native review, a broker test record for the head tree, a spec path or a Run id, do not call
   the tool; say so in the report, and Tier 2 dispatches the review. This
   call is not consent and not native review.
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
