Tier 4 recheck 2: Q186 U1/U2 fix cycle 2 (unapplied diff in this worktree, base `11656e9`).

Your previous verdict (msg_e3c811dcbd64, CHANGES REQUIRED) listed 4 NOT FIXED items and 4 new findings.
Check each is fixed and that the fixes add no new fail-open path. Review only those items and the lines
the fixes changed; do not re-review unchanged, already FIXED areas unless a fix broke them.
Same spec, plan and threat model: `docs/specs/q186-spec.md` (with "Tier 2 amendments"),
`docs/specs/q186-antigravity-orca-tier3-plan.md`. Threat model (D41): in scope = accidental breach of
Antigravity terms 6(a)-(c), a Tier 3 worker writing into a repository worktree, quota exhaustion.
Out of scope = hostile actors, compromised account, multi-user, injection beyond the normal review route;
put such items under OUT_OF_SCOPE (they do not block).

See the diff with `git add -N . && git diff`. Do not run tests. Do not edit files.
Report with `worker_done`: verdict APPROVE or CHANGES REQUIRED, then per item FIXED / NOT FIXED with
file:line, then any new in-scope finding.

Tier 2 rulings (do not re-raise):
- Closed OUT_OF_SCOPE: a NUL byte in a Tier 2 brief file.
- The receipt check accepts `result.dispatchId` (seen live on this run's Codex receipts) or
  `result.dispatch.dispatchId` (the test fakes), and refuses two different values.
- Earlier rulings stand: fail closed in the namespace, `{}` outside; explicit `null` = pending; no start
  failure clears the slot; body-only delivery is owner/S8 scope; size is accepted by the owner.
