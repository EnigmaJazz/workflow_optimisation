Q102 R1 plan check (Codex Tier 4, round 2 of 2, D43; no third round). Do not run tests. Do not change any file.

Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q102-r1-plan.md (r2; read the "r2 changes" section first; round 1 was msg_720813027d25). The owner decisions O1-O4 in it are fixed; do not argue them.
Read-only sources: workflow repo /home/james/ai-workspace/workflow_optimisation-main (main; global-config/opencode.json, scripts/derive-v2-config.py, verify/checkers/check-runtime-agents.cjs, roles/); sandbox repo /home/james/agent-sandbox-integration (master; broker/src/role-policy.ts, broker/src/service.ts, broker/src/config.ts, broker/src/staging-chain.ts, opencode/plugins-v2/config-fragments/sandbox-permissions.jsonc, opencode/plugins/lib/tool-specs-host-ops.ts, docs/staging/plan.md, docs/threat-model.md).

Check:
1. Each fact in the plan against the source (path:line).
2. Whether the unit split and order work: can R1a deploy alone and give a working stage-review flow? Does any unit miss a surface (derive, V2 permission rule order, plugin tool specs, broker env BROKER_STAGE_REVIEW_AGENTS, installer parity lists, the `-astra` alias rule)?
3. Whether the permission design meets the plan's threat model, in particular: the decision tools reach the owner's prompt on V2; `mode: primary` keeps stage-review out of every Task map; the orchestrator read grant (R1b/R1c) cannot widen to a decision.
4. Anything in the plan that is wrong or missing for "Done means".

The threat model is in the plan. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.
Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model or a plan defect that makes a unit fail, with the scenario and path:line. A test-proof gap is NON-BLOCKING.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
