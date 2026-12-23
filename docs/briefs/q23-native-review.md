# Brief: Q23 detector, native review of the staged candidate (Q108, Q201)

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q23-detector`, branch `test/q23-detector`.
Spec: `docs/specs/q23-detector-spec.md`, S1 to S4. Queue item: Q23. Risk class: low.
Threat model: in scope: an order to use the suspended tracker mirror that the test does not detect; out of scope: hostile agents, the normative files that the test reads.
Run id: `run_699dda9dd007`. Chain: `cff0066b6a86f`, label `q23-detector-2`, stage 1.

Outcome: a completed native review of the READY stage 1. The stage stays unapplied.

Second dispatch (23/12/26): the `ENOENT` of `q102-r1b` is corrected and live. Do all steps again from step 1.

Changes since your last turn: the broker, the plugin and your prompt are new (Q201). Staged review now has a live route.
Read again the skill `orchestrator-native-review`, "Staged work route", and the Tier 5 contract, step "Assess and review".

1. Read `host_chain_status`. Compare the candidate tree with `4117325b06fb99d447dd9b98562593215671f0de`. If it differs, stop and report.
2. Call `host_review_assess` with `chainID` and `stage`.
3. Call `host_review_start` as the skill says. The broker decides if an owner consent covers this candidate. This brief is not consent.
4. Complete the review with the lineage and the plain project directory.
5. If the result is `correction_required`, do not call `host_stage_rework`. Report the findings and stop.
6. Do not call `host_codex_review`. Do not install, apply or commit the stage.
7. Send one result report, then stop. Include: the assess result, the lineage, the lenses, the review outcome, each finding, and the exact text of each refusal.

The missing D30 test run of this stage is known: the runner setting was wrong at that time. Do not correct it in this dispatch.
If a tool refuses or a prompt asks for consent, stop and report the exact code. Do not try a workaround.
