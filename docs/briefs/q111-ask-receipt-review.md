# Q111 question receipt of the current Orca CLI: Codex review of the staged diff

Review the staged, uncommitted diff `git diff --cached` in the worktree
`~/ai-workspace/worktrees/agent-sandbox-integration/q111-ask-receipt` (branch `fix/q111-ask-receipt`, base `444950ee`).
Tier 2 (Claude Code) wrote this diff under the owner rule until 25/12/26. There is no Tier 5 report. This brief has the evidence.

Outcome: when an OpenCode master sends a question with `host_orca_report` `ask`, the broker reports `awaiting_reply`. With Orca CLI
1.4.273 the broker reports `unconfirmed`, although Orca has the question. The master then reports that delivery is unknown.

Cause: a new question now returns at once, with a new receipt shape. The default JSON reply is also a concise view.

Live receipt (Tier 2, 22/12/26, `ask --timeout-ms 60000 --json --full`, exit code 0):

```json
{"id":"4fc07b49-f6bb-4995-b6bb-d6a88924e182","ok":true,"result":{"answer":null,"messageId":"msg_05d3709cedbc","threadId":"msg_05d3709cedbc","pending":true,"timedOut":false,"cancelled":false,"connectionLost":false,"next":"End your turn; Orca wakes you with the answer.","mutation":{"requestId":"1634fb82-8849-414e-8474-9e5aa17f9bf9","replayed":false}},"_meta":{"runtimeId":"f8d28b0d-6e5a-4dc8-8af4-4550ced2c61f"}}
```

Without `--full`: `{"ok":true,"result":{"messageId":"msg_4b754fd82a74","pending":true,"next":"End your turn; Orca wakes you with the answer."}}`

- S1: the `ask` argv has the broker-owned literals `--full --json`. The caller cannot add or choose a flag.
- S2: `parseOrcaAskResult` accepts the exact at-once key set as `pending`, and refuses all other key sets that contain `pending`.
- S3: exit code 0 with the at-once receipt gives `awaiting_reply`, `delivered: true` and `answered: false`. Exit code 1 with
  it gives `unconfirmed`.
- S4: the older deadline and answered shapes keep their behaviour. No path changes a pending receipt into an answer.
- S5: `docs/config-manifest-host-tools.md` agrees with the code. The tool description in
  `opencode/plugins/lib/tool-specs-host-ops.ts` stays correct without a change.

Risk class: medium (a broker tool contract that masters use)
Threat model: in scope: a false `delivered`, a false `answered`, a question sent two times, a flag that the caller controls;
out of scope: a hostile Orca CLI or local user, enterprise threats.

Evidence:

- RED before the code change: 5 failures of 67 tests in `orca-report.test.ts`. GREEN: 135 tests pass in `orca-report`,
  `sandbox-tool-contract`, `broker-client`, `orca-codex-review` and `operations-parity`.
- The new parser accepts the live receipt above. The parser on `master` refuses it with `unexpected result key 'pending'`.
- The full broker suite runs now at umask 0002 and 0022. Tier 2 checks the result before the owner commits.
- Not done: a live answer to an OpenCode master. Tier 2 does that test after the deploy.

Do not edit, commit, run tests or build. Do not send a question for the missing Tier 5 report. Return a verdict for each `S#`,
then `PASS` or `FLAWS_FOUND`, findings with `file:line` and a SECURITY section. Put findings beyond the threat model under
`OUT_OF_SCOPE`.
