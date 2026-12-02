# Codex plan review: Q184 S2 (remove the V1 entries from the plugins)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a plugin
that fails to load or loses a hook on V2, a guard rule that loses test coverage, a verifier load check that
passes vacuously) and loss of V2's working rollback point. OUT OF SCOPE - hostile actors, compromised
account, multi-user, symlink-alias edge cases. Findings beyond it go under OUT_OF_SCOPE and do not block.

Owner decisions in force: V1 is retired and its code removed (Q184); V2's own known-good point is the
rollback. secure-opencode.service is stopped and disabled; the verifier refuses major 1 (S1a U1). S1b
(verify modules 42, 57, 59, 60, checkers/oc-probe.sh) is not done and is out of S2. Do not reopen these.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean, branch feat/q184-s2-plugins,
HEAD a88801f (= workflow main). Read-only: do not edit, do not run tests.

Candidate plan (master, post-advice): ~/.local/state/q184/s2-plan.md (sha256 2f3b4973...). Read it whole.
Scope brief: docs/briefs/q184-s2-plan.md in the tracker repo (pasted scope is in the plan's section 1).

Tier 2 decisions on the plan (judge the plan with these applied):
- Section 2: option A. A fatal load check of $V2_CONFIG_ROOT/plugins goes in verify/50-section-0-recover.sh
  (after major detection). verify/57 is not touched.
- Units: S2-U1 = health-check + astra + 20-helpers + module 50 call + their tests + docs; S2-U2 = routing
  guard + routing-guard suite port. Cap 600 authored lines per unit.

Check, file:line on a88801f:
1. After each unit, every plugin still loads on V2 and registers the same hooks through `setup`. Nothing
   removed (serverV1, addAliasesV1, AgentConfig, taskPermission, V1 modelID spellings, guard core methods)
   has a V2 caller.
2. The new check_plugin_loads rule and the module 50 call can fail: a tracked plugin with `server`, with no
   `setup`, or whose `setup` registers no hook fails the V2 verifier. The stub context is enough for all
   three plugins' `setup`. Section 50's other V2 checks are unchanged.
3. The routing-guard port keeps every core-behaviour case (KEEP/PORT/DELETE lists in section 3). Name any
   core rule that loses its only test. The 3 deletions are V1-only.
4. Test changes add no vacuous pass; each absence test is RED on a88801f and has a positive control.
5. Each unit alone leaves `python3 -m unittest discover -s tests`, the routing-guard bun suites and
   `verifier_manifest.py check` green; U1 does not need U2.
6. Deploy order (plan section 5, C6): the health plugin's new VERIFY_SCRIPT path and its pin match the
   deployed main checkout after the owner's merge, derive --apply and restart.

Verdict: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, the exact plan change), OUT_OF_SCOPE,
short SECURITY section. Under 350 words.
