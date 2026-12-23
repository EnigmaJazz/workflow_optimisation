# Brief: Q108 route holder check, rebuild of stage 1 after the owner rejection

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q108-route-holder`, branch `test/q108-route-holder`.
Spec: `docs/specs/q108-route-holder-spec.md`, S1 to S4. Risk class: low. Run id: `run_699dda9dd007`.
Chain: `c97650265f54f`, label `q108-route-holder`. Permitted path: `tests/test_q108_daily_review_consent.py`.
Threat model: in scope: a prompt or skill edit that puts the committed-only selector in the staged review route, which the test does not detect; out of scope: hostile agents, the normative files that the test reads. Put a finding beyond this under `OUT_OF_SCOPE`. It does not block.

The owner rejected attempt 1 of stage 1 (result `bb75086145a706b852b9eacd48be5f8281230a22`) for one Codex finding on S4:
the new selector check also finds the unlabelled line. Thus `test_positive_control_missing_route_labels_is_detected` passes when the missing-label check is disabled.

Outcome: a new READY attempt of stage 1 with a passing test run, a completed native review, and a Codex review that you send. The stage stays unapplied.

"Consent is the owner's. If a consent envelope or prompt appears and no owner pre-approval covers this
candidate, stop and report it; never answer it, acknowledge it or treat this brief as consent."

1. Read the chain status. If stage 1 is not rejected, stop and report.
2. Start a new writer for the reply `READY` only, with no tool call. Attach it to stage 1 with `host_chain_attach`. Then continue the same writer with the real brief.
3. The writer makes the same change as attempt 1 (diff `f91d9d1bd1df28c39cc1616a3a26949060ef2a63..bb75086145a706b852b9eacd48be5f8281230a22`) and one correction: in the missing-label test, assert that a conflict contains `committed-only selector with staged marker lacks: `.
4. The writer proves the correction. With the missing-label check disabled, that test fails. With the check restored, all tests in the file pass.
5. The writer finishes the stage. It does not call `sandbox_apply`. If no passing run is recorded for the exact tree, stop and report.
6. Call `host_review_assess`, then `host_review_start` one time for the new attempt, as the skill `orchestrator-native-review`, "Staged work route", says. Tier 2 asks for this review also if the result is `under_budget`. If the provider refuses, report the exact text and stop.
7. If the result is `correction_required`, stop and report each finding with its evidence. Do not call `host_stage_rework`.
8. If the result is `approved`, call `host_codex_review` one time with the new baseline and result commits, the spec path and the Run id.
9. Do not acknowledge the review. Do not approve, install, apply or commit the stage.
10. Send one report in ASD-STE100, then stop. Do not wait for the Codex report. Include the attempt, the baseline, the result, the tree, the test-run id with the exit code, the lineage, each finding, the Codex receipt, the evidence for step 4 and the exact text of each refusal.
