# Q182 U3 review 1: read-only status capture for the readability dispatch

Repository: workflow_optimisation. Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q73-review.
Lineage review-d9dc8d39a643d727 (state reviewing). Read-only. Do not dispatch any lens. Do not start, recover, reopen or abandon.

Facts: at 17:56:24 UTC the relay refused the readability dispatch with reviewer_relay_frame_refused, before a reviewer
session existed. Hypothesis, not proved: the readability dispatch claim of this lineage was used at 14:15 and is one-shot.

Outcome: find out from gentle-ai how this lineage gets a new provider-issued readability dispatch.
1. Run host_review_status with --base-ref 97f50e27681160de124fb059a948b7902ff2a3cd --committed-only --agent=opencode,
   contract gentle-ai.review-integration/v2, with action eligibility and next transition if the tool accepts them.
2. Write the complete status JSON, unedited, to odd/review-evidence/q182-u3-c1-status-<UTC time>.json in the worktree.
   Do not commit it.
3. From that JSON, report: the action, the readability lens slot state, any claim, nonce, attempt or expiry field for
   the readability dispatch, and every eligible action with its reason.
4. Report which gentle-ai operation issues a new readability dispatch for this lineage, if the JSON or the
   gentle-ai help names one. Report if that operation needs maintainer or owner authorization.

Consent is the owner's. If a consent envelope or prompt appears, stop and report it. Never answer it.
Report: the file path, the exact UTC time of the status call, and items 3 and 4. Write in ASD-STE100.
Threat model: in scope: a review that cannot finish. Out of scope: hostile actors.
