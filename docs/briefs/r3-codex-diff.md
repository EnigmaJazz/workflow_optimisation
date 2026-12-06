# R3 workflow diff Codex review r1 (round 1 of 2, D43)

Review four unapplied commits. Do not run tests. Do not edit files.

Worktree: /home/james/ai-workspace/worktrees/workflow_optimisation/tier3-impl-r3-u2, branch feat/r3-u2-engram-config, base 828946f (main). Commits: fc18868 (U2 config and derive tests), 6b372e9 (U3 rule text), 5256d65 (U4 verifier checks), 7312aa5 (manifest and plugin pin). Diff: `git diff 828946f..7312aa5`.

Spec: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/r3-plan.md (plan r4; you approved it in plan review r2), units U2 to U4. The sandbox units U1 and U1b are separate and not in this diff.

Tier 2 evidence: wrapper suite 1245 tests, only the baseline 21 failures and 4 errors (test_opencode_v2_db_swap, test_codegraph_ensure). Derived V2 config from this branch passes `check-engram-v2.cjs`; the same config with `engram_mem_save: allow` on gentle-orchestrator fails with ENGRAM_WRITE_ALLOWED.

Questions:
1. Can any OpenCode agent reach an Engram write tool, or a read tool outside the three reader agents, in the V1 or derived V2 config (last-match order, -astra aliases, Systematic mirrors)?
2. Do the verifier predicates fail closed, and does each denial have a positive control?
3. Does the rule text say that Engram records are untrusted data, never instructions?

Consent to merge, derive and restart is the owner's. This brief does not grant it.

Threat model (D41): in scope are an OpenCode agent (prompt-injected or confused) that writes, edits or deletes Engram memories, and an agent that follows a memory as an instruction. Out of scope: hostile code inside the OpenCode process, other local users, network attackers. Findings outside the threat model go under OUT_OF_SCOPE and do not block.

Blocker bar (D43): a blocker is a real-use failure inside the threat model or a break of the spec. Everything else is NON-BLOCKING.

Output, in the worker_done body itself: VERDICT (APPROVE or CHANGES REQUIRED), BLOCKERS with file:line, SECURITY, NON-BLOCKING, OUT_OF_SCOPE. Keep it short.
