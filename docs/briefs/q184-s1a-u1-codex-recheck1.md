# Codex recheck 1: Q184 S1a U1, rollback rows only

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41): IN SCOPE - loss of V2's working rollback point. OUT OF SCOPE - hostile actors, multi-user,
symlink aliases. Findings beyond it go under OUT_OF_SCOPE.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean, HEAD ff3080f, uncommitted. Do not run
tests or edit. Your P1 (msg_1db416526f2f) is addressed by Tier 2 in exactly two table rows:
docs/upgrades/opencode-v2-operations.md "| The whole stack |" (Rollback section) and
docs/upgrades/opencode-v2-cutover.md "| V2 misbehaves after a deployment |" (Recovery section). Facts: derive runs
from ~/ai-workspace/workflow_optimisation-main; the health plugin hashes the verifier at
~/ai-workspace/workflow_optimisation/verify-workflow.sh (workflow-health-check.ts:84) and runs on V2 only with
WORKFLOW_HEALTH_CHECK_V2=1 (:309); no known-good CLI version is recorded anywhere except prefix/package.json.
Nothing else changed since your review.

Is P1 closed by these two rows? Verdict APPROVE or CHANGES REQUIRED (exact replacement text). Under 150 words.
