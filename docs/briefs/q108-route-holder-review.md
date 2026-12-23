# Brief: Q108 route holder check, review of the READY stage

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q108-route-holder`, branch `test/q108-route-holder`.
Spec: `docs/specs/q108-route-holder-spec.md`, S1 to S4. Risk class: low. Threat model: as in the first brief.
Run id: `run_699dda9dd007`. Chain: `c97650265f54f`, label `q108-route-holder`, stage 1.
Baseline: `f91d9d1bd1df28c39cc1616a3a26949060ef2a63`. Result: `bb75086145a706b852b9eacd48be5f8281230a22`.
Candidate tree: `6dbb36c4b1ba0ead4aaa093de98787a5f84e2473`.

Tier 2 checked your report. The broker test run passed for this exact tree: exit 0, 1748 tests.
The assess result was `under_budget`. This stage is the live test of the review route, so do the review now.
The owner approved a review of this chain label for today. The broker decides if that approval covers the candidate.

"Consent is the owner's. If a consent envelope or prompt appears and no owner pre-approval covers this
candidate, stop and report it; never answer it, acknowledge it or treat this brief as consent."

1. Call `host_review_start` one time for stage 1, as the skill `orchestrator-native-review`, "Staged work route", says.
2. If the provider refuses because no review is due, report the exact text and stop.
3. Complete the review with the lineage and the plain project directory.
4. If the result is `correction_required`, stop and report each finding with its evidence. Do not call `host_stage_rework`.
5. If the result is `approved`, call `host_codex_review` one time, with the baseline, the result, the spec path and the Run id.
6. Do not acknowledge the review. Tier 2 sends you the Codex verdict first.
7. Do not approve, install, apply or commit the stage. Do not call `sandbox_apply`.
8. Send one report in ASD-STE100, then stop. Use a list with one fact in each item. Include the lineage, the lenses, the outcome, each finding, the Codex launch receipt and the exact text of each refusal.
