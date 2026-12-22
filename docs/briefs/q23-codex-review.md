# Codex review brief: remove the orders to write the suspended tracker mirror (Q23)

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q23-mirror-text`, branch `docs/q23-mirror-text`. Review the commit pair `61ad6a018e99dbbb1e5d021967ebe6452dd2abb2..a3e32f9a32f66a3de117644806d2942fa503ceb7` (`git diff 61ad6a01 a3e32f9a`). Do not run tests. Do not edit files.

Spec: `docs/specs/q23-mirror-text-spec.md`, S1 to S6.

An OpenCode master wrote the change. The native review of this exact pair is approved (lineage `review-4ab8b7f3dd65d1de`). It gave three advisories on `tests/test_q23_mirror_text.py`, which do not block: the first pattern makes later patterns redundant, the test skips the suspension line as a whole, and one tuple name has no explanation. `host_codex_review` refused with `codex_review_test_evidence_missing`, because committed work has no broker test record. Tier 2 sends this review for that reason.

Check these points also:
- Each removed sentence is about the mirror only. No other rule is lost or weaker (S3).
- No order to use the mirror stays in the six files, also in words that the test patterns do not match.

Evidence: the OpenCode verifier passed the change, with a mutation check that failed on the old text. A full suite on the host runs now.

Risk: high (deployed agent instructions).
Threat model: in scope: an agent that writes or trusts a Magic Context copy of a tracker, a verifier pin that does not match the text, a rule that the removal drops by mistake. Out of scope: hostile agents, the Magic Context plugin itself, history in ledgers and old trackers. Put findings beyond this under `OUT_OF_SCOPE`. They do not block.

Return S1 to S6 as MET or NOT MET, a SECURITY section, `OUT_OF_SCOPE`, and one verdict: PASS or FLAWS_FOUND. Give each finding with file and line.
