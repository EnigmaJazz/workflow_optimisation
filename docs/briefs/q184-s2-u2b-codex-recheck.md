# Codex recheck: Q184 S2 U2b fix cycle 1

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41): as in docs/briefs/q184-s2-u2b-codex-diff.md. Findings beyond it go under OUT_OF_SCOPE.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q184-s2-u2b, base 0646ea3, uncommitted diff.
Patch copy ~/.local/state/q184/s2-u2b-r2.diff (sha256 prefix 102b3843). Read-only: do not edit, do not run tests.

Your seq 1203 finding (msg_062205b28605): untracked import failures and timeouts were fatal in section 50.
Fix: verify/20-helpers.sh has one tracked-name list (:75-76); each file gets its own policy (:102-103):
tracked uses the caller's policy, untracked is advisory. Non-zero exit, timeout 124 and missing marker
(status 7) use the per-file policy. Directory unavailable, missing bun/timeout and no plugin files keep the
caller's policy. The probe receives PLUGIN_LOAD_CHECK_TRACKED; the JS trackedNames copy is gone.
Tests: tests/test_v2_plugin_load_section50.py:96,104,111,117 (untracked import failure and timeout pass
with an advisory line; tracked import failure and timeout fail). The timeout cases use a bun shim that
exits 124. Both untracked tests failed before the fix ("1 != 0").

Side effect for you to judge: verify/57 (unchanged, V1 tree check_plugin_loads "$PLUGINS_DIR" factory)
now also reports untracked per-file failures as advisory.

Tier 2 evidence: routing-guard 125 pass 0 fail; unittest 1280 OK (skipped=1); manifest check ok (both
layers regenerated); numstat +213/-97.

Check: the finding is closed; no new in-scope defect; the verify/57 side effect is acceptable or not.
Verdict: APPROVE or CHANGES REQUIRED (severity + file:line + exact change), OUT_OF_SCOPE, SECURITY. Under 200 words.
