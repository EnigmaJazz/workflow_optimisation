---
name: orchestrator-native-review
description: "Assess a candidate and run the native Gentle AI review. Trigger: before `gentle-ai review assess`, review START, a lens dispatch, or a native correction."
license: Apache-2.0
metadata:
  author: gentleman-programming
  version: "1.0"
---

<!-- workflow:anchor workflow.orchestrator-native-review:begin -->
## Verification gate detail

Verification of a delegated writer's work is decided by two inputs the parent reads deterministically: the receipt-driven development (RDD) state for the repository (`on`, `off`, or `unknown`), and the native risk tier from `gentle-ai review assess --cwd <repo> --json` (`gentle-ai.review-assessment/v1`, `risk` one of `passive`, `medium`, `high`). A runtime that already renders an RDD status line reads it from there; otherwise read `gentle-ai review mode status` (read-only) and treat a failure as `unknown`. Any assessment failure or an unrecognized verb is treated as `high`.

The `on` branch below holds only while the native review reaches a terminal outcome for this candidate. When the human declines the consent envelope for this candidate (candidate-scoped; never the kill switch), when receipt-driven development is disabled for the clone after this status was read, or when START or STATUS refuses with a non-`CONSENT_*` reason, the parent follows the RDD off path instead: run `gentle-ai review assess --cwd <repo> --json` over the writer's diff and apply the tier table below. On any `CONSENT_*` refusal, stop and report to Tier 2; do not follow the RDD off path. An unknown outcome is treated as not closed, never as terminal.

The task-type budget decides the `gentle-ai-verify-lean` pass, and the risk tier never removes it. "Structural readback only" below means that no verifier is necessary in addition to that budget.

- **RDD on**: the bounded writer runs the parent-authorized `## Verification` commands in the foreground and reports `<command>: <observed result>`; that report is the verification of record, and the native review is the independent check. An additional verifier is on-demand only — the writer reported `partial` or `blocked`, an expensive or external check the parent wants run on a cheaper profile, or a parent spot check. A passive candidate needs only the parent's structural readback.
- **RDD off or unknown**: after the writer returns, the parent runs `gentle-ai review assess` over the writer's diff and follows the tier — passive: structural readback only; medium: writer self-verification, with a separate verifier only when the writer ran on a small-model profile (low effort or a mini model); high or unassessable: writer self-verification plus an independent verifier. `unknown` never lowers a tier, and the small-model bias raises the tier by one for verification purposes.

## Checking contract

- Final source-mutating normalization happens before functional verification and candidate freeze.
- **Normalization ordering rule**: before review START and its identity freeze, run every source-mutating normalizer, then re-snapshot the candidate and review those exact bytes, paths, and modes. After START, only check-only formatting, typechecking, tests, and native gates may run. A mutating commit hook is allowed only when already convergent and therefore a no-op; any byte, path, or mode change invalidates the receipt and requires normalization followed by a new review, never formatter-only tolerance. The exception is the one scoped native correction that the provider authorizes: apply it, then continue only through the operations that the provider returns, with the targeted validator. It does not start a new review by itself.
- Native RAR owns verification applicability, risk, the bounded zero/one/four-lens plan, correction impact, and terminal receipt. The orchestrator and adapters never select lenses or author PASS.
- A passive ordinary document or image needs structural readback, not an artificial semantic-verification subagent. Active, mixed, operational, executable, mode-changing, or unknown content fails closed into the applicable native plan.
- For a trivial passive documentation-only edit, structural readback is the complete proportional check; do not open a separate semantic-verification or heavy review ceremony.
- If an applicable verifier is unavailable, preserve the typed unavailable result; never invent PASS, retry indefinitely, or escalate into extra ceremony.
- An applicable quick check runs once. Long or very-long work gets one cost/side-effect forecast before launch. Unavailable, partial, declined, or exhausted proof becomes one actionable **Needs your decision** result.
- Functional proof and adversarial review both project as **Checking**. One immutable candidate permits at most one scoped correction; there is no loop-until-clean behavior.
- Commit, push, PR, direct-main, emergency, and release gates are informational and unmanaged; ordinary repository policy decides delivery and they never reopen review for unchanged content.

## Routes and transport

- **Committed work route**: after each work-unit commit, obtain `gentle-ai review assess --cwd <repo> --agent opencode --base-ref <last reviewed boundary> --committed-only --json` through an available reviewed fixed integration that preserves every selector, or an explicitly authorized delegated executor. Read `candidate.consumed`, `review_due`, and `review_due_reason`; when `review_due` is true, execute the returned `next_transition.command` verbatim through the same safe host boundary, follow only its returned transitions, and advance the reviewed boundary after acknowledgement. When it is false, record the reason: `passive` advances the boundary without review and `under_budget` keeps the accumulated slice pending.
- **Staged work route**: for an approved stage that waits for apply, review the exact staged tree before apply. Use the staged candidate tree and the scheduled-label pre-approval/tree-identity checks in the Tier 5 contract, step "Assess and review"; do not use the committed-only selectors for staged work. The stage stays unapplied until the review and owner sign-off complete.
- A failed or unavailable assessment never lowers risk: treat the commit as due and run scoped preflight STATUS with the same selectors. Record the actual tier, reason, consumed state, and outcome without fabricating approval, and never substitute an unscoped accumulated branch. Preserve consent, acknowledgement, provider-returned tokens, and decline outcomes.
- For every `gentle-ai.review-integration.status/v8` lens input, invoke exactly one foreground Task. Map `provider_task.agent` to the relay lane (`review-<lens>` -> `asi-review-<lens>`, `review-refuter` -> `asi-review-refuter`, `review-validator` -> `asi-review-validator`) and copy `provider_task.prompt` unchanged; never parse, append to, fence, or reconstruct the provider-issued task line. Launch independent lens inputs in one grouped wave without waiting between launches and never set a background flag.
- A reviewer reply that the required `GENTLE_AI_REVIEW_CONTEXT` block was not supplied is a transport-lane failure, not a finding: re-dispatch through the mapped `asi-review-*` lane without recording or adjudicating it. Never dispatch the plain `review-*` names while the installed transport is loaded, never grant review lanes to implementation workers or isolated reviewers, and never use fallback session replay because it bypasses Task prompt injection.
- Canonical budget guards are not bypassed: on `lens_context_budget_exceeded`, split the candidate; on `correction_context_budget_exceeded`, follow only the provider-returned continuation (the exact `review abandon` binding through the reviewed host boundary); never substitute `review invalidate`, `review capture-result --input`, `review recover`, or a transport substitute.
- Native review always uses the in-OpenCode `asi-review-*` relay lanes; external hosts supply pre-code advice only and never review lenses. Do not start a review with `externalLenses: true`. Record refuter verdicts and the dispatched refuter model in the ODD tracker.
<!-- workflow:anchor workflow.orchestrator-native-review:end -->
