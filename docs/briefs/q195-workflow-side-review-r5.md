# Q108 W1 + Q195: Codex recheck of the consent label text after Q196

Review `git diff 09284ab4..88335330 -- roles tests/test_q108_daily_review_consent.py` in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q195-codex-review-route`. The rest of that range is the merge of `main`
(Q198, already reviewed). You approved `09284ab4` in round 4.

Reason: the sandbox broker now binds chain consent to one candidate tree (Q196, live). The contract is the paragraph
"Q196 — chain consent names one candidate tree" in `~/agent-sandbox-integration/docs/config-manifest-host-tools.md`.
The old text told Tier 2 to put the full label into the chain creation, which the broker refuses, and it said that split
chains share one budget, which is not correct with a tree in each label.

Risk class: high (text of the native review consent procedure)
Threat model: in scope: role text that disagrees with the live broker contract, that lets an agent supply or widen consent, or that makes a correct daily pre-approval fail; a removed or weakened contract test. Out of scope: the broker code, hostile models, enterprise adversaries.

## Acceptance criteria

- S1: `roles/tier-1.md` and `roles/tier-2.md` agree with the Q196 contract: the bare label goes to `chainCreate`, the full label goes to the consent record, one record for each candidate tree, and a new record after a correction.
- S2: the owner-only consent rules, the exact-label rule and the Tier 5 early check stay.
- S3: the tests pin the new text. The rule `t2-shares-budget` changed to forbid the old text; no other rule is weaker.

## Evidence

Full suite on `88335330`: 1652 tests, OK (skipped=1). `python3 scripts/verifier_manifest.py check` passes. The new rules failed
before each text change.

Do not edit, commit, run tests or build. Return a verdict for each `S#`, then `PASS` or `FLAWS_FOUND`, findings with
`file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
