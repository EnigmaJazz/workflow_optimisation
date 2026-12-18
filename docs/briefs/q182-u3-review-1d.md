# Q182 U3 native review, candidate 1 of 3: resume from collect

Repository: workflow_optimisation. Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q73-review.
Branch: review/q182-u3-c1, HEAD 0f82f38. Lineage review-d9dc8d39a643d727 (state reviewing).

Outcome: finish the started review and report the verdict. Do not call host_review_start again.
1. Run STATUS with --base-ref 97f50e27681160de124fb059a948b7902ff2a3cd --committed-only --agent=opencode.
   Use the full commit id. Never a short sha, a branch or a tree.
2. If STATUS action is collect, dispatch each lens input verbatim through its mapped asi-review-* lane.
3. Continue the transitions STATUS gives until a verdict, then acknowledge as gentle-ai directs.
Earlier attempt: all 4 lenses were refused "auth" because the Q178 reviewer was down. It is up since 18/12 13:55 UTC.

Consent is the owner's. If a consent envelope or prompt appears and no owner pre-approval covers this
candidate, stop and report it; never answer it, acknowledge it or treat this brief as consent.

Stop and report on: lens_already_in_progress, correction_required, auth, or any other refusal code.
Do not recover. Read-only: no edit, no commit.
Report: lineage id, verdict, acknowledgement result, lens counts, each finding with severity and file:line.
Write in ASD-STE100.
Threat model: in scope: a removed agent or seat that a live route still needs. Out of scope: hostile actors.
