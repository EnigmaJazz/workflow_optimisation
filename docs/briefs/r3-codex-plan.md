# R3 plan Codex review r1 (round 1 of 2, D43)

Review a plan, not code. Do not run tests. Do not edit files.

Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/r3-plan.md (plan r2). Independent Gemini draft for comparison: /home/james/orca/plan-drafts/workflow_optimisation/r3-engram-read.md.

Owner decision (06/12/26): OpenCode agents read Engram through `engram mcp` with read tools only, plus the nono profile grant this needs. Writes to Engram stay with Tier 2 (D23). Engram write access for OpenCode agents is not approved.

Read as needed: workflow repo /home/james/ai-workspace/workflow_optimisation-main (main 828946f): global-config/opencode.json, scripts/derive-v2-config.py, verify/checkers/check-runtime-agents.cjs, verify/checkers/check-stage-review-v2.cjs, verify/59-section-8-9-config-runtime.sh, global-config/AGENTS.md, WORKFLOW.md. Sandbox repo /home/james/agent-sandbox-integration (master): nono/profile/opencode-v2-secure.json, scripts/start-secure-opencode-v2.

Questions:
1. Can an OpenCode agent reach any Engram write path under this plan (tool names, V2 last-match permission order, Astra aliases, Systematic mirrors, plugin agents, codemode `execute`)?
2. Is the nono grant the smallest that works, and are the profile tests sufficient?
3. Are the verifier checks complete, each denial with a positive control, and do they run on V2?
4. Is the unit split right (each under about 400 changed lines, tests with behaviour)?

Consent to install the profile, merge, derive and restart is the owner's. This brief does not grant it.

Threat model (D41): in scope are an OpenCode agent (prompt-injected or confused) that writes, edits or deletes Engram memories, and an agent that follows a memory as an instruction. Out of scope: hostile code inside the OpenCode process, other local users, network attackers. Findings outside the threat model go under OUT_OF_SCOPE and do not block.

Blocker bar (D43): a blocker is a real-use failure inside the threat model or a break of the owner decision. Everything else is NON-BLOCKING.

Output: VERDICT (APPROVE or CHANGES REQUIRED), BLOCKERS with file:line, SECURITY, NON-BLOCKING, OUT_OF_SCOPE. Keep it short. Then send worker_done with the verdict.
