# Q182 Opus plan check (r1, 05/12/26)

Verdict: LOCK WITH AMENDMENTS (Opus subagent, read-only, main ee7f95a).

- A1 Move the PM_ONLY_WRITER verifier check (check-runtime-agents.cjs:1469-1500, controls 1583-1590) into U1 and replace it with a writer-dispatcher allowlist (gentle-ai-worker only to gentle-orchestrator; frontend-apply to the orchestrator and frontend lane), keeping glob-leak positive controls. Split U1 into U1a guard / U1b verifier if over size.
- A2 Move ORCHESTRATOR_BRIEF_CONTRACT_POINTER (cjs:1462) and the pm-handoff prompt-reference check (check-prompt-references.py:9-19) into U2.
- A3 Before deploy 1, repoint the stale WORKFLOW.md and ROUTER-LOG.md paths (overlay.md:113, workflow-route SKILL.md:8, odd-and-review.md:84 point at ~/ai-workspace/workflow_optimisation, branch chore/coordinator-selection, which still routes via PM/planner/advisors).
- A4 Run U3 -> U4 -> U5 in sequence (pm grants feed coordinatorTaskGraphFailures cjs:1607-1612).
- A5 Add frontend-apply and frontend-apply-local "allow" to the orchestrator task map (opencode.json:830 has "*": "ask").
- A6 Add workflow-systematic and pm-handoff to verify/55 retiredWorkflowSkills (55-section-3-skills.sh:47); drop verify/58 rows 146, 172.
- A7 Replace family pairs (cjs:683-697, missing agent = silent pass) with [gentle-ai-worker, gentle-ai-verify-lean], [gentle-orchestrator, gentle-ai-worker]; keep the global-deny assertion for host_plan_write/host_gate_verdict/host_task_mark (cjs:2151) when planner-handoff (2069-2154) goes.
- A8 Restate Done 4: test_review_pipeline_permissions.py:29,44,60-94,138 loses only PM entries; orchestrator assertions byte-identical. Add verify/58, check-prompt-references.py, verify/55, systematic.jsonc:11-13, cjs:1656, cjs:2498 to the inventory.

Open points: P1 keep tracker stage, drop advice stages (helpers 101-104, 116-119; guard 1154-1166) and workflow-systematic stage + review-stage check (guard 1033-1050, 288-291). P2 retire workflow-systematic; sdd already retired; rewritten workflow-odd-secure names the frontend path. P3 retire odd-apply; tiny fix -> gentle-ai-worker; fix stale "general = gpt-6-luna" text (workflow-route SKILL.md:13,17; workflow-odd-secure SKILL.md:49; verify/58:171-172). P5 owner size exception for pure deletions, with name scan + full suites per unit. P7 close absorbed items only where TODO-DONE shows a PM/planner/advisor subject.

Hypothesis D5: orchestrator keeps host_sandbox_result_install and host_git_commit "ask"; it has no host_git_head/branch/task_mark; U2 prompts must not ask for them.
OUT_OF_SCOPE: writer fallback (deepseek-v4.1-flash@worker) is the orchestrator's family; same-family rule (odd-and-review.md:26, verify/58:217,220) kept or dropped explicitly in U2.
