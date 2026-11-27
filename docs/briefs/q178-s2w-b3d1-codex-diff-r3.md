# Codex diff recheck round 3: Q178 S2w B3d-1 (main-mode publish)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none.

Threat model (D41, owner standing rule; review against this): IN SCOPE - mistakes, stale or leftover
state (scratch dirs, inherited ACL/xattrs, hardlinks), symlinks and unexpected file types, files that
changed between plan and publish, partial failure reported honestly (every message names what landed),
reviewer (non-main) mode unchanged from fbdabae. OUT OF SCOPE - a hostile process running as the owner
during the run (mid-run swaps, races inside derive's own 0700 work dir), a compromised account,
multi-user attackers, setuid/setgid modes (config files never carry them). Findings that matter only
out of scope go under OUT_OF_SCOPE, one line each, and never make the verdict CHANGES REQUIRED.

Review the UNCOMMITTED diff in ~/ai-workspace/worktrees/workflow_optimisation/q178-s2w (branch
feat/q178-s2w) against base fbdabae: `git diff fbdabae -- scripts/derive-v2-config.py tests/test_derive_v2_config.py`
(978 changed lines: script 355/83, tests 527/13). Ignore untracked odd/ files. Do not run tests (Tier 2 on
the host: 1469 OK, skipped 1; manifest ok; every new B3d-1 test fails or errors on a clean fbdabae tree,
T9/T10 controls pass there). Do not edit.

Your round 2 (msg_3a732813efb2) and how each was handled:
- HIGH leaf name / bytes / mode unbound after utime/fsync: ACCEPTED RESIDUAL, out of scope (needs a
  hostile same-user process inside derive's own 0700 work dir). Recorded in docs/TODO.md. Not to be
  re-raised as blocking.
- MEDIUM fchmod before writes: ACCEPTED, out of scope (no setuid/setgid in config files).
- MEDIUM false zero-publish / omitted landed paths (:1936-1938, :2230-2234, :2273): FIXED, check it.
- MEDIUM reviewer checks despite main-only scope (:1908, :2183): FIXED by gating to main mode; check the
  reviewer path now matches fbdabae apart from message text on late failures.
- Test 8 aimed at the live ACL: FIXED to the staged leaf; check it. Test 9 retarget: dropped with item 1.

Output: APPROVE or CHANGES REQUIRED (in-scope findings only, severity + file:line), OUT_OF_SCOPE list,
and a SECURITY section judged against the threat model above.
