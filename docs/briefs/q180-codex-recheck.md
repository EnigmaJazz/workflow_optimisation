# Codex recheck: Q180 diff, your two P2 findings (msg_1d2e3013af47)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41): as in your diff review (mistakes: wider permissions, policy places disagreeing, weakened
blocks, gentle-ai-verify changed, loosened checks, hand-edited pins, broken rule order). OUT OF SCOPE: hostile
same-user process, compromised account, agent-name forging, multi-user attackers. Findings beyond it go under
OUT_OF_SCOPE, never blocking.

Recheck ONLY your two P2 findings against the UNCOMMITTED diff in
~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean (`git diff eecb071` plus untracked
tests/test_verify_lean.py). Tier 2 fixed both on the host. Do not run tests; do not edit.
1. WORKFLOW.md: a new "Lean-flow verifier trial" paragraph after "Verifier tiers": explicit opt-in in a
   lean-flow brief only, never replaces the routine or high-risk tier by default, a unit owing
   gentle-ai-verify still gets it.
2. tests/test_verify_lean.py: resolved_effect now handles a scalar permission.task and treats the mapping as
   ordered globs, last match wins; new test that every dispatch-capable seat outside the two dispatchers
   resolves to deny; resolver controls (scalar, later glob overriding an exact key, later exact deny).
Tier 2 host: unittest 1226 OK (skipped 1); routing-guard 125 pass; manifest ok; mutation check in a scratch
copy (removing frontend-dev-premium's deny, adding pm-systematic "gentle-ai-*":"ask") fails both ceiling tests.
Output: APPROVE or CHANGES REQUIRED (severity + file:line), OUT_OF_SCOPE list, short SECURITY section.
