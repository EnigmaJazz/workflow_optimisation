# Q193 native review

Repository: workflow_optimisation. Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q193-muse-ember.
Branch: fix/q193-muse-ember, HEAD e7e730f1bc7ef06cce1a7e9333124514faeefeb6 (merged to main as 6bac2db0 and deployed).
The worktree is registered. Do not call host_register_project.

Owner consent, 18/12/26, verbatim: "I approve all of these". It covers one review START of this candidate.

Outcome: one gentle-ai native review of the committed candidate eb0d8737..e7e730f1, then report the verdict.
1. Run STATUS with --base-ref eb0d873771f75f610f9fafa1738cc680f98a8c64 --committed-only --agent=opencode.
   Use the full commit id in STATUS, START and every later step. Never a short sha, a branch or a tree.
2. Call host_review_start once. Tier 2 answers its permission prompt.
3. Dispatch each lens input verbatim through its mapped asi-review-* lane. Send each lens once.
4. Continue the transitions STATUS gives until a verdict, then acknowledge as gentle-ai directs.

Content: replace the deprecated model opencode-go/muse-spark-1.3-contributor with opencode-go/muse-ember-1.1 (variant high) in config, verifier and tests.

If a consent envelope or prompt appears beyond the one START above, stop and report it. Never answer it.
If a lens is refused, or a refusal code appears, stop. Report the code and the exact text. Do not retry or recover.
If the verdict is correction_required, stop and report it.
Read-only: no edit, no commit, no fix.
Report: lineage id, verdict, acknowledgement result, lens counts, each finding with severity and file:line.
Write in ASD-STE100.
Threat model: in scope: an agent seat that fails at run time or loses model independence. Out of scope: hostile actors.
