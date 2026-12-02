# Codex diff review: Q184 S2 U1 (health-check and astra plugins V2-only; load rule requires setup)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a plugin
that fails to load or loses a hook on V2, a verifier load check that passes vacuously) and loss of V2's
working rollback point. OUT OF SCOPE - hostile actors, compromised account, multi-user, symlink-alias edge
cases. Findings beyond it go under OUT_OF_SCOPE and do not block.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean, branch feat/q184-s2-plugins, base
a88801f. The candidate is the uncommitted diff (`git diff`, two new test files are intent-to-add). Patch copy:
~/.local/state/q184/s2-u1.diff (sha256 prefix d3fe8dd8). Read-only: do not edit, do not run tests.

Plan: ~/.local/state/q184/s2-plan.md section 1 (U1) and section 4, with your plan findings from seq 1186
and seq 1187. Build brief: docs/briefs/q184-s2-u1-build.md in the tracker repo (Codex additions A-E).

Tier 2 decisions:
- Moved to U2: the F2 normalizeModel V1 spellings (about 4 lines) and the rename of
  tests/test_*_dual_mode.py to *_v2_only.py (the old files stay modified in U1; the new *_v2_only.py files
  hold new tests). Two advisor SHOULD-FIX items also go to U2 (pin test compares a recomputed digest, not the
  manifest pin; main-entry test checks directory names).
- Size: 604 authored lines (406+/198-, new files included). Tier 2 accepts the 4 lines over the cap.

Tier 2 host evidence on the candidate: `verifier_manifest.py check` ok; unittest 1266 run OK (skipped=1);
routing-guard 125 pass 0 fail; `bash -n verify/20-helpers.sh` ok; WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY=1 factory
mode on global-config/plugins: rc 0, all three plugins "setup invoked ... dispose completed", the guard still
dual.

Check, file:line:
1. Both plugins keep every V2 hook; nothing removed has a V2 caller. The health plugin hashes and runs the
   main checkout entry, and its pin matches that entry after the owner's merge.
2. The load rule (verify/20-helpers.sh) can fail: a tracked plugin with no callable setup, zero hooks, or a
   throwing disposer fails; the success marker prints only after dispose. Pre-major scan stays advisory;
   recovery-only runs no factory probe. The guard (still dual) passes.
3. Codex additions A-E of the build brief are met.
4. Test changes add no vacuous pass; new absence tests have positive controls.
5. U1 alone leaves the V2 stack and the suites green.

Verdict: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, the exact change), OUT_OF_SCOPE,
short SECURITY section. Under 300 words.
