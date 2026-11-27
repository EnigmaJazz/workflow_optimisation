# Codex diff review: Q181 D41 threat-model propagation (direct route, D40)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41): IN SCOPE - instruction drift (the same rule stated differently or contradicting
`WORKFLOW.md`, `roles/` or the route skills), wording that a weak model could misread as license to skip a
review or to self-decide consent, prompt-pin or digest mistakes, test vacuity. OUT OF SCOPE - adversarial
prompt injection, hostile same-user processes, multi-user attackers. Findings beyond it go under
OUT_OF_SCOPE, one line each, never blocking.

Review the UNCOMMITTED diff in ~/ai-workspace/worktrees/workflow_optimisation/q181-d41 (branch
`docs/q181-d41-threat-model`) against HEAD 97578a8: `git diff 97578a8` plus the untracked
`tests/test_q181_threat_model.py`. Do not run tests (Tier 2 host: 1214 OK, skipped 1; routing-guard 123
pass; manifest ok; the new test fails with 8 failures on 97578a8). Do not edit.

Change: propagates the owner's D41 rule (every initial plan carries a `Threat model:` line; unclear
level = one owner question before iterating; no review round without it; findings beyond it are
`OUT_OF_SCOPE`, recorded and closed, not fixed) into `global-config/AGENTS.md`, `WORKFLOW.md`, the
`workflow-route`, `workflow-odd-secure` and `workflow-systematic` skills, the orchestrator overlay
(re-embedded into `opencode.json`, digest re-pinned in the ledger and test), and one sentence in each of
the `pm-odd` and `pm-systematic` prompts (prompt keys only; NONPROMPT digest re-pinned). Instruction-only:
no permission, model, guard, plugin or verifier change.

Check: the six statements agree with each other and with `WORKFLOW.md`; nothing weakens an existing
review gate, the advice mandate or the consent rule; the `NEEDS_INPUT` addition to the PM prompts cannot
deadlock a fix cycle or a tiny-fix route that legitimately has no plan; overlay text needs no
normative-ledger row; the new test has a working positive control. Output: APPROVE or CHANGES REQUIRED
(in-scope only, severity + file:line, a unified diff for each simple fix), OUT_OF_SCOPE list, short
SECURITY section.
