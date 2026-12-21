# Q195 workflow side: Codex review of the diff

Review the committed, unmerged diff `git diff 890e0f3e..1d8a0bf2da461af16d66c6fd0ee90161377101bc` in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/q195-codex-review-route` (branch `feat/q195-codex-review-route`).
Claude Code wrote this diff directly (owner rule, 21/12/26). The base `890e0f3e` (Q108 W1) is already approved.

Sources: `docs/briefs/q195-opencode-review-first-codex.md` in the tracker worktree (outcome), and section 5k of
`~/agent-sandbox-integration/docs/config-manifest-host-tools.md` (the tool as built). Where they differ, section 5k
is correct: the tool returns a launch receipt and not a verdict.

Risk class: high
Threat model: in scope: an agent other than `gentle-orchestrator` that can call `host_codex_review`, an `allow` that removes the Tier 2 prompt, a verifier check that does not detect these, role or prompt text that lets the master skip native review or consent, retry a refusal, or read a receipt as a verdict, and contradictions between the prompt, roles, skill and `WORKFLOW.md`. Out of scope: the sandbox broker code, hostile models, same-user changes to live config, enterprise adversaries.

## Acceptance criteria

- S1: `global-config/opencode.json` denies `host_codex_review` globally and gives `ask` to `gentle-orchestrator` only. No other permission changes.
- S2: the verifier fails if the orchestrator value is not `ask`, if another agent resolves to a value that is not `deny`, or if the global default is not `deny`. Glob rules and rule order are included.
- S3: the prompt, `WORKFLOW.md` and the `workflow-odd-secure` skill put the Codex diff review after native approval, on the post-correction candidate, and not in the first verification pass.
- S4: `roles/tier-5.md` tells the master to call the tool one time with full commit ids, the spec path and the Run id, to report the receipt, and to stop on any `codex_review_*` refusal without a retry.
- S5: `roles/tier-2.md` step 4 tells Tier 2 what the brief must hold, how to answer the prompt, where the verdict arrives, and when Tier 2 dispatches Codex itself.
- S6: a unit that owes a Codex review but has no approved native review still gets one, through Tier 2.
- S7: the Q108 consent rules are not weaker. The call is not consent and not native review.
- S8: the tests fail without the change and pin the behaviour above. The prompt digest, config digests and verifier manifest agree with the files.

## Evidence

- `tests/test_q195_codex_review_route.py` failed before the change and passes after it.
- 54 affected test modules: 1278 tests, one failure on a stale Q108 digest pin. The pin was updated and that module passes.
- `python3 scripts/verifier_manifest.py check` passes. `scripts/derive-v2-config.py --out` passes with 54 sandbox tools. At the base commit it refuses, because `host_codex_review` has no rule.
- The full suite has not run yet. It runs on the final candidate.

Do not edit, commit, run tests or build. Return a verdict for each `S#`, then `PASS` or `FLAWS_FOUND`, findings with
`file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
