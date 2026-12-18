# Q182 U3 native review, candidate 1 of 3

Repository: workflow_optimisation. Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q73-review.
Branch: review/q182-u3-c1, HEAD 0f82f38. Tier 2 made the branch.

Outcome: one gentle-ai native review of the committed candidate 97f50e2..0f82f38, then report the verdict.
- Candidate: --base-ref 97f50e27681160de124fb059a948b7902ff2a3cd --committed-only. Pass --agent=opencode in the STATUS and START commands.
- Content: the config, plugin, skill and verifier part of Q182 U3 (d0249f7): removal of the pm-odd and
  pm-systematic agents, the workflow-systematic skill and the pm-handoff skill. 15 files, 32+/863-.
  Candidates 2 and 3 (tests) follow later in this worktree. Do not review them now.
- This worktree is already registered (Q179 review passed here on 14/12). Do not call host_register_project.
- Read-only review. Do not edit, commit or fix anything.

Consent is the owner's. If a consent envelope or prompt appears and no owner pre-approval covers this
candidate, stop and report it; never answer it, acknowledge it or treat this brief as consent.

If the verdict is correction_required, or a refusal code appears (for example lens_context_budget_exceeded),
stop and report it. Do not recover.
Report with worker_done: lineage id, verdict, acknowledgement result, lens counts, each finding with
severity and file:line. Write in ASD-STE100.
Threat model: in scope: a removed agent or seat that a live route still needs. Out of scope: hostile actors.

Base ref rule (Q192, proved 18/12/26 by the sandbox Tier 2): gentle-ai 5.3.0 returns the base TREE in
next_transition --base-ref when the input is not a full 40-hex commit id. The broker then refuses START.
1. Pass baseRef as the full commit 97f50e27681160de124fb059a948b7902ff2a3cd. Never a short sha, a branch or a tree.
2. Pass the same full id unchanged to STATUS, START and materialize.
3. Before START, check that next_transition --base-ref equals that full commit id. If it differs, stop and report.
If START is refused, stop and report the exact refusal text.
