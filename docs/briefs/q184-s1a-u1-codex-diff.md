# Codex diff review: Q184 S1a U1 (V1 refusal + test retargeting + pin move + delete module 32)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a V2 verifier
run that changes behaviour, passes vacuously, or loses a V2 check) and loss of V2's working rollback point; test
vacuity. OUT OF SCOPE - hostile actors, compromised account, multi-user, symlink-alias edge cases. Findings beyond
it go under OUT_OF_SCOPE and do not block.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean, branch feat/q184-s1a-verifier, HEAD
ff3080f. Do not run tests. Do not edit. Candidate: the uncommitted tree, `git diff ff3080f` (9 files, +132/-330;
also ~/.local/state/q184/s1a-u1.diff). Spec: docs/briefs/q184-s1a-u1-build.md in the tracker repo
~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec (your plan findings, msg_af5d719aee4a, are
folded in as A-F).

Tier 2 host evidence: unittest 1258 run OK (skipped 1); routing-guard 125 pass; manifest ok. RED: putting back
ff3080f's verify/21 alone fails 9 tests in tests.test_verifier_v2_mode (both new refusal tests, t2e, t2h, t_b1,
t_b1b, load-only, two WorkspaceDerivation); restoring U1 passes 66.

Master's post-code advisor said NOT READY (F1-F7); the master closed them by inspection. Judge yourself, in
particular: F1 a prefix binary reporting 1 with no PATH opencode yields OPENCODE_MAJOR_UNKNOWN, not V1_RETIRED;
F6 the UNKNOWN message wording in that case. Module 50's V1 branch still calls the deleted 32 functions
(50:147, :164); it is dead after the refusal and U3 removes it. Confirm it is unreachable from every entry.

Check: refusal covers forced and detected 1 before any V1 code runs; forced-2 prefix-only rule and both digest
gates intact; read_verify_script_pin moved verbatim and 57:55/:394 still resolve; tests keep the forced-2 control
and are not vacuous; the new V2 rollback docs are correct and never start V1.

Verdict: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, a unified diff for each simple fix),
OUT_OF_SCOPE, short SECURITY section. Under 300 words.
