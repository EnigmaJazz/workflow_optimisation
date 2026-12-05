# Q182 lean-route evidence (05/12/26)

Source: OpenCode V2 `session_v2` table (`~/.local/share/opencode-v2/data/opencode/opencode.db`, read-only),
sessions by agent, 14 days before and 7 days after the lean rule (28/11/26 12:00 UTC). Cross-checked
with `~/orca/STATE.md` and `~/orca/STATE-sandbox.md`.

| Agent | 14–28/11 | 28/11–05/12 | Input tokens after (M, incl. cache read) |
|---|---:|---:|---:|
| gentle-ai-worker | 35 | 42 | 2211.9 |
| gentle-ai-verify-lean | 0 | 24 | 280.7 |
| pm-odd | 59 | 31 | 60.7 |
| gentle-orchestrator | 27 | 17 | 452.1 |
| planner | 110 | 13 | 21.0 |
| odd-apply | 172 | 8 | 236.2 |
| gentle-ai-verify (Sol) | 42 | 5 | 10.3 |
| all `advisor-*` | ~440 | 29 | ~18 |
| planner-evidence | 15 | 1 | 0.8 |
| gentle-ai-verify-routine | 6 | 0 | 0 |
| all `asi-review-*` | 140 | 0 | 0 (native review broken, Q178; not a lean effect) |

## Findings

1. **Adoption.** Both repositories run lean. Writes moved from `odd-apply` to one `gentle-ai-worker`; verification moved to `gentle-ai-verify-lean`. The 5 Sol-verifier sessions were all sandbox 2b-1/2b-2 on 29/11, before the sandbox lean rule.
2. **Delivery.** Workflow: Q184 S0a, S0b-1, S0b-2, S1a U1–U4, S2, S3, Q185. Sandbox: Q178 S2A-2b-3 to 3b-1. Faults were found by the Tier 2 host suite and Codex diff review. Blockers were broker install refusals and service restarts, not the lean route.
3. **PM hop is overhead.** `pm-odd` ran 31 sessions (61 M input tokens) as a pass-through only, because the deployed guard blocks the orchestrator from dispatching a writer.
4. **Planner and advice.** After 29/11 the sandbox ran no planner and no advisor and still delivered. The workflow repository still ran planner + advisors (13 + 29 sessions) only because Tier 2 briefs required advice. Advisors found small items (F-U4-1 test guard, U1 advisory items, S2 plan points C5–C9); Codex and the host suite are the other checks.
5. **Lean verifier gap.** One verify-lean PASS (Q184 S0b-1) missed a host test failure (t3) that the Tier 2 host suite found. The verifier does not run the full suite; the host suite stays a required step.

Conclusion: lean is successful. Q182 can proceed: orchestrator dispatches the writer directly, PM layer, planner and advisor seats removed. Native review (`asi-review-*`, `review-*`) stays (owner 27/11/26).
