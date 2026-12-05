Q188 plan review (Codex Tier 4, round 2 of 2, last round, D43). Do not run tests. Do not change any file.

Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q188-plan.md (r3; "r3 changes" wins over "r2 changes", which wins over the r1 text).
Inputs: docs/briefs/q188-opus-check.md, docs/briefs/q188-tier3-draft.md (same folder).
Surfaces: /home/james/ai-workspace/workflow_optimisation-main/scripts/usage_ledger.py (route code, lines 1235-1345) and scripts/usage-ledger.thresholds.json; in this checkout scripts/antigravity-tier3-hook.py, scripts/dispatch-worker.sh, scripts/release-settled-workers.py, roles/tier-2.md, roles/tier-3.md, tests/test_q186_tier3.py, docs/specs/q186-spec.md.

Goal (owner, 05/12/26): rank pools by pace (time since the reset, time to the next reset, use so far) and add an implementation task; let Antigravity implement in equivalence to the Claude implementer.

Threat model (D41). In scope: an implementer change lands without the checks that stay (Tier 2 host suite, Codex diff review, owner-approved commit and merge); an Antigravity implementer writes outside its feature worktree, commits, pushes, or runs derive, restart or a live verifier; a model error in a test command damages files outside the worktree; the router sends work to a pool that runs out before its reset. Out of scope: a hostile same-user process, a deliberately malicious model, prompt injection beyond the hook boundary, enterprise adversaries. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): a BLOCKER only for a plan that (a) lets an Antigravity write, command or test escape the worktree inside the threat model, (b) changes draft-mode behaviour, (c) removes a check the threat model keeps, (d) makes the router choose a pool that runs out before reset in the stated facts, or (e) misses the owner's goal. Give the scenario with path:line. A test-proof gap is NON-BLOCKING.

Check especially: the bwrap flag set and its fail-closed behaviour; the write rule for new files and agent-config paths; the hook's tool-name coverage against live agy names; the three ranking classes against the Q187 expiring rule; unit order across the two branches.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, each with the plan section, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.

Round 2 scope: check that your round-1 blockers (msg_596da6cdb9e4) are closed by the "r3 changes" section, and that r3 adds no new blocker. B4 was partly rejected: weigh the reason given, do not repeat it unless it is a real escape inside the threat model.
