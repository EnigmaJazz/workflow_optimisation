# Codex recheck 3: Q184 S2 U1 fix cycle 3 (your seq 1199 findings)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a plugin
that fails to load or loses a hook on V2, a verifier load check that passes vacuously) and loss of V2's
working rollback point. OUT OF SCOPE - hostile actors, compromised account, multi-user, symlink-alias edge
cases. Findings beyond it go under OUT_OF_SCOPE and do not block.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean, branch feat/q184-s2-plugins, base
a88801f. The candidate is the uncommitted diff (`git diff HEAD`). Patch copy: ~/.local/state/q184/s2-u1-r4.diff
(sha256 prefix 2fc1b6fc). Read-only: do not edit, do not run tests.

Your seq 1199 verdict (verbatim): "High, verify/20-helpers.sh:129,149-157: count only handles active when setup
returns and add a fatal control that disposes its only hook during setup. High, docs/upgrades/opencode-v2-operations.md:292
and s2-plan.md:123: verify the selected manifest against the modules beside the pinned absolute entry before
redeployment; SECURITY: the gate checks the derive checkout, not the runtime checkout; OUT_OF_SCOPE: none."

Changes since then:
- verify/20-helpers.sh: after setup returns, only handles not yet disposed count as hooks; zero for a tracked
  plugin exits 5. The post-cleanup undisposed check stays.
- tests/test_plugin_load_check.py: test_a_tracked_setup_that_disposes_its_only_hook_is_fatal (RED shown with the
  shell change reverted).
- docs/upgrades/opencode-v2-operations.md step (c): run `python3 <dir>/scripts/verifier_manifest.py check` in the
  runtime checkout <dir> that holds the pinned VERIFY_SCRIPT (the script reads its own checkout via Path(__file__),
  not cwd). The same text is in ~/.local/state/q184/s2-plan.md Rollback line (Tier 2).
- Size: 682 authored lines (482+/200-). Tier 2 accepts this.

Tier 2 host evidence: manifest check ok; unittest 1270 OK (skipped=1); routing-guard 125 pass 0 fail; factory
load-only rc 0.

Check: each seq 1199 item closed or still open; no vacuous control; no new in-scope defect. If only minor items
remain, say so and mark them NON-BLOCKING.

Verdict: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, the exact change), OUT_OF_SCOPE,
short SECURITY section. Under 200 words.
