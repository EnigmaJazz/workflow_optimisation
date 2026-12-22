# Q90-D1 U3c spec: last trims to 48,000 characters

Base: `a1dc72b5` on `feat/q90-d1-lean`. The rules, risk class and threat model of `q90-d1-u3-spec.md` apply, except its list of
sections that do not change: this spec changes Route Loading (C5 only). One commit:
`refactor(prompt): remove the last duplicate rules (Q90-D1 U3c)`.
A quoted text is exact. Base sections change only through sha-bound blocks.

| ID | Location | Change |
|---|---|---|
| C1 | `### Organic Driven Development Is The Default Workflow (MANDATORY)` | Remove the section. In `### ODD protocol`, "in that order." becomes "in that order, without the user asking for a workflow, a plan or task tracking." |
| C2 | `### Identity Contract` | Remove the section. The first bullet of `### Language Domain Contract` becomes "- The active persona and output style control direct conversation with the user only, within the limits of Owner Reporting." |
| C3 | `### Core Role` | Remove the paragraph "Keep synthesis short by default: …". Owner Reporting gives the summary order. |
| C4 | `### Secure Read-only Orchestrator Boundary` | The opening line becomes "The `gentle-orchestrator` is a strictly read-only technical lead." (The Technical-Lead section keeps the removed sentence.) Bullets 3 and 4 become one bullet: "- There is no direct-inline implementation route. Tests, builds, installs, formatters, Git mutation, tracker and router-log writes, and project commands are executor work, except the fixed host tools below." |
| C5 | Route Loading, paragraph "Writer dispatch is direct: …" | "Writer dispatch is direct: no coordinator seat sits between the orchestrator and the writer, whatever the user asks. A tiny fix uses the same writer route, and a read-only request starts no writer." |
| C6 | Lean route paragraph | "to that same writer role, starting a fresh Task session of that same writer role on the installed base, because" becomes "to that same writer role in a fresh Task session on the installed base, because" |
| C7 | Advisory Lifecycle, opening paragraph | "The lean route has no advice phase and no planning seat. Never dispatch an advice or planning seat for a unit." |
| C8 | Advisory Lifecycle, bullet "Codex diff review (Q195)" | "- **Codex diff review (Q195).** Follow the Tier 5 contract, step "Send to Codex": one `host_codex_review` call after the native review approves the post-correction candidate, when the budget of the unit owes it." |
| C9 | Frontend, last two sentences | "A design lane returns its result to the orchestrator and dispatches no writer. The orchestrator dispatches `frontend-apply` (or `frontend-apply-local`) directly as the one writer of the unit, then `gentle-ai-verify-lean`." |
| C10 | Magic Context, Engram bullet | Remove the last sentence, "The orchestrator passes the useful facts in sub-agent briefs." The sub-agent bullet has the rule. |
| C11 | Fixed Host Tools, bullets 2 and 3 | See the text below. |
| C12 | Fixed Host Tools, `host_orca_report` bullet | See the text below. |
| C13 | `workflow-odd-secure/references/odd-and-review.md`, below the title | Add: "The Magic Context mirror is SUSPENDED until its deterministic host tool exists. Do not do a mirror write, readback or hash step in this file. The repository tracker is the record." Change no other line. |
| C14 | Lean route paragraph | Remove "Tier 2 runs the host test suite. Native review follows where the route requires it, then Codex reviews the diff." The Order bullet of the Advisory Lifecycle has the full order. |
| C15 | Fixed Host Tools, bullet "Run a provider-issued lifecycle command only through …" | Remove the bullet. The Read-only Boundary bullet "Provider-issued CLI-shaped lifecycle commands …" has the rule. |

C11:

> - Draft plan documents only through the ask-gated `host_plan_write`; never code or configuration.
> - `host_test_run` is not implemented in the current surface and remains inert until the host tool ships; it never grants authority today and does not relax the delegation rules in this prompt. When it ships, it runs only narrowly defined, pre-registered tests, never arbitrary caller argv, pipes, redirects or shell. A failed or unavailable test run is evidence, never permission to widen authority.

C12:

> - When a turn starts from an Orca dispatch, report to the coordinator only through `host_orca_report`, with the terminal, `taskId` and `dispatchId` from the dispatch preamble. Use `ask` for a question that it must answer (`body`), `heartbeat` during long work (`subject`, `phase`), and `worker_done` exactly once, before the turn ends, when the work is finished, blocked or failed (`subject`, `body`, `outcome`: `succeeded`, `blocked` or `failed`). Always send `worker_done`, also when you told the owner in chat: the coordinator does not see chat. Never invent or guess the identifiers. Without an Orca dispatch preamble, do not call `host_orca_report`.

Acceptance:

- S1: the assembled prompt has 48,000 characters maximum. `PROMPT_CHARACTER_LIMIT` is the actual size. If the size is above
  48,000, commit nothing and report the size.
- S2: each changed or removed sentence has a ledger row. Pins move to the new text in the same commit; no pin is dropped.
- S3: `assembled.md`, the health-check digest and the manifest agree. The affected test modules pass. A derive dry run passes.

Decisions after the first run (48,142 characters):

- C14 and C15 are new.
- C5: split `CANONICAL_COORDINATOR_RULE`. `WORKFLOW.md` keeps the old sentence; the prompt surfaces pin the new one. Both keep
  "no coordinator seat sits between the orchestrator and the writer, whatever the user asks".
- C4: the pin moves to the new bullet. Also pin the core principle in the Always-Delegate section, which keeps the delegation rule.
