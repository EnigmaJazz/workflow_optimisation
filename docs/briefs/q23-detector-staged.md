# Brief: Q23 detector, first live staging chain (Q108)

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q23-detector`, branch `test/q23-detector`.
Spec: `docs/specs/q23-detector-spec.md`, S1 to S4. Queue item: Q23. Risk class: low.
Threat model: in scope: an order to use the suspended tracker mirror that the test does not detect; out of scope: hostile agents, the normative files that the test reads.
Run id: `run_699dda9dd007`.

Part A, live checks of new tools:

1. Call `host_service_logs` one time for the sandbox broker service with a small line limit. Report if it returns lines.
2. Ask Tier 2 one question with `host_orca_report` type `ask`: "Which chain label do I use?" Then read the answer with `host_orca_report` type `read_reply`. Follow the tool description. If there is no answer yet, continue with part B up to step 1 and read again. Use the label from the answer.

Part B, a staged phase. The base is the branch HEAD, which holds the spec.

1. Create a staging chain with `host_chain_create`, lane `fix`, and the label from the answer.
2. Follow the order of use in the tool description: start the writer for the reply `READY` only, attach it, then continue the same writer session with the real brief.
3. Do S1 to S4 as one stage. Run the affected test file in the sandbox.
4. Finish the stage, so that the broker records its test run. Do not install or apply the stage.
5. Read the chain status. Run the verifier and `gentle-ai review assess` as your contract says.
6. Do not start the native review in this dispatch. The owner must first record consent for the exact candidate tree.
7. Send one result report, then stop. Include: the result of each check in part A, the chain id, the stage and attempt, the stage ref, the base and result commits, the candidate tree id, the test-run ids with exit codes, the assess result, and the evidence for each `S#`.

If a tool refuses, report the exact code. Do not try a workaround.
