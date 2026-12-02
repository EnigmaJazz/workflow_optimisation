# Codex diff review: Q184 S1a U4 (delete the V1 branches of modules 52 and 53; delete recover-cli-config.py)

Write all text in ASD-STE100 Simplified Technical English.

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. If a consent prompt appears,
stop and report. Never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a V2 verifier
run that changes behaviour, passes vacuously, or loses a V2 check) and loss of V2's working rollback point; test
vacuity. OUT OF SCOPE - hostile actors, compromised account, multi-user, symlink-alias edge cases. Put findings
beyond this model under OUT_OF_SCOPE. They do not block.

Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean. Branch: feat/q184-s1a-verifier.
HEAD: b9b7fac (U3). Do not edit files. Do not run tests.
Candidate: the uncommitted tree, `git diff b9b7fac` (11 files, +78/-392). The same patch is
~/.local/state/q184/s1a-u4.diff (sha256 starts 121fb244793dbfc4).
Spec: ~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q184-s1a-u4-build.md.

Evidence that Tier 2 observed on the host:
- unittest: 1261 run, OK (skipped=1). Routing guard: 125 pass. Manifest and pin: current. `bash -n` passes.
- Module 52 lines 1-29 and 176, and module 53 lines 1-16 and 108 (at b9b7fac), are the whole new files, byte-identical.
- OPENCODE_CACHE_DIR, PACKAGES_DIR, MAGIC_PACKAGES_DIR and RECOVERY_RUN_ID have no reader outside the new absence tests.

Evidence that only the worker reported: 5 absence tests RED on b9b7fac. In an isolated fixture HOME, the full entry
and --recover-config-only exit 1 on both trees; sections 2 and 2b print the same V2 result; the output differs only
in the section 4 message and one fixture sha256. This is a comparison, not a green run. Fix cycle 1 (advisor
F-U4-1) added tests/test_v2_config.py test_the_approved_plugin_list_stays_empty, because the deleted RealSource
class was the only test that global-config/cli.json keeps `plugins == []`.

Reported, not changed: verify-workflow.sh:14-20 recovery text (S3); CLAUDE.md:43 --recover-config-only text;
verify/56:3 names recipe line numbers that no test binds.

Check these items:
1. No entry mode (full, recovery-only, behavioral, load-only, health plugin) reaches a deleted line, file or variable.
   The V2 branches of 52 and 53 are unchanged.
2. The deletion of recover-cli-config.py and the RealSource and Recovery tests loses no V2 check. The new
   cli.json test is a correct replacement.
3. The section 4 message (56:3) no longer prints "ok" for a check it does not do, and its text is correct.
4. The 10-env.sh help text is correct for V2.
5. The manifest rows and the health-check pin agree. Both digest gates are intact. Prefix-only forced V2 is unchanged.
6. The new and changed tests are not vacuous. Each absence assertion has a positive control.

Verdict: APPROVE or CHANGES REQUIRED. Give in-scope findings only, with severity and file:line. Give a unified diff
for each simple fix. Add OUT_OF_SCOPE and a short SECURITY section. Use fewer than 300 words. Put the full verdict
in the worker_done body.
