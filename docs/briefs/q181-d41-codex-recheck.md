# Codex recheck: Q181 D41 fix round 1 (direct route, D40)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41): IN SCOPE - instruction drift or contradiction with `WORKFLOW.md`, `roles/` or the route
skills, wording a weak model could read as license to skip a review or self-decide consent, pin or digest
mistakes, test vacuity. OUT OF SCOPE - adversarial prompt injection, hostile same-user processes,
multi-user attackers. Findings beyond it go under OUT_OF_SCOPE, one line each, never blocking.

Recheck ONLY your four findings from msg_580f5cbea159 against the UNCOMMITTED diff in
~/ai-workspace/worktrees/workflow_optimisation/q181-d41 (`git diff 97578a8` plus untracked
`tests/test_q181_threat_model.py`). Do not run tests (Tier 2 host: 1215 OK, skipped 1; routing-guard 123
pass; manifest ok; new test fails with 9 failures on 97578a8). Do not edit.

1. P1 native opaque prompts: the six statements now scope the line to coordinator-authored briefs; for
   native review it is confirmed in the plan or tracker before native START, provider prompts and verdicts
   unedited. Check it no longer conflicts with WORKFLOW.md:275 / overlay.md:149.
2. P2 PM NEEDS_INPUT: now only for planned new work and owed reviews; fix cycles and rechecks reuse the
   unit's line.
3. P2 roles/tier-2.md: fixed in the tracker repo (commit f4f1cf9, steps 3 and 5); text quoted here:
   step 3 "...the Risk class, and the unit's `Threat model:` line (D41) in every Codex brief."; step 5
   "hold for the owner only for a product, consent, protected-path or unclear threat-model (D41) decision."
4. P2 test: gate sentences asserted, plus a negative control that keeps the markers and reverses the gates.

Output: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, a unified diff for each simple
fix), OUT_OF_SCOPE list, short SECURITY section.
