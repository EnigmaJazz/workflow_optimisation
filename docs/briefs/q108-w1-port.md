# Brief: Q108 W1 port onto current main

**Outcome.** Port Q108 W1 (commit `40e832f`, branch `feat/q108-w1`, 21/11/26) onto workflow `main` at `45d4d545`.
The result is two work-unit commits on branch `feat/q108-w1-port`, each under 400 authored changed lines.

**Repository and worktree.** `~/ai-workspace/worktrees/workflow_optimisation/q108-w1-port`, branch `feat/q108-w1-port`, base `45d4d545`.

**Source.** Read the W1 diff with `git show 40e832f`. Its tracker is `odd/tasks/q108-w1-daily-review-consent.md`
in the worktree `~/ai-workspace/worktrees/workflow_optimisation/q108-w1` (untracked there; copy it in if you need it).
Q108 is in `docs/TODO.md` ("### Q108"). Q174 (sandbox merge `92663651`) and Q175 (sandbox `04165b1e`) are now installed.

**Why a port.** A cherry-pick onto `main` conflicts in 8 files: `ROUTER-LOG.md`, `docs/TODO.md`,
`docs/specs/multi-tier-orchestration.md`, `global-config/opencode.json`,
`global-config/prompts/gentle-orchestrator/normative-ledger.md`, `roles/tier-2.md`, `roles/tier-5.md`,
`tests/test_orchestrator_prompt_source.py`. Since 21/11, `main` changed these files. Keep every rule now on `main`.
In particular, keep the Q195 Codex review step in `roles/tier-5.md` step 6 and the Q195 `host_codex_review` permission.
Add only the W1 behaviour (daily pre-approved review flow) on top.

**Work units.**
1. U1: roles, prompts, spec and `global-config/opencode.json` changes, with the existing test updates they need.
2. U2: `tests/test_q108_daily_review_consent.py` (about 400 lines). If it is over 400 lines, split it at a test-class boundary.
Each unit must pass its own tests: `python3 -m unittest tests/test_q108_daily_review_consent.py tests/test_orchestrator_prompt_source.py -v`.
Do not run the full suite.

**Review.** Native review per unit, `--base-ref <previous unit commit or 45d4d545> --committed-only`.
The previous whole-W1 review was refused with `lens_context_budget_exceeded`; one unit per review avoids that.
START consent belongs to the owner. Stop at the START permission prompt and wait.
After approval and committed fixes, follow `roles/tier-5.md` step 6 (Q195 Codex review) before acknowledgement.

**Constraints.** Do not merge, deploy, derive or restart. Commits use Conventional Commits with the suffix
`— ROUTED: global-tooling-change@build (20/12/26)`. Do not edit `ROUTER-LOG.md` history rows; append a row only.

**Risk class.** global-tooling-change; touches agent permissions (`opencode.json`) and the review-consent contract.

**Threat model:** in scope: an agent that starts a native review or acts without valid owner consent, and loss of the
Q195 review step in the port. Out of scope: hostile local users, enterprise multi-tenant threats. Findings beyond this go under `OUT_OF_SCOPE` and do not block.

**Report.** `worker_done` with the two commit SHAs, test results, and the review state of each unit.
