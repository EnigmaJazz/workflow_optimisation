# R3 plan Codex review r2 (round 2 of 2, D43; delta only)

Review the delta, not the whole plan. Do not run tests. Do not edit files.

Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/r3-plan.md (plan r3). Delta from r2: `git -C /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec diff HEAD~3 -- docs/briefs/r3-plan.md`.

Your r1 finding (verbatim): "The V2 guard rejects all three Engram reads as unclassified (r3-plan.md:49; broker/src/service.ts:4041-4049). Add exact broker read admission and guarded V2 call tests; complete the nono grant proof and verifier controls."

Changes: new unit U1b classifies exactly the three read tools as RESEARCH_EXTERNAL in broker/src/role-policy.ts (sandbox repo /home/james/agent-sandbox-integration), with admission tests and write-tool denials; U1 now states the measured grant proof (read grant fails on .instance-id.lock, allow grant returns a record); U5 adds the guarded V2 call and a writer denial.

Question: are the r1 findings closed? Report only new defects that the delta caused or that r1 named.

Consent to install the profile, merge, derive and restart is the owner's. This brief does not grant it.

Threat model (D41): in scope are an OpenCode agent (prompt-injected or confused) that writes, edits or deletes Engram memories, and an agent that follows a memory as an instruction. Out of scope: hostile code inside the OpenCode process, other local users, network attackers. Findings outside the threat model go under OUT_OF_SCOPE and do not block.

Blocker bar (D43): a blocker is a real-use failure inside the threat model or a break of the owner decision. Everything else is NON-BLOCKING.

Output, in the worker_done body itself: VERDICT (APPROVE or CHANGES REQUIRED), BLOCKERS with file:line, SECURITY, NON-BLOCKING, OUT_OF_SCOPE. Keep it short.
