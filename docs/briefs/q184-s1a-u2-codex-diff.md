# Codex diff review: Q184 S1a U2 (delete V1 recovery functions in module 30; delete module 54)

Write all text in ASD-STE100 Simplified Technical English.

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. If a consent prompt appears,
stop and report. Never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a V2 verifier
run that changes behaviour, passes vacuously, or loses a V2 check) and loss of V2's working rollback point; test
vacuity. OUT OF SCOPE - hostile actors, compromised account, multi-user, symlink-alias edge cases. Put findings
beyond this model under OUT_OF_SCOPE. They do not block.

Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean. Branch: feat/q184-s1a-verifier.
HEAD: c3ff954 (U1). Do not edit files. Do not run tests.
Candidate: the uncommitted tree, `git diff c3ff954` (6 files, +50/-539). The same patch is
~/.local/state/q184/s1a-u2.diff (sha256 starts ff83c0274e2b8118).
Spec: ~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q184-s1a-u2-build.md.
It includes your U2 plan findings (msg_af5d719aee4a).

Evidence that Tier 2 observed on the host:
- unittest: 1261 run, OK (skipped=1). Routing guard: 125 pass. Manifest and pin: current.
- Module 30 lines 1-59 are byte-identical to c3ff954. `bash -n` passes for all modules and the entry.
- RED: the new test file against the c3ff954 modules gives 3 failures.
- The patch passes `git apply --check` on main.

Evidence that only the worker reported (Tier 2 did not repeat it): in an isolated fixture HOME, the full verifier
entry exits 1 on both trees, with 29 failed checks each. The output differs only in temporary paths and the two
removed section 2c lines. This is a comparison. It is not a green run.

Known and deferred to U3: verify/50-section-0-recover.sh:23,40 still call the deleted functions in its V1 branch;
tests/test_verifier_v2_config.py:119-121 still expects those calls; test_every_module_still_parses does not
include module 30. PLUGIN_CACHE_INTEGRITY_HELPER, PLUGIN_QUARANTINE_DIR and TUI_CONFIG_SOURCE have no reader in
verify/ and stay in 10-env.sh. Say if one of these must be fixed in U2.

Check these items:
1. No entry mode reaches module 50 with major != 2 (full, recovery-only, behavioral, load-only, health plugin).
2. The kept function has all that module 62 line 9 needs. No V2 code used a deleted function or module 54.
3. The removal of module 54 loses no V2 check. No code or current document still needs it.
4. The module 21 change is message text only. The new text is correct when the prefix reports 1. The marker, exit
   code, detection order and prefix-only forced V2 are unchanged.
5. The manifest rows and the health-check pin agree. Both digest gates are intact.
6. The new tests are not vacuous. All section-57 assertions are unchanged.

Verdict: APPROVE or CHANGES REQUIRED. Give in-scope findings only, with severity and file:line. Give a unified diff
for each simple fix. Add OUT_OF_SCOPE and a short SECURITY section. Use fewer than 300 words. Put the full verdict
in the worker_done body.
