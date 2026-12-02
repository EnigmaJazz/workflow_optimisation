# Codex diff review: Q184 S1a U3 (delete the V1 branch of module 50; delete module 31)

Write all text in ASD-STE100 Simplified Technical English.

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. If a consent prompt appears,
stop and report. Never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a V2 verifier
run that changes behaviour, passes vacuously, or loses a V2 check) and loss of V2's working rollback point; test
vacuity. OUT OF SCOPE - hostile actors, compromised account, multi-user, symlink-alias edge cases. Put findings
beyond this model under OUT_OF_SCOPE. They do not block.

Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean. Branch: feat/q184-s1a-verifier.
HEAD: 4586e0f (U2). Do not edit files. Do not run tests.
Candidate: the uncommitted tree, `git diff 4586e0f` (7 files, +36/-441). The same patch is
~/.local/state/q184/s1a-u3.diff (sha256 starts 5ffd8c7463e8f06e).
Spec: ~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q184-s1a-u3-build.md.

Evidence that Tier 2 observed on the host:
- unittest: 1262 run, OK (skipped=1). Routing guard: 125 pass. Manifest and pin: current. `bash -n` passes for
  all modules and the entry.
- verify/50-section-0-recover.sh: the kept lines (1-19 and 181-207 at 4586e0f) are byte-identical in the new file.
- No file outside the tests names recover_reviewed_router_skills, recover_agents_file or 31-recover.

Evidence that only the worker reported (Tier 2 did not repeat it): three absence tests RED on 4586e0f and GREEN on
U3. In an isolated fixture HOME, --recover-config-only exits 0 on both trees with the same section 0. The full entry
exits 1 on both trees with the same 10 fixture failures. This is a comparison, not a green run. The drift fixture
prints V2_CONFIG_ROOT_DRIFT on U3.

Known and deferred (reported, not changed): verify/50:3-5 banner text; verify/10-env.sh:19-21 help and :47,54,57,93
unused variables; verify/56-section-4-5-agents-registry.sh:3 "validated during recovery" message;
verify/checkers/recover-cli-config.py has no caller (U4). Say if one of these must be fixed in U3.

Check these items:
1. The V2 path of module 50 is unchanged, and no entry mode (full, recovery-only, behavioral, load-only, health
   plugin) now reaches a removed line or function.
2. Module 31 had no V2 caller. Its removal loses no V2 check.
3. The manifest rows and the health-check pin agree. Both digest gates are intact. Prefix-only forced V2 is unchanged.
4. The new and changed tests are not vacuous. Each absence assertion has a positive control.
5. The deferred items above do not make a V2 run pass vacuously.

Verdict: APPROVE or CHANGES REQUIRED. Give in-scope findings only, with severity and file:line. Give a unified diff
for each simple fix. Add OUT_OF_SCOPE and a short SECURITY section. Use fewer than 300 words. Put the full verdict
in the worker_done body.
