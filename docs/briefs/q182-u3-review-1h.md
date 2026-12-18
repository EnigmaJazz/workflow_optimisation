# Q182 U3 native review, candidate 1 of 3: new START from the owning session

Repository: workflow_optimisation. Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q73-review.
Branch: review/q182-u3-c1, HEAD 0f82f38. The worktree is registered. Do not call host_register_project.

Owner consent, 18/12/26, verbatim: "Close old and open new". It covers one new review START of this candidate only.
This is the session that owns the broker record of the lineage (sandbox Tier 2 orca-09). A START from another session at 18:28:01 UTC was refused "already bound to another session" and started nothing.
Tier 2 abandoned the old lineage review-d9dc8d39a643d727 at 18:26:21 UTC (owner authorization; stale readability binding, Q194).

Outcome: one new gentle-ai native review of the committed candidate, then report the verdict.
1. Ignore the earlier reports in this session; this brief replaces them. Run STATUS with --base-ref 97f50e27681160de124fb059a948b7902ff2a3cd --committed-only --agent=opencode.
   Use the full commit id in STATUS, START and every later step. Never a short sha, a branch or a tree.
2. Call host_review_start once for this candidate. The owner answers its permission prompt.
3. Dispatch each lens input verbatim through its mapped asi-review-* lane. Send each lens once.
4. Continue the transitions STATUS gives until a verdict, then acknowledge as gentle-ai directs.

Content: Q182 U3 part 1 (config, plugins, skills, verifier): removal of pm-odd, pm-systematic, the workflow-systematic
skill and the pm-handoff skill. Candidates 2 and 3 are not in scope.

If a consent envelope or prompt appears beyond the one START above, stop and report it. Never answer it.
If a lens is refused, or a refusal code appears, stop. Report the code, the exact text and the UTC time. Do not retry or recover.
If the verdict is correction_required, stop and report it.
Read-only: no edit, no commit, no fix.
Report: lineage id, verdict, acknowledgement result, lens counts, each finding with severity and file:line.
Write in ASD-STE100.
Threat model: in scope: a removed agent or seat that a live route still needs. Out of scope: hostile actors.
