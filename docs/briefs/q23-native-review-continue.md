# Brief: Q23 detector, continue the staged native review (Q108, Q201, Q204)

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q23-detector`, branch `test/q23-detector`.
Spec: `docs/specs/q23-detector-spec.md`, S1 to S4. Queue item: Q23. Risk class: low.
Threat model: in scope: an order to use the suspended tracker mirror that the test does not detect; out of scope: hostile agents, the normative files that the test reads.
Run id: `run_699dda9dd007`. Chain: `cff0066b6a86f`, label `q23-detector-2`, stage 1. Lineage: `review-519c797fd5483fbd`.

Outcome: a completed native review of the READY stage 1 on this lineage. The stage stays unapplied.

Changes since your last turn: the cause of `reviewer_relay_frame_refused` is corrected and live (Q204). The V2 server and the broker restarted. The lineage is open and holds no lens result.

1. Read `host_chain_status`. Compare the candidate tree with `4117325b06fb99d447dd9b98562593215671f0de`. If it differs, stop and report.
2. Read `host_review_status` with the lineage and the plain project directory. Follow the next transition that it gives.
3. Do not call `host_review_start`. A new start uses a new owner consent.
4. Start the two lens Tasks again, `asi-review-readability` and `asi-review-reliability`. Then complete the review as the skill `orchestrator-native-review` says, "Staged work route".
5. If the result is `correction_required`, do not call `host_stage_rework`. Report the findings and stop.
6. Do not call `host_codex_review`. Do not install, apply or commit the stage.
7. Send one result report, then stop. Include: the lineage, the lenses, the review outcome, each finding, and the exact text of each refusal.

The missing D30 test run of this stage is known. Do not correct it in this dispatch.
If a tool refuses or a prompt asks for consent, stop and report the exact code. Do not try a workaround.
