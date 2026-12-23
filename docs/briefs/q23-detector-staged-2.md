# Brief: Q23 detector, second live staging chain (Q108)

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q23-detector`, branch `test/q23-detector`.
Spec: `docs/specs/q23-detector-spec.md`, S1 to S4. Queue item: Q23. Risk class: low.
Threat model: in scope: an order to use the suspended tracker mirror that the test does not detect; out of scope: hostile agents, the normative files that the test reads.
Run id: `run_699dda9dd007`. Chain label: `q23-detector-2`.

The first trial found two broker defects. Both corrections are live. Do not use the first chain (`c7c601c0fdd66`) or its result.

1. Create a new staging chain with `host_chain_create`, lane `fix`, and the chain label above. The base is the branch HEAD, which holds the spec.
2. Start a new writer for the reply `READY` only. The writer must not call a tool before you attach it.
3. Attach the writer with `host_chain_attach`. Then continue the same writer session with the real brief.
4. Do S1 to S4 as one stage. Run the affected test file in the sandbox.
5. Finish the stage, so that the broker records its test run. Do not install or apply the stage.
6. Read the chain status. Run the verifier and `gentle-ai review assess` as your contract says.
7. Do not start the native review in this dispatch. The owner must first record consent for the exact candidate tree.
8. Send one result report, then stop. Include: the chain id, the stage and attempt, the stage ref, the base and result commits, the candidate tree id, the test-run ids with exit codes, the assess result, and the evidence for each `S#`.

If a tool refuses, report the exact code. Do not try a workaround.
