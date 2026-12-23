# Brief: Q108 route holder check, third `host_codex_review` call

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q108-route-holder`. Run id: `run_699dda9dd007`. Chain: `c97650265f54f`, stage 1.
Lineage: `review-cf2e7ee2347d8ee0`, approved, not acknowledged. Candidate tree: `6dbb36c4b1ba0ead4aaa093de98787a5f84e2473`.
Risk class: low. Threat model: as in the first brief.

The first two calls were refused because of two broker faults (Q206, Q207), before a Codex launch. The corrections are deployed.
The owner approved one more call.

1. Call `host_codex_review` one time. Use the baseline `f91d9d1bd1df28c39cc1616a3a26949060ef2a63`, the result
   `bb75086145a706b852b9eacd48be5f8281230a22`, the spec `docs/specs/q108-route-holder-spec.md` and the Run id.
2. If the call is refused, report the exact text and stop. Do not call it again.
3. Do not start a new review. Do not acknowledge the review. Tier 2 sends you the Codex verdict first.
4. Do not approve, install, apply or commit the stage. Do not call `sandbox_apply` or `host_stage_rework`.
5. Send one report in ASD-STE100 with the launch receipt or the refusal text, then stop. Do not wait for the Codex report.
6. The review is of this change only: the diff from the baseline to the result.
