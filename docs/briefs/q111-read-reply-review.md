# Codex review brief: read the reply to an Orca question (Q111)

Worktree: `~/ai-workspace/worktrees/agent-sandbox-integration/q111-read-reply`, branch `feat/q111-read-reply`, HEAD `663efe0f`. Review the staged diff (`git diff --cached`, tree `a1b294cbf2a0595bfb3a038929cdf00ff416ee44`). Do not run tests. Do not edit files.

Spec: `docs/specs/q111-read-reply-spec.md`, S1 to S11. `host_orca_report` gains the type `read_reply`, so that a worker without a shell can read the answer to its own question.

Evidence: tests first (11 new tests failed before the change). After it: `orca-report` 82 pass, `sandbox-tool-contract` 26, `sandbox-tools-surface` 6, `broker-client` 9, `tool-admission` 20, all with 0 fail. The full suite did not run yet. The Orca reply format comes from the installed Orca source below `/opt/Orca/resources/app.asar.unpacked/`. It is not captured live.

Round 2. Round 1 (message 2269) gave one SECURITY blocker: after terminal reuse, the resume could return the answer to a settled dispatch. The fix is S11: before the resume, the broker reads the Run inbox and refuses unless exactly one question has the requested id and the live dispatch id. The new tests failed before the fix. A read-only check against the live Orca inbox accepted a question of its own dispatch and refused a question of another dispatch.

Check these points also:
- S11 closes the round 1 blocker, and no path reaches the resume without it.
- The parser stays default-deny, and `ask`, `worker_done` and `heartbeat` keep their behaviour.
- If the receipt names another question, the `answer` field is absent, but the raw redacted `stdout` still shows the receipt text. Say if this is a defect against the threat model.

Risk: high, a contract that workers consume.
Threat model: in scope: a caller that adds a flag or reads for a dispatch that is not live for its terminal handle; a wrong message presented as the answer; an unproven result presented as an answer. Out of scope: hostile Orca output, and a caller that holds the ids of another live worker. Put findings beyond this under `OUT_OF_SCOPE`. They do not block.

Return S1 to S11 as MET or NOT MET, a SECURITY section, `OUT_OF_SCOPE`, and one verdict: PASS or FLAWS_FOUND.
