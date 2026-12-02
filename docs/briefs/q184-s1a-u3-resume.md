RESUME NOTE (Tier 2, 02/12/26): A PC restart on 30/11 stopped the earlier U3 master and its writer. The host
worktree is clean at 4586e0f. Nothing is installed. The last writer saved a result commit:
6d0745a (refs/opencode-sandbox/result/ses_dd51536f4ffex5EFq4Hhc8d36G, baseline 1c57350), 7 files, +35/-441.
It has no evidence, no verify and no advice. Do not trust it.
1. If the writer can read 6d0745a, apply `git diff 4586e0f 6d0745a` as the start point. Check each part against
   the scope below, then do all the EVIDENCE items.
2. If the writer cannot read 6d0745a, build U3 from this brief.
3. Do the full lean flow in both conditions.
The next peak pause is 01:00 UTC on 03/12/26. The PEAK HOURS paragraph below is out of date; ignore it.

TIER 2 BRIEF: Q184 S1a unit U3 BUILD (delete the V1 branch of module 50; delete module 31). LEAN FLOW.

Write all agent text and the report in ASD-STE100 Simplified Technical English. Report only results and blockers.

U2 is on main as 4586e0f and is deployed. Repository: workflow repo. Worktree:
~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean. Branch: feat/q184-s1a-verifier. HEAD: 4586e0f.
Tier 2 created this branch. The worktree is clean. Build U3 only. Never commit, deploy, restart, run
derive --apply, or run the verifier against the real HOME.

PEAK HOURS: OpenCode work stops from 06:00 to 10:00 UTC on 30/11/26. Tier 2 sends a pause at about 05:30 UTC.
If you get the pause, stop the subagents, keep the sandbox work, and idle until Tier 2 tells you to continue.

APPROVED PLAN: Codex and Tier 2 approved the S1a plan with changes. The U3 part is complete in this brief.
Do not plan again. Do not open Gate 1 or Gate 2.

LEAN FLOW:
1. Give this brief verbatim to one pm-odd. The pm-odd is a pass-through only.
2. Use one gentle-ai-worker for the change and all fix cycles. Do not use odd-apply.
3. Use one gentle-ai-verify-lean to verify. This brief opts in to it by name. Do not use gentle-ai-verify.
4. Get one post-code advisor-* pass on the diff. This pass is mandatory. Use planner only if it is necessary
   to dispatch the advisor.

U3 SCOPE (line numbers are at 4586e0f):
A. verify/50-section-0-recover.sh: delete lines 20-180 (from `else` to the line before the outer `fi`).
   Keep line 7 (the `if`), lines 8-19 (the V2 checker) and line 181 (the outer `fi`). Keep lines 182-207 (the
   retired-model sweep and the recovery-only exit). All kept lines must be byte-identical.
   Lines 147 and 164 call functions that U1 deleted with module 32. They are in the deleted range.
B. Delete verify/31-recover-skills-agents.sh. Its two functions have callers only in the deleted range.
   Do not add a stub.
C. tests/test_verifier_v2_config.py, class Wiring:
   - Replace `test_v2_runs_the_checker_and_v1_keeps_every_recovery`. Keep its two V2 assertions (the major
     condition and v2-config-check.py) as the positive controls. Assert that each of the eight listed V1 strings
     is absent from module 50. Assert that the section has no V1 `else` branch. Use a name that is true.
   - Keep the assertion that the block closes before the shared checks. Rename that test.
D. tests/test_cli_config_mirror.py: delete only `test_the_recovery_section_runs_the_helper`. U3 makes it false.
   Keep all other tests in this file.
E. tests/test_verifier_v2_packages.py: add 30-recover-config.sh to `test_every_module_still_parses`. Add a test
   that 31 is absent from verify/ and from the manifest. Use module 30 as the control that is present in both.
   Use the existing `manifest_names()` helper. Update the RecoveryModuleSurface docstring: the V1 branch is gone.
   Change other tests only if this deletion makes them false. Print each such change and its reason.
F. Run `python3 scripts/verifier_manifest.py update`. The result must remove row 31, update row 50 and update
   the digest pin.

EXPECTED INTERMEDIATE STATE: verify/checkers/recover-cli-config.py has no caller after U3. Its file, manifest row
and behaviour tests stay until U4. This keeps U3 below the size cap. The falsifier for A and B is "a V2 run that
needs a deleted line or function". If you find one, stop and report it.

NOT IN U3: checkers/recover-cli-config.py, modules 52 and 53, and rollback docs (U4); modules 42, 57, 59, 60 and
oc-probe.sh (S1b); variables in 10-env.sh; help text, header comments and messages that mention recovery.
If U3 makes a variable unused or a text false, report its file and line. Do not change it. Include
verify/56-section-4-5-agents-registry.sh:3 in this check: say if a V2 check supports its "validated during
recovery" message.

SIZE: cap 600 authored lines. Deletions count. The regenerated manifest and pin do not count. Print numstat
against 4586e0f. If the measured size is more than 600, stop and report.

EVIDENCE:
1. Write tests first. Each new or changed absence assertion must be RED on 4586e0f and GREEN on U3. Print the RED
   output. The module 30 syntax check is GREEN on both. Prove that it can fail: run the same check on a
   temporary copy that has a syntax error. Print the result.
2. Show that the kept lines of module 50 (1-19 and 181-207) are byte-identical to 4586e0f.
3. Run the full verifier entry and `--recover-config-only` on 4586e0f and on U3 in an isolated fixture HOME. Use
   WORKFLOW_VERIFY_* paths and a fixture V2 prefix that reports 2. Print all exit codes and a diff of the outputs
   for each mode. Section 0 must print the same V2 checker result on both trees. The only expected differences
   are fixture-specific values. Give the true exit codes. Exit 1 and exit 3 are not green.
4. On U3, show that the V2 checker still reports drift: use one drifted fixture config root. Print the
   V2_CONFIG_ROOT_DRIFT line. This is the positive control for item 3.
5. Run these suites. If the sandbox environment causes failures, print the failure IDs on both trees:
   python3 -m unittest discover -s tests
   HOME="$(mktemp -d)" bun test tests/routing-guard
   python3 scripts/verifier_manifest.py check

DELIVERY: verify/, verify-workflow.sh and the health-check pin are protected paths. Try sandbox_apply or the result
install one time at most. Print the frozen apply-preview path, git diff --stat, test names, evidence and the
verifier report. Then send worker_done. Tier 2 runs the host suites. Codex reviews the diff. The owner commits.
Consent is the owner's. Do not give, record or infer consent for a review or any other owner decision.

Threat model (D41, owner accepted): IN SCOPE - accidental breakage of the live V2 stack (a V2 verifier run that
changes behaviour, passes vacuously, or loses a V2 check) and loss of V2's working rollback point. OUT OF SCOPE -
hostile actors, compromised account, multi-user or enterprise concerns, symlink-alias edge cases.

Risk class: HIGH (verifier gating, digest pin). SECURITY: keep prefix-only forced V2 and both digest gates.
