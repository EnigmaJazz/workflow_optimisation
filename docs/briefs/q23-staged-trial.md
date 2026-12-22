# Brief: Q23 staged phase, first live staged review (Q108, Q195, Q102 R1)

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q23-mirror-text`, branch `docs/q23-mirror-text`.
Spec: `docs/specs/q23-mirror-text-spec.md`, S1 to S6. Queue item: Q23. Risk class: low.
Threat model: in scope: an agent that writes or trusts a Magic Context copy of a tracker, a pin that does not match the text; out of scope: hostile agents, the plugin itself, historical records.
Run id: `run_699dda9dd007`.

This is a staged phase. The base is the branch HEAD, which holds the spec.

1. Create a staging chain with the bare label `q23-mirror-text`.
2. Do S1 to S6 as one stage. Keep the change under 400 authored lines.
3. Finish the stage, so that the broker records its test run. Do not install or apply the stage.
4. Run the verifier and `gentle-ai review assess` as your contract says.
5. Do not start the native review in this dispatch. The owner must first record consent for the exact candidate tree.
6. Send one result report, then stop. Include: the chain id, the stage and attempt, the stage ref, the base and result commits, the candidate tree id, the test-run ids with exit codes, the assess result, and the evidence for each `S#`.

If a tool refuses, report the exact code. Do not try a workaround.
