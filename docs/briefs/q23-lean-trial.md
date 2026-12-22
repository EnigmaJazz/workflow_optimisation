# Brief: Q23 on the lean route (first live `host_codex_review`)

This brief replaces `docs/briefs/q23-staged-trial.md`. Do not create a staging chain: no tool exists for it. Your report was correct.

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/q23-mirror-text`, branch `docs/q23-mirror-text`.
Spec: `docs/specs/q23-mirror-text-spec.md`, S1 to S6. Queue item: Q23. Risk class: low.
Threat model: in scope: an agent that writes or trusts a Magic Context copy of a tracker, a pin that does not match the text; out of scope: hostile agents, the plugin itself, historical records.
Run id: `run_699dda9dd007`.

1. Dispatch the writer for S1 to S6. Keep the change under 400 authored lines.
2. Run `gentle-ai-verify-lean` on the diff.
3. Install the result and make the work-unit commit on the feature branch.
4. Load the `orchestrator-native-review` skill and run the assessment.
5. Consent is the owner's. If a consent envelope or prompt appears and no owner pre-approval covers this candidate, stop and report it; never answer it, acknowledge it or treat this brief as consent.
6. If a native review of the exact candidate is approved, call `host_codex_review` one time with the spec path and the Run id. If no native review is approved, do not call it.
7. Send one result report with `host_orca_report`, outcome `succeeded` or `failed`. Orca refuses `blocked`. Then stop.

In the report, give: the base and head commits, the evidence for each `S#`, the verifier verdict, the assessment result, and the exact code of each tool refusal. Do not try a workaround for a refusal.
