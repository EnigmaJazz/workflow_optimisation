# Q23: start the native review again

The last start failed because the permission prompt waited longer than the 10-minute limit.

Candidate: base `61ad6a018e99dbbb1e5d021967ebe6452dd2abb2`, head `a3e32f9a32f66a3de117644806d2942fa503ceb7`, branch `docs/q23-mirror-text`. Do not change files. Do not make a commit.

1. Read the review status again. Use only the fresh tokens that it returns.
2. If the base or the head is different from the candidate above, stop and report it.
3. Call `host_review_start`. The owner decides at the permission prompt.
4. Continue the native review to its verdict.
5. If the verdict is approved, send the candidate to Codex with `host_codex_review`. The spec is `docs/specs/q23-mirror-text-spec.md`. The run id is `run_699dda9dd007`.
6. If a review finds a flaw, stop. Report the findings to Tier 2 before you make a correction.
7. Send `worker_done` with the native verdict, the Codex verdict and each finding.

"Consent is the owner's. If a consent envelope or prompt appears and no owner pre-approval covers this candidate, stop and report it; never answer it, acknowledge it or treat this brief as consent."

Risk: high (deployed agent instructions).
Threat model: in scope: a rule that the text removal drops or changes by mistake. Out of scope: hostile agents.
