Outcome: the four Systematic `*-astra` reviewer aliases are registered by OpenCode V2, so the V2 verifier passes.
Missing now: adversarial-document-reviewer-astra, adversarial-reviewer-astra, security-reviewer-astra,
security-lens-reviewer-astra (absent from `debug agents`; verify/59-section-8-9-config-runtime.sh:149).

Repository and worktree: workflow repo, this worktree (branch fix/astra-v2-aliases, base main dddfc61c).
Plan: odd/tasks/verifier-v2-failures-plan.md, section "Failure 3" (Fix steps 1-3). Follow it.

Constraints:
- Change only global-config/plugins/astra-sol-upgrade.ts and tests (tests/test_astra_v2_only.py; tests/test_astra_review_actors.py only if the shared fixture changes). Do not change opencode.json or systematic.jsonc.
- Keep the alias rule and the exclusion of implementation and native review actors unchanged.
- Bounded retry only; never an unbounded loop.
- Tests first: add the startup-race fixtures (agent.updated before setup resolves; plugin-owned agents only through agent.list(); idempotence, no reload when no alias is wanted). Show RED, then GREEN.
- Run the focused tests only (tests/test_astra_*.py) and the plugin load check: WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY=1 is a verifier mode; if you cannot run it, say UNVERIFIED.
- Do not derive, deploy or restart. Tier 2 batches the deploy.
- Commit on the feature branch with host_git_commit (Conventional Commit, suffix "— ROUTED: global-tooling-change@build (19/12/26)").

Review order (owner direction Q195): after the commit, run the native review of the exact commit (base dddfc61c to your commit, full 40-hex SHAs, --committed-only) and apply bounded corrections in OpenCode. Consent is the owner's. If a consent envelope or prompt appears and no owner pre-approval covers this candidate, stop and report it; never answer it, acknowledge it or treat this brief as consent.

Risk class: medium (global-tooling-change; plugin affects every derived Astra alias). No security guard is touched.
Threat model: in scope: aliases missing at runtime, or a review actor that gains an Astra alias; a startup loop. Out of scope: hostile actors and hostile plugin input.

Report: commit SHA, RED/GREEN test counts, plugin load result, native review verdict, open questions.
