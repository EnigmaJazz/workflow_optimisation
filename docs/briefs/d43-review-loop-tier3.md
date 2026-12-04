# D43 review-loop analysis (Tier 3, read-only)

Change ID: d43-review-loop. Repository: agent-sandbox-integration. Base commit: da9936dce654f9a38ff9d393d3a8a1588411b009.

Task: sort every Codex blocker in the Q178 3b reviews by its cause. The result will test a new review rule. Do not edit any file in this checkout.

Inputs (read with `view_file`, all under `odd/tasks/review-loop/` in this checkout):
- Plan reviews: `s2a4b2b3b-plan-review-r1.txt` to `s2a4b2b3b-plan-review-r10.txt`.
- Diff reviews: `s2a4b2b3b-0-review-r1.txt` to `s2a4b2b3b-0-review-r4.txt`.
- The brief for each review: the same name with `-brief.md` in place of `.txt`.
- The plan and its threat model: `q178-s2a4b2b3b-plan.md`.

Rule under test (D43): a blocker is valid only if it names wrong behaviour in real owner use inside the threat model, or a break of the spec. A gap that only lets a wrong implementation pass a test is not a blocker.

Steps:
1. Read each review. List each BLOCKER the first time it appears, with its ID and round.
2. Give each blocker one class:
   - `SPEC_GAP`: the plan or spec missed it before the first review of that artifact.
   - `IMPL_ERROR`: the master applied the plan or a fix wrongly.
   - `PROOF_GAP`: only a test could pass a wrong implementation; no real-use failure.
   - `REAL_USE`: wrong behaviour that can occur in real owner use.
3. For each blocker, give the number of rounds until it closed, and whether it came back as PARTIAL.
4. Count the Codex rounds that D43 would have saved. Assume two rounds per artifact, and assume PROOF_GAP items do not block.
5. Name any REAL_USE blocker that D43 would have let through. This is the main risk of the rule.

Output: write one Markdown file with `write_file` at `/home/james/orca/plan-drafts/agent-sandbox-integration/d43-review-loop.md`. If a permission prompt appears for that write, wait for it. Content: a table (ID, round found, class, rounds to close, PARTIAL yes or no, one-line reason with the file and line), then the step 4 count and the step 5 list. Maximum 150 lines.

Then send `worker_done` once, with your model, the draft path and a three-line summary.

Stop if a forbidden command runs or if the hook is absent.
