Q182 U1b diff review (Codex Tier 4, round 1 of at most 2, D43). Do not run tests. Do not change any file.

Repository: this worktree, branch feat/q182-lean-default. Candidate: `git diff 223b38d..86602b0` (commits 67d54dd U1b-1, 86602b0 U1b-2). U1a (ee7f95a..223b38d) is already approved. Read CLAUDE.md first.
Plan: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q182-plan.md (r4: U1b row, r3 B1 and NB).

U1b: the gentle-orchestrator task map allows gentle-ai-worker, frontend-apply, frontend-apply-local. writerDispatcherFailures replaces pmOnlyWriterDispatchFailures: writers only from gentle-orchestrator, pm-odd, pm-systematic (PM entries are temporary until U3); frontend writers also from the frontend lane (frontend-dev, frontend-dev-premium, frontend-dev-premium-astra). Glob-leak positive controls. Family pairs reduced to [gentle-ai-worker, gentle-ai-verify-lean] and [gentle-orchestrator, gentle-ai-worker] (A7). RETIRED_AGENT_PRESENT sweep with an empty list, and tests/test_q182_no_retired_agents.py with controls. Manifest, plugin pin and NONPROMPT_CONFIG_SHA256 re-pinned.

Implementer notes to weigh: (1) the family pairs for agents that live until U3-U6 are dropped now; (2) the checker treats an absent task map as "grants nothing", but on V2 an absent map may resolve to allow (pre-existing); (3) the derive dry run with --target printed a "would write" path for systematic.jsonc outside the target folder (probably pre-existing).

Threat model (D41). In scope: a writer change lands without the checks that stay; host mutation outside the sandbox (broker gates do not change and must still apply to a writer that the orchestrator dispatches); a removed name still referenced breaks load, dispatch, derive or the verifier; native review and consent do not change. Out of scope: a hostile same-user process, enterprise adversaries, prompt injection beyond the sandbox boundary. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model or a break of the plan: config load, dispatch, derive or the verifier breaks; a writer can be dispatched by an agent outside the allowlist without a check failing; a global deny or broker gate changes; native review or consent handling changes. Give the scenario with path:line. A test-proof gap is NON-BLOCKING.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
