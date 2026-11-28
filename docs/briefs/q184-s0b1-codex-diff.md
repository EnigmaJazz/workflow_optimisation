# Codex diff review: Q184 S0b-1, guard the verifier's V1 legacy surface on V2 (lean route)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a V2
verifier run that mutates ~/.config/opencode, reads or fails on V1 state, passes vacuously) and loss of a
working V1 rollback (V1 verifier behaviour must not change); test vacuity. OUT OF SCOPE - hostile actors,
compromised account, multi-user, symlink-alias edge cases. Findings beyond it go under OUT_OF_SCOPE.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean (HEAD 8cd9a8b). Do not run tests.
Do not edit. Candidate: `git diff 8cd9a8b 709d274` (result ref refs/opencode-sandbox/result/
ses_ddc9149c5ffet6cd1RWmR8Nhfq; its baseline 5e4aec7 has the same tree as 8cd9a8b). 5 files, 146+/9-;
authored 149 (manifest/pin 6 regenerated).

Approved plan: `~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q184-s0b-master-plan-r2.md`,
sections B (57 guards G1-G3), C (55 info line) and the S0b-1 tests T3, T3b, T3c, T5. Detection is unchanged
in this unit. Your plan review: msg_1b6d38675f17.

Tier 2 host evidence on a copy of 709d274: unittest 1243 run, 1 error (a test that needs `git show HEAD:`,
absent in an archive copy; passes in a checkout), skipped 1; manifest ok; routing-guard 125 pass.

Deviation the master reported itself: in `verify/57-section-6-plugin-mirrors.sh` G1 removes the `fi` that
closed `if [ ! -f "$HEALTH_PLUGIN_SOURCE" ]` and re-closes it after the astra block, so on V1 the routing-
guard mirror, the `plugins/lib` mirror and the astra checks are skipped when the health plugin source is
missing. Its proposed remedy is net-zero lines: restore that `fi`, close G1's `else` before the routing-guard
block, drop the two trailing closers. Say whether that remedy is right, and give it as a unified diff.

Check, with file:line evidence: on V2 no write or read of V1 state remains in 57 or 55; V1 behaviour is
unchanged apart from the deviation above; the 55 line never calls skip(); tests have real positive controls
and a matching synthetic digest, no real HOME; the re-pin is consistent. Verdict: APPROVE or CHANGES
REQUIRED (in-scope only, severity + file:line, a unified diff for each simple fix), OUT_OF_SCOPE, short
SECURITY section. Under 500 words.
