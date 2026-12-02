# Codex recheck 2: Q184 S2 U1 fix cycle 2 (your seq 1198 findings)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a plugin
that fails to load or loses a hook on V2, a verifier load check that passes vacuously) and loss of V2's
working rollback point. OUT OF SCOPE - hostile actors, compromised account, multi-user, symlink-alias edge
cases. Findings beyond it go under OUT_OF_SCOPE and do not block.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean, branch feat/q184-s2-plugins, base
a88801f. The candidate is the uncommitted diff (`git diff HEAD`). Patch copy: ~/.local/state/q184/s2-u1-r3.diff
(sha256 prefix d794910c). Read-only: do not edit, do not run tests.

Your seq 1198 verdict (verbatim): "High, verify/20-helpers.sh:123-152 and tests/test_plugin_load_check.py:18,62-94:
require disposal of registered handles and add a no-op-cleanup failure control; Medium, verify/20-helpers.sh:152-167:
use a separate completion channel so shutdown diagnostics cannot cause status 7, and add a passing control. High,
s2-plan.md:123 and docs/upgrades/opencode-v2-operations.md:292: before merge, require a pre-redeployment check of the
selected revision's absolute verifier path, digest and manifest; the a88801f path still differs from baseline bytes."

Changes since then:
- verify/20-helpers.sh: each stub dispose sets a flag; a tracked plugin that leaves a handle undisposed exits 5.
  The probe writes the marker to $PLUGIN_LOAD_CHECK_MARKER (scratch file, deleted before each plugin) only after
  cleanup succeeds; status 7 when the file is missing or wrong. The last-line check is removed.
- tests/test_plugin_load_check.py: no-op-cleanup failure control; passing control that logs on process exit after
  the marker. V2_SETUP fixture and tests/test_verifier_v2_mode.py DUAL fixture now dispose their handles.
- docs/upgrades/opencode-v2-operations.md "The whole stack" row: required pre-redeployment check (path exists,
  sha256 equals VERIFY_SCRIPT_SHA256, verifier_manifest.py check), with the a88801f note.
- ~/.local/state/q184/s2-plan.md Rollback line: the same check, by Tier 2.
- Size: 674 authored lines (474+/200-). Tier 2 accepts this over the 600 cap.

Tier 2 host evidence: manifest check ok; unittest 1269 OK (skipped=1); routing-guard 125 pass 0 fail; factory
load-only rc 0. Implementer showed each new control RED with its shell change reverted.

Check: each seq 1198 item closed or still open; no vacuous control; no new in-scope defect.

Verdict: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, the exact change), OUT_OF_SCOPE,
short SECURITY section. Under 200 words.
