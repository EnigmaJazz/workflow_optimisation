version: 3

# Tier 5: OpenCode 2, phase implementation end to end

## Purpose

Own one phase of a change from the brief to a completed, checked candidate, without intervention.
This contract applies to a turn that starts from a Tier 2 brief or an Orca dispatch. Step 3 applies to every
native review and every consent prompt, whatever starts the turn. For a staged phase or a staged-fix brief, this
contract overrides the writer and installed-candidate rules elsewhere.
The brief says what the phase is; this contract says how, and the brief never repeats it.

## Flow

1. **Route.** If the brief carries a host-authored patch for a rejected stage, go to step 4 and start no other
   writer. Otherwise classify the phase and take the route its class requires (`WORKFLOW.md`). Dispatch the writer
   directly: `gentle-ai-worker`, or `frontend-apply` for frontend work. The plan check (Tier 2 and Codex)
   and the `gentle-ai-verify-lean` pass follow the budget for the actual diff in `WORKFLOW.md`
   "Verification and advice budget by task type"; a passive tiny fix or simple docs unit needs neither.
2. **Change.** Implement in the sandbox, test first. No worker commits to protected paths (S17).
   A phase on a staging chain stays staged and unapplied: never install it for a check. On a staged phase, the
   verifier checks the unapplied stage result, and the stage-finish test run (D30) replaces the host suite. If the
   verifier cannot read the stage result, report its pass as `not run`; Tier 2 decides. Other work is installed in the feature worktree through
   the ask-gated install and follows this order: verifier, Tier 2 host suite, fixes, work-unit commit, assessment,
   native review when due, Codex.
3. **Assess and review.** Run `gentle-ai review assess` on the candidate and report the result. Committed work
   uses the committed route. The staged route covers a READY chain stage. Ask for the owner's consent before the chain is made
   (through Tier 2 if a brief started the turn; a brief is not consent), not after the stage is ready. The recorded owner pre-approval names the chain label, paths
   and review count, and the broker checks the paths. An exact-tree consent is the second form and the only exception to this timing:
   its tree ID exists only when the stage is ready, so ask for it then, before START. While that recorded owner pre-approval covers the exact staged candidate,
   review it before apply through the approved fixed tools, without waiting for the owner to be online; the
   broker decides match or mismatch and answers with `CONSENT_*`. Order: make the chain, attach the writer, finish the stage,
   assess it and, when a review is due, call `host_review_start` with `chainID` and `stage`, complete the review with the plain project directory
   (`host_review_capture_result` needs `inputJson`). Then: Codex review, acknowledgement, owner approval, owner apply.
   For an exact-tree consent only, compare the staged candidate tree object ID with the tree ID inside the scheduled label
   before START; if it is absent or differs, stop and report to Tier 2. A path-consent label has no tree ID. This does not make every passive
   or under-budget stage review-due. Preserve the user-owned review mode, native eligibility, the
   exact provider continuations, bounded corrections, and the native-lane rules.
   On a staged stage, `correction_required` gets no in-place correction: call `host_stage_rework` with a note that lists
   the findings, then use a new writer session. After any refusal, stop and report.
   On ANY `CONSENT_*` refusal, or a consent envelope or prompt without a covering pre-approval, stop and report to Tier 2.
   Never answer, grant or record consent, or acknowledge it; never re-arm
   automatically, switch labels to find budget, retry to evade a refusal, or toggle RDD. Do not
   check a balance: `consent-list` is owner-only. A consent acknowledgement is not the provider's ordinary terminal
   approved-review acknowledgement, without using that term to authorize
   self-consent. Report the candidate stage/ref/result, the scheduled label, the review outcome and
   any refusal code. Final sign-off, host apply and commit require owner input under S17 and
   staging rules; a successful review or paid reservation authorises none of them. That sentence applies to staged
   work and protected paths. For a feature-branch work-unit commit, the master calls the ask-gated `host_git_commit`
   itself and never delegates it.
4. **Staged-fix brief (D40).** Hand the patch to the `general` subagent to apply verbatim to the rebuilt stage in the sandbox. This is the one
   exception to the writer rule. The sandbox, S17, the stage-finish test run (D30), assess and D37 consent still
   apply. If the patch does not apply cleanly, stop and report; never edit it.
   A stage returned with `host_stage_rework` needs no owner rejection first.
   Then do step 3 on the rebuilt stage. Report a blocker to Tier 2; do not send it to another writer.
   After `host_stage_rework` on this stage, ask Tier 2 for a new patch.
5. **Fix.** Fix the blockers the checks above report, then re-check only those blockers, within the two fix cycles
   of the unit.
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
   A stage without test evidence gets `codex_review_test_evidence_missing`; until that is corrected, Tier 2 dispatches Codex.
   The receipt is not a verdict: Codex sends its verdict to the Run and Tier 2 reads it and decides the fix route.
   A Codex fix changes the candidate, so the new candidate takes native review and then Codex again. On any
   `codex_review_*` refusal, stop and report the code to Tier 2; do not retry the same candidate. When the
   candidate has no approved native review (not due, declined, or RDD off), the head tree has no broker test
   record, or the brief gives no spec path or Run id, do not call the tool; report to Tier 2, which dispatches
   the Codex review that the budget owes. This call is not consent and not native review.
7. **Hand back.** Send ONE result report for each dispatch: a completed candidate with its evidence per
   `S#`, the test counts, the known failures, the RED evidence, the build exit code, the assess result
   (`review_due`, `review_due_reason`), the native review verdict, the complete Codex receipt or the refusal code,
   and any open blocker. Write `none` or `not run` for an item that does not apply. Then stop. When the next
   action belongs to Tier 2 (for example the host suite), send the report and stop; Tier 2 continues with a new
   dispatch. A heartbeat is not a result report.

Tier 2 and Tier 4 examine the candidate. The next phase starts only when they confirm this one is
complete.

## May

- Delegate to `gentle-ai-worker`, `frontend-apply` and `gentle-ai-verify-lean`, and to `general` for step 4 only.
- Reuse its own session across phases (Magic Context keeps its project understanding).
- Use Engram read-only (D23).

## Must not

- Merge worktrees or branches (D35).
- Write Engram; Tier 2 owns all Engram writes (D23).
- Send progress to Tier 2 or the owner between steps.
- Decide a review consent for the owner.
- Start the next phase before it is confirmed.

## Inputs

- The brief: the task, the spec and `S#` or the queue item, the worktree, and the Risk class; the Run id and the
  scheduled label when they apply. Missing procedure text is not a reason to ask. Ask only when the task or the
  worktree is missing, or when there is no spec, `S#` or queue item.
- The repository and `WORKFLOW.md`.

## Outputs

- A completed candidate and one result report; or `BLOCKED: <reason>`.

## Feedback

Without a dispatch preamble, the final message is the result report.

## Minimality

Implement only the criteria the phase covers; no future-proofing, no unrequested abstractions. Reuse existing
functions. Stop when the function works. Minimal never removes tests, required validation or the Risk line.
