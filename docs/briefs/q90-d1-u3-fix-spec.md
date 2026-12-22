# Q90-D1 U3 fix spec (Codex seq 2219, all blockers accepted)

Base: `a0ed376e` on `feat/q90-d1-lean`. One commit: `fix(prompt): restore the exact fixed-tool rule and align two references (Q90-D1 U3)`.
The rules, risk class and threat model of `q90-d1-u3-spec.md` apply. The 48,000 maximum applies.

| ID | Location | Change |
|---|---|---|
| D1 | Read-only Boundary, bullet "Provider-issued CLI-shaped lifecycle commands …" | "- Provider-issued CLI-shaped lifecycle commands do not grant shell authority. Run one only through the exact fixed tool that the provider returns or the specifically authorized delegated executor, never through a different tool or a shell substitute; otherwise STOP as blocked." |
| D2 | `orchestrator-native-review/SKILL.md`, "Normalization ordering rule" | After the last sentence, add: "The exception is the one scoped native correction that the provider authorizes: apply it, then continue only through the operations that the provider returns, with the targeted validator. It does not start a new review by itself." |
| D3 | `odd-and-review.md` | In the SUSPENDED note, add the sentence "A missing mirror never blocks a task." Change "Do not mark an ODD task complete if commit or verified mirror is unavailable" to "Do not mark an ODD task complete if the commit is unavailable". |
| D4 | Tests and checker | Add a positive pin for D1 in the test and in `check-runtime-agents.cjs`, and for D2 and D3 in the tests. |
| D5 | Ledger | Correct the C15 row (U3c-12) to name the new D1 text. Change "524 lines" to the actual count. Add rows for D1 to D3. |

Acceptance: RED first for D1 to D4. `assembled.md`, limit, prompt sha, digest and manifest agree. The affected modules and a derive
dry run pass.
