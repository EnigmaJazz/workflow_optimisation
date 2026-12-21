# Q108 W1 port: Codex review fixes (R-codex-1)

Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q108-w1-port, branch feat/q108-w1-port, head 73904b34.
Risk: high (native-review consent contract). Threat model: in scope: a confused agent starts native review on content the owner did not approve, or treats its own label as consent. Out of scope: hostile local user, compromised broker, root. Broker tree-id enforcement is sandbox Q196.

Codex verdict CHANGES (dispatch ctx_5b63507e417a). Fix these in one work-unit commit:

1. BLOCKER: overlay.md:162-164,226,274-276 asks for both committed-only assessment and review of the exact staged tree. Separate the two routes. For an approved stage that waits for apply, review the exact staged tree before apply (D37, docs/specs/multi-tier-orchestration.md:116-118). Use committed-only assessment only for committed work.
2. BLOCKER: base.md:133 sends a START or STATUS refusal to the RDD-off fallback. Exclude every CONSENT_* refusal from that fallback, so a CONSENT_* refusal stops and reports (as overlay.md:278 and roles/tier-5.md:26-30 say).
3. Classify the new "never" rule in normative-ledger.md (lines 3-8 classification, line 129).
4. Add regression tests in tests/test_q108_daily_review_consent.py that fail when both conflicting instructions are present (staged vs committed-only; CONSENT_* vs RDD-off fallback). Include a positive control.

Run: python3 -m unittest tests/test_q108_daily_review_consent.py tests/test_orchestrator_prompt_source.py
Then native review of the fix commit (owner consent through the host prompt), then send the diff to Codex. No merge, deploy, derive or restart.
