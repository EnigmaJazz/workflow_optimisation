# Q186 U1/U2 Tier 4 recheck 4 (Codex)

Review the unapplied diff in this worktree against base `11656e9`. Do not run tests.

Recheck 3 verdict: items 1 and 2 FIXED. Item 3 NOT FIXED: error keys checked by truthiness in `scripts/release-settled-workers.py`.

Tier 2 fix (D40 direct route):
1. `list_rows` now fails when the `error` key or the `errors` key is present (`"error" in data or "errors" in data`).
2. The `worker-release` reply fails on the same presence check.
3. Tests add `error: null` and `errors: []` cases for the list envelope, the post-release list, and the release reply. A positive control shows that the six new cases fail on the old code.

Check only item 3. Do not re-raise closed items: the `WORKFLOW_TIER3_HOOK` test-only override (OUT_OF_SCOPE under D41) and ok-only release reply with post-list evidence (accepted, S6).

Threat model (D41): in scope = accidental breach of Antigravity terms section 6(a)-(c), a Tier 3 worker writing into a repository worktree, quota exhaustion that blocks owner Tier 1 work. Out of scope = hostile actors, compromised account, multi-user, injection beyond the normal review route. Put findings beyond this under OUT_OF_SCOPE; they do not block.

Consent for any native review or merge belongs to the owner. This brief does not carry consent.

Report with `worker_done`: APPROVE or CHANGES REQUIRED, with item 3 FIXED or NOT FIXED and file:line.
