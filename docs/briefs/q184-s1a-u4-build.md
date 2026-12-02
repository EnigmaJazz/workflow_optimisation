TIER 2 BRIEF: Q184 S1a unit U4 BUILD (delete the V1 branches of modules 52 and 53; delete recover-cli-config.py;
correct the text that U3 made false). LEAN FLOW.

Write all agent text and the report in ASD-STE100 Simplified Technical English. Report only results and blockers.

U3 is on main as b9b7fac and is deployed. Repository: workflow repo. Worktree:
~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean. Branch: feat/q184-s1a-verifier. HEAD: b9b7fac.
Tier 2 made this branch. The worktree is clean. Build U4 only. Never commit, deploy, restart, run derive --apply,
or run the verifier against the real HOME.

PEAK HOURS: OpenCode work stops from 01:00 UTC on 03/12/26. If Tier 2 sends a pause, stop the subagents, keep the
sandbox work, and idle until Tier 2 tells you to continue.

APPROVED PLAN: Codex and Tier 2 approved the S1a plan. U4 is its last unit. The V2 rollback docs landed in U1, so
U4 has no docs change. Do not plan again. Do not open Gate 1 or Gate 2.

LEAN FLOW:
1. Give this brief verbatim to one pm-odd. The pm-odd is a pass-through only.
2. Use one gentle-ai-worker for the change and all fix cycles. Do not use odd-apply.
3. Use one gentle-ai-verify-lean to verify. This brief opts in to it by name. Do not use gentle-ai-verify.
4. Get one post-code advisor-* pass on the diff. This pass is mandatory. Use planner only if it is necessary
   to dispatch the advisor.

U4 SCOPE (line numbers are at b9b7fac):
A. verify/52-section-2-systematic-install.sh: delete lines 30-175 (from the column-zero `else` to the inner `fi`).
   Keep lines 1-29 and line 176 (the outer `fi`) byte-identical. Do not re-indent.
B. verify/53-section-2b-magic-context.sh: delete lines 17-107 (same shape). Keep lines 1-16 and 108 byte-identical.
   For A and B: first confirm that line 176 (52) and line 108 (53) close the `if` at line 4 (52) and line 3 (53).
   If not, stop and report.
C. Delete verify/checkers/recover-cli-config.py and its manifest row. It has no caller after U3.
   tests/test_cli_config_mirror.py: delete the Recovery and RealSource classes and the RECOVER constant.
   Keep Wiring, Prune and Approval if they stay true. If Wiring tests only V1 recovery paths, report it.
D. verify/50-section-0-recover.sh lines 3-6: the comments say "Recover" and "the V1 files below". Make them true
   for the V2-only section. Change comments only. Do not change the echo text (tests and logs read it).
E. verify/56-section-4-5-agents-registry.sh:3 prints "ok: ... (validated during recovery)". No V2 check is behind
   it. Codex found that verify/58-section-7-recipe.sh:359-377 checks canonical routing in the full run. Change
   the message so that it says where the check occurs. Do not print "ok" for a check that this line does not do.
F. verify/10-env.sh: correct the --recover-config-only help text (lines 19-22) for V2: it checks the V2 config
   root and repairs nothing. Delete each variable that has no reader in verify/, verify-workflow.sh, scripts/ or
   tests/ after U4. Search for each name before you delete it. Print the search for each deleted name.
   Do not delete a variable with a reader. Do not change WORKFLOW_VERIFY_* override names that tests set.
G. Update the tests that A-F make false. Add absence tests: the V1 branch of 52 and 53 is gone, with the V2
   branch strings as positive controls; recover-cli-config.py is absent from verify/checkers/ and the manifest,
   with v2-config-check.py as the control present in both.
H. Run `python3 scripts/verifier_manifest.py update`. Rows 52, 53, 50, 56, 10 and the checker row change, and
   the digest pin changes.

The falsifier for A, B and C is "a V2 run that needs a deleted line or file". If you find one, stop and report.

NOT IN U4: modules 42, 57, 59, 60 and oc-probe.sh (S1b); workflow-health-check.ts:84 stale path (S2); docs (S3).
If U4 makes some other text false or a variable unused outside this list, report its file and line.

SIZE: cap 600 authored lines. Deletions count. The regenerated manifest and pin do not count. Print numstat
against b9b7fac. If the measured size is more than 600, stop and report.

EVIDENCE:
1. Write tests first. Each new absence assertion must be RED on b9b7fac and GREEN on U4. Print the RED output.
2. Show that the kept lines of 52 (1-29, 176) and 53 (1-16, 108) are byte-identical to b9b7fac.
3. Run the full verifier entry and `--recover-config-only` on b9b7fac and on U4 in an isolated fixture HOME. Use
   WORKFLOW_VERIFY_* paths and a fixture V2 prefix that reports 2. Print all exit codes and a diff of the outputs
   for each mode. Sections 2 and 2b must print the same V2 result on both trees. The only expected differences
   are fixture-specific values and the section 4 message (E). Give the true exit codes. Exit 1 and exit 3 are
   not green.
4. Run these suites. If the sandbox environment causes failures, print the failure IDs on both trees:
   python3 -m unittest discover -s tests
   HOME="$(mktemp -d)" bun test tests/routing-guard
   python3 scripts/verifier_manifest.py check

DELIVERY: verify/, verify-workflow.sh and the health-check pin are protected paths. Try sandbox_apply or the result
install one time at most. Print the frozen apply-preview path, git diff --stat, test names, evidence and the
verifier report. Then send worker_done. If worker_done fails, report in the terminal. Tier 2 runs the host suites.
Codex reviews the diff. The owner commits. Consent is the owner's. Do not give, record or infer consent for a
review or any other owner decision.

Threat model (D41, owner accepted): IN SCOPE - accidental breakage of the live V2 stack (a V2 verifier run that
changes behaviour, passes vacuously, or loses a V2 check) and loss of V2's working rollback point. OUT OF SCOPE -
hostile actors, compromised account, multi-user or enterprise concerns, symlink-alias edge cases.

Risk class: HIGH (verifier gating, digest pin). SECURITY: keep prefix-only forced V2 and both digest gates.
