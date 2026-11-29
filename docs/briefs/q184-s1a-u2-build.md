TIER 2 BRIEF: Q184 S1a unit U2 BUILD (delete the V1 recovery functions in module 30; delete module 54). LEAN FLOW.

Write all agent text and the report in ASD-STE100 Simplified Technical English. Report only results and blockers.

U1 is on main as c3ff954 and is deployed. Repository: workflow repo. Worktree:
~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean. Branch: feat/q184-s1a-verifier. HEAD: c3ff954.
Tier 2 created this branch. The worktree is clean. Build U2 only. Never commit, deploy, restart, run
derive --apply, or run the verifier against the real HOME.

APPROVED PLAN: Codex and Tier 2 approved the S1a plan with changes. The U2 part is complete in this brief.
Do not plan again. Do not open Gate 1 or Gate 2.

LEAN FLOW:
1. Give this brief verbatim to one pm-odd. The pm-odd is a pass-through only.
2. Use one gentle-ai-worker for the change and all fix cycles. Do not use odd-apply.
3. Use one gentle-ai-verify-lean to verify. This brief opts in to it by name. Do not use gentle-ai-verify.
4. Get one post-code advisor-* pass on the diff. This pass is mandatory. Use planner only if it is necessary
   to dispatch the advisor.

U2 SCOPE:
A. verify/30-recover-config.sh: keep lines 1-59 (`write_cache_prune_approval`) byte-identical. Delete
   `recover_opencode_config` (61-350) and `recover_tui_config` (352-524). Module 62 line 9 uses the kept function.
B. Delete verify/54-section-2c-package-integrity.sh. On V2 it only prints a skip line. Do not add a stub.
   Keep the cache-integrity helper script and its own tests.
C. tests/test_verifier_v2_packages.py: remove 54 from the module list (about 259-262). Update the test at about
   275-287: assert that 54 is absent from verify/ and from the manifest, and that a control module (57) is present
   in both. Keep all the section-57 assertions unchanged. Rename the test if its name becomes false.
D. Add a test that module 30 defines `write_cache_prune_approval` and does not define the two deleted functions.
   The first assertion is the positive control. Update other tests only if this deletion makes them false.
   Print each such change and its reason.
E. verify/21-opencode-major.sh (U1 advisory F6): the OPENCODE_MAJOR_UNKNOWN text must not say that the prefix
   reports no supported major when the prefix reports 1. Change only the message text. Keep the marker, exit code
   and detection order unchanged.
F. Run `python3 scripts/verifier_manifest.py update`. The result must remove row 54 and update the digest pin.

EXPECTED INTERMEDIATE STATE: the V1 branch of verify/50-section-0-recover.sh still contains calls to the deleted
functions. U1 makes that branch unreachable. U3 deletes it. The falsifier is "module 50 reached with major != 2".
If you find such a path, stop and report it.

NOT IN U2: modules 31, 50, 52, 53 and recover-cli-config.py (U3-U4); modules 42, 57, 59, 60 and oc-probe.sh (S1b);
variables in 10-env.sh. If U2 leaves a variable unused, report it. Do not delete it.

SIZE: cap 600 authored lines. Deletions count. The regenerated manifest and pin do not count. Print numstat
against c3ff954. If the measured size is more than 600, stop and report.

EVIDENCE:
1. Write tests first. Each new or changed absence assertion must be RED on c3ff954 and GREEN on U2. Print the RED output.
2. Show that lines 1-59 of module 30 are byte-identical to c3ff954.
3. Run the full verifier entry on c3ff954 and on U2 in an isolated fixture HOME. Use WORKFLOW_VERIFY_* paths and a
   fixture V2 prefix that reports 2. Print both exit codes and a diff of the outputs. The only expected
   differences are the removed section 2c lines and fixture-specific values. Name an incomplete result, for
   example exit 3. Exit 3 is not green.
4. Run these suites:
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
