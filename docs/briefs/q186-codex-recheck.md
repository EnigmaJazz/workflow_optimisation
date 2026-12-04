Tier 4 recheck: Q186 U1/U2 fix cycle 1 (unapplied diff in this worktree, base `11656e9`).

Your previous verdict (msg_8256d66023a3, CHANGES REQUIRED) listed findings under S2-S6 and test gaps.
Check each one is fixed, and check the fixes add no new fail-open path. Same spec, plan and threat
model as before: `docs/specs/q186-spec.md` (with its "Tier 2 amendments"),
`docs/specs/q186-antigravity-orca-tier3-plan.md`. Threat model (D41): in scope = accidental breach of
Antigravity terms 6(a)-(c), a Tier 3 worker writing into a repository worktree, quota exhaustion.
Out of scope = hostile actors, compromised account, multi-user, injection beyond the normal review route
(put these under OUT_OF_SCOPE; they do not block).

See the diff with `git add -N . && git diff`. Do not run tests. Do not edit files.
Report with `worker_done`: verdict APPROVE or CHANGES REQUIRED, then per prior finding FIXED / NOT FIXED
with file:line, then any new finding.

Tier 2 rulings applied in this cycle (do not re-raise unless wrong):
- Fail closed inside the reserved namespace; `{}` outside it. A non-object payload returns `{}`.
- Only an explicit `null` dispatchId means pending.
- No start failure clears the slot; the operator reconciles with Orca evidence.
- Body-only delivery is owner/S8 scope; the shipped hook is file mode; no decode helper.
- The U2 size is an owner decision, not a review finding.
Known: 9 suite failures in `test_derive_v2_config.RealConfig` and `test_verifier_v2_config` also fail on
the base. agy argument key names are unverified live; S8 covers them.
