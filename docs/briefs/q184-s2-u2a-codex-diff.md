# Codex diff review: Q184 S2 U2a (routing-guard suites to V2 setup; U1 carry-overs)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a plugin
that fails to load or loses a hook on V2, a test port that passes vacuously and hides lost V2 behaviour)
and loss of V2's working rollback point. OUT OF SCOPE - hostile actors, compromised account, multi-user,
symlink-alias edge cases. Findings beyond it go under OUT_OF_SCOPE and do not block.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q184-s2-u2a, branch feat/q184-s2-u2a, base 3a2400e
(U1, approved by you at seq 1200 and deployed). The candidate is the uncommitted diff (`git diff HEAD`;
tests/routing-guard/v2-harness.ts is intent-to-add). Patch copy: ~/.local/state/q184/s2-u2a-r1.diff
(sha256 prefix 397ba1e1). Read-only: do not edit, do not run tests.

Plan: ~/.local/state/q184/s2-plan.md section 2 (U2, F9 and F10) and section 3 (split rule). U2a is the
harness rewrite and port with the guard's `server` export still present. U2b (later) removes guard
serverV1 (F6), makes the strict rule fatal (F7), adds the section 50 check (F8), F11 and F12.
U2a also carries the U1 carry-overs: fold *_dual_mode.py into *_v2_only.py; normalizeModel V1 spellings;
pin test compares the source pin with the manifest pin; main-entry test checks the full path.

Tier 2 decisions:
- U2a must not touch global-config/plugins/systematic-routing-guard.ts or verify/*. Confirmed: it does not.
- Size: +377/-379 (756). Tier 2 accepts it over the 600 cap: about 230 lines are tests moved between files.
- normalizeModel keeps the string form and providerId; the implementer could not show they are V1-only.

Tier 2 host evidence on the candidate: routing-guard 125 pass 0 fail; unittest 1268 run OK (skipped=1);
`verifier_manifest.py check` ok. Implementer RED proof on scratch copies of the guard: no .agent disk write
fails the cross-instance case; a missing agent that keeps the old binding fails case 1161; in-memory binding
reads fail case 1171.

Check, file:line:
1. Every deleted V1 test (7:159, 7:171) has no V2 behaviour left untested. Each ported case (1083, 1148,
   1161, 1171) still asserts the original V2-relevant behaviour, through setup hooks only.
2. The second setup instance (F10, routing-guard-v2.test.ts) proves cross-instance persistence through disk,
   with sessions that carry .parent and reads through execute.after.
3. v2-harness.ts drives the hooks the way the V2 host does; no harness shortcut makes a case pass vacuously.
4. The merged *_v2_only.py files lose no assertion that the dual_mode files had, except V1-shape checks.
5. The new pin and main-entry tests have positive controls and can fail.
6. U2a alone leaves the V2 stack and the suites green.

Verdict: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, the exact change), OUT_OF_SCOPE,
short SECURITY section. Under 300 words.
