# Codex recheck: Q184 S2 U1 fix cycle 1 (your seq 1197 findings)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a plugin
that fails to load or loses a hook on V2, a verifier load check that passes vacuously) and loss of V2's
working rollback point. OUT OF SCOPE - hostile actors, compromised account, multi-user, symlink-alias edge
cases. Findings beyond it go under OUT_OF_SCOPE and do not block.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean, branch feat/q184-s2-plugins, base
a88801f. The candidate is the uncommitted diff (`git diff HEAD`; two new test files are staged as added).
Patch copy: ~/.local/state/q184/s2-u1-r2.diff (sha256 prefix 224c2245). Read-only: do not edit, do not run
tests.

Your seq 1197 verdict (verbatim): "High, verify/20-helpers.sh:101,131,166: require the post-dispose marker
on tracked factory exit zero and do not count a subscription as a hook. Before merge, fix real exit and
mutation controls (tests/test_plugin_load_check.py:35-58,76-90; both new absence tests), and verify the
restored verifier path and pin before rollback redeployment (s2-plan.md:123)."

Tier 2 changes since then:
- verify/20-helpers.sh: the setup probe counts only session.hook, tool.hook and agent.transform;
  event.subscribe is recorded but not counted. A tracked factory probe with exit 0 whose last line is not
  the post-dispose marker becomes status 7.
- Health plugin VERIFY_SCRIPT now points at the main checkout entry (workflow_optimisation-main).
- tests/test_plugin_load_check.py and both *_v2_only.py tests: real exit status and mutation controls.
- Size: 649 authored lines (450+/199-). Tier 2 accepts this over the 600 cap; the fixes are test controls.

Tier 2 host evidence: `verifier_manifest.py check` ok; unittest 1267 run OK (skipped=1); routing-guard 125
pass 0 fail; `bash -n verify/20-helpers.sh` ok; WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY=1 factory mode on
global-config/plugins: rc 0, all three plugins print "setup invoked ... dispose completed".

Check, file:line:
1. Each seq 1197 item is closed, or name what stays open.
2. The status 7 rule cannot reject a correct tracked plugin, and cannot pass one that skips dispose.
3. The rollback item (s2-plan.md:123): state if the plan text or the deploy runbook must change before merge.
4. The fix adds no vacuous pass and no new in-scope defect.

Verdict: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, the exact change), OUT_OF_SCOPE,
short SECURITY section. Under 250 words.
