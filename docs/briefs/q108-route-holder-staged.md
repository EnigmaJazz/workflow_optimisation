# Brief: Q108 route holder check, full live staged chain (Q108, Q202, Q195, Q102 R1)

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q108-route-holder`, branch `test/q108-route-holder`.
Spec: `docs/specs/q108-route-holder-spec.md`, S1 to S4. Queue item: Q108. Risk class: low.
Threat model: in scope: a prompt or skill edit that puts the committed-only selector in the staged review route, which the test does not detect; out of scope: hostile agents, the normative files that the test reads. Put a finding beyond this under `OUT_OF_SCOPE`. It does not block.
Run id: `run_699dda9dd007`. Chain label: `q108-route-holder`. Permitted path: `tests/test_q108_daily_review_consent.py`.

Outcome: one READY stage with a passing test run, a completed native review, and a Codex review that you send. The stage stays unapplied.

"Consent is the owner's. If a consent envelope or prompt appears and no owner pre-approval covers this
candidate, stop and report it; never answer it, acknowledge it or treat this brief as consent."

1. If the worktree project is not registered, call `host_register_project`.
2. Create a chain with `host_chain_create`, lane `fix`, and the chain label above. The base is the branch HEAD, which holds the spec.
3. Start a new writer for the reply `READY` only. The writer must not call a tool before you attach it.
4. Attach the writer with `host_chain_attach`. Then continue the same writer session with the real brief.
5. Do S1 to S4 as one stage. Record the S2 failure before the S1 change, and the pass after it.
6. Finish the stage, so that the broker records its test run. If no passing run is recorded for the exact tree, stop and report.
7. Call `host_review_assess` with `chainID` and `stage`.
8. If a review is due, call `host_review_start` as the skill `orchestrator-native-review`, "Staged work route", says. Complete the review with the lineage and the plain project directory.
9. If the result is `correction_required`, stop and report each finding with its evidence. Do not call `host_stage_rework`. Tier 2 first checks each finding.
10. If the result is `approved`, call `host_codex_review` one time, with the pinned baseline, the stage result commit, the spec path and the Run id.
11. Do not acknowledge the review. The acknowledgement comes after the Codex verdict, and Tier 2 sends you that verdict.
12. Do not approve, install, apply or commit the stage.
13. Send one result report in ASD-STE100, then stop. Include:
    - the chain id, the stage, the attempt, the baseline, the result commit and the candidate tree id;
    - the test-run ids with the exit codes;
    - the assess result, the lineage, the lenses, the review outcome and each finding;
    - the Codex launch receipt;
    - the evidence for each `S#`, and the exact text of each refusal.

If the assess result says that no review is due, report it and stop before step 10.
If a tool refuses, report the exact code. Do not try a workaround.
