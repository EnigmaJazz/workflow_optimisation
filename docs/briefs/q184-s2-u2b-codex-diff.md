# Codex diff review: Q184 S2 U2b (guard V2-only, strict server rule, section 50 fatal load check)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a plugin
that fails to load or loses a V2 hook, a load check that passes vacuously or fails the verifier on a
healthy V2 stack) and loss of V2's working rollback point. OUT OF SCOPE - hostile actors, compromised
account, multi-user, symlink-alias edge cases. Findings beyond it go under OUT_OF_SCOPE and do not block.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q184-s2-u2b, branch feat/q184-s2-u2b, base 0646ea3
(U2a on main; U1 3a2400e approved by you at seq 1200). The candidate is the uncommitted diff
(`git diff HEAD`; tests/test_v2_plugin_load_section50.py is intent-to-add). Patch copy:
~/.local/state/q184/s2-u2b-r1.diff (sha256 prefix a90e6152). Read-only: do not edit, do not run tests.

Plan: ~/.local/state/q184/s2-plan.md section 2, items F6, F7, F8, F11, F12 (F9, F10 done in U2a).

Implementer decisions:
1. The F8 call sits inside the OC_MAJOR=2 block of verify/50-section-0-recover.sh, guarded by RECOVERY_ONLY -eq 0.
2. The server rule is tracked-only; untracked server-bearing plugins load normally.
3. setupMissing is checked before serverPresent; both exit 6 with different messages.

Tier 2 host evidence: routing-guard 125 pass 0 fail; unittest 1276 OK (skipped=1); manifest check ok;
numstat +167/-90. Simulation of the post-deploy section 50 call: a copy of the live V2 plugins directory
with the three tracked files from the worktree, live node_modules linked, factory mode, policy fatal: rc 0.
Tracked plugins OK with dispose completed; untracked sandbox-tools.ts and reviewer-relay-transport.ts give
non-fatal setup-threw warnings; 00-routing-guard.ts and 01-peak-hours-guard.ts give REPORT_ONLY lines.
The same check on the current live directory (old guard) fails on the guard's server property, as expected
before deploy.

Check, file:line:
1. F6 removes only V1-only code; every V2 hook and core method the plan keeps is still reached.
2. F7 fails a tracked plugin with own server (exit 6, names file and property); untracked stays non-fatal.
3. F8 runs the fatal factory check on V2 only, never in recovery-only, and cannot fail a healthy V2 stack
   because of untracked plugins.
4. F11 and F12 tests test section 50 and the helper themselves, each with a positive control; no vacuous pass.
5. Manifest and health-check pin are regenerated consistently.
6. Rollback: a revert of U2b alone restores a working V2 stack (old guard with server passes the old rule).

Verdict: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, the exact change), OUT_OF_SCOPE,
short SECURITY section. Under 300 words.
