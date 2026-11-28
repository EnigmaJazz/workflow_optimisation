# Codex diff review: Q180 gentle-ai-verify-lean (lean flow, option B)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41): IN SCOPE - mistakes: a permission wider than stated, the three policy places (guard,
opencode.json task permissions, workflow-* route skills) disagreeing, the generic-task block or
writing-specialist checks weakened for anyone, gentle-ai-verify (GPT) changed, verifier checks loosened beyond
the one new name, pins hand-edited, task-map rule order broken. OUT OF SCOPE - a hostile process running as
the owner, a compromised account, a model forging its own agent name to the guard, multi-user attackers.
Findings beyond it go under OUT_OF_SCOPE, one line each, never blocking.

Review the UNCOMMITTED diff in ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean (branch
feat/q180-verify-lean) against eecb071: `git diff eecb071` plus untracked `tests/test_verify_lean.py`.
Do not run tests. Do not edit. Your plan review was msg_86053e6c012b; its three items were folded into the
approved plan (frontend-dev-premium explicit deny + effective-permission test; source-only proof; read-only
candidate vs mutations in a disposable copy, in the seat prompt).

Tier 2 host evidence: unittest 1224 OK (skipped 1); routing-guard 125 pass; manifest ok; on eecb071 the new
tests fail (test_verify_lean: 2 failures 6 errors; routing-guard: 1 fail). Tier 2 checked: gentle-ai-verify
unchanged; only gentle-orchestrator and pm-odd resolve to allow for the new seat (frontend-dev-premium explicit
deny); the seat's permission map equals gentle-ai-verify's plus task {"*":"deny","explore":"allow"}; the guard
file systematic-routing-guard.ts is untouched. One Tier 2 host fix after install: the writer placed
"gentle-ai-verify-lean" AFTER "*-astra" in gentle-orchestrator's task map, failing
test_v2_config...rule_comes_last; Tier 2 moved it before "*-astra" (JSON round-trip, format byte-reproducible).

Check: the seat prompt (duties, read-only vs disposable-copy mutation, explore-only delegation, search-contract
block); the READ_ONLY_SPECIALIST_PATTERNS change is exact-name; the checker edits add the name and loosen nothing;
pins came from verifier_manifest.py update; tests have working controls (near-miss name still a writer, effective
permission sweep); nothing else needs the name.

Output: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, a unified diff for each simple fix),
OUT_OF_SCOPE list, SECURITY section.
