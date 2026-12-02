TIER 2 BRIEF: Q184 S2 unit U1 BUILD (health-check and astra plugins become V2-only; the verifier load rule
requires `setup` and still allows `server`; tests and docs). LEAN FLOW.

Write all agent text and the report in ASD-STE100 Simplified Technical English. Report only results and blockers.

Repository: workflow repo. Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean.
Branch: feat/q184-s2-plugins. HEAD: a88801f. Tier 2 made this branch. The worktree is clean. Build U1 only.
Never commit, deploy, restart, run derive --apply, or run the verifier against the real HOME.

PEAK HOURS: OpenCode work stops from 01:00 UTC on 03/12/26. If Tier 2 sends a pause, stop the subagents, keep the
sandbox work, and idle until Tier 2 tells you to continue.

APPROVED PLAN: your fix-cycle-1 plan, section 1 (U1) and section 4, saved at ~/.local/state/q184/s2-plan.md
(you cannot read that path; you printed it in this session). Codex re-review (seq 1187) closed the unit split.
Tier 2 accepts the plan for U1 with the Codex additions below. Do not plan again. Do not open Gate 1 or Gate 2.

LEAN FLOW:
1. Give this brief verbatim to one pm-odd. The pm-odd is a pass-through only.
2. Use one gentle-ai-worker for the change and all fix cycles. Do not use odd-apply.
3. Use one gentle-ai-verify-lean to verify. This brief opts in to it by name. Do not use gentle-ai-verify.
4. Get one post-code advisor-* pass on the diff. This pass is mandatory.

U1 SCOPE: plan items F1 (workflow-health-check.ts), F2 (astra-sol-upgrade.ts), F3 (verify/20-helpers.sh load
rule: tracked plugin needs a callable `setup`; `server` is allowed in U1), F4 (tests), F5 (docs/PLAN.md:78,
:196 appended correction; CLAUDE.md:132). Then `python3 scripts/verifier_manifest.py update`.

CODEX ADDITIONS (binding for U1; seq 1187, verbatim parts in quotes):
A. 20-helpers.sh:94-107: the tracked factory path prints its success marker only after `await dispose()`
   returns. "distinct server and missing-setup diagnostics with shared exit 6": in U1 give missing-setup its
   own diagnostic text under exit 6 (the server diagnostic lands in U2).
B. 20-helpers.sh:155-165 and tests/test_verifier_v2_mode.py:879-895: "F4 explicit factory mode and
   dual-positive U1 fixture; negative status in fatal harness; V1 import examples use untracked names".
   The pre-major scan of the V1 tree stays advisory. Recovery-only mode runs no factory probe.
C. "count agent.transform in Astra smoke" (astra-sol-upgrade.ts:195): the astra smoke and the verifier stub
   count `agent.transform` as a registered hook.
D. Section 4 order: run `verifier_manifest.py update`, then `verifier_manifest.py check`, before both suites
   (verify-workflow.sh:132-139, tests/test_verifier_split.py:53-59,100-102).
E. workflow-health-check.ts:84,113-114: the new VERIFY_SCRIPT path is the one that `verifyScriptIntegrity`
   hashes. Add a test that the path in the source is the main checkout entry and that the pin in the source
   equals `verifier_manifest.py`'s pin for that entry in this branch.

NOT IN U1: the routing guard and its suites, the strict "server fails" rule, the section 50 call (all U2);
modules 42, 57, 59, 60, oc-probe.sh (S1b); docs/PLAN.md:35, :187-188, CLAUDE.md:43 (S3).

SIZE: cap 600 authored lines. Deletions count. The regenerated manifest and pin do not count. Print numstat
against a88801f. If the measured size is more than 600, stop and report.

EVIDENCE:
1. Write tests first. Each new absence and fixture test must be RED on a88801f and GREEN on U1. Print the RED
   output.
2. Per-plugin smoke (plan section 4) for health and astra: import, no `server`, `setup` on the stub registers
   at least one hook, `await dispose()` completes. Print the output.
3. The guard still loads under the U1 rule (dual export accepted). Print the load check output for all three.
4. Run the full verifier entry and WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY=1 on a88801f and on U1 in an isolated
   fixture HOME with a fixture V2 prefix that reports 2. Print the exit codes and a diff of the outputs.
5. Run these suites, in this order. If the sandbox causes failures, print the failure IDs on both trees:
   python3 scripts/verifier_manifest.py check
   python3 -m unittest discover -s tests
   HOME="$(mktemp -d)" bun test tests/routing-guard

DELIVERY: verify/ and the health-check pin are protected paths. Try sandbox_apply or the result install one
time at most. Print the frozen apply-preview path, git diff --stat, test names, evidence and the verifier
report. Then send worker_done. If worker_done fails, report in the terminal. Tier 2 runs the host suites.
Codex reviews the diff. The owner commits. Consent is the owner's. Do not give, record or infer consent for a
review or any other owner decision.

Threat model (D41, owner accepted): IN SCOPE - accidental breakage of the live V2 stack (a plugin that fails to
load or loses a hook on V2, a verifier load check that passes vacuously) and loss of V2's working rollback
point. OUT OF SCOPE - hostile actors, compromised account, multi-user or enterprise concerns, symlink-alias
edge cases.

Risk class: HIGH (plugins loaded by the live V2 server, verifier load check, digest pin).
