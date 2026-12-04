Tier 4 review: Q186 U1 and U2 (unapplied diff in this worktree, branch `feat/q186-tier3`, base `11656e9`).

See the diff with `git add -N . && git diff` (new files are untracked). Do not run tests. Do not edit files.
Report with `worker_done`: verdict APPROVE or CHANGES REQUIRED, then findings.

Spec (binding): `docs/specs/q186-spec.md`, including its final "Tier 2 amendments" section. Plan: 
`docs/specs/q186-antigravity-orca-tier3-plan.md` (r3).

Threat model (D41): in scope = accidental breach of Antigravity terms section 6 (a)-(c), an Antigravity
worker that writes into a repository worktree, quota exhaustion that blocks owner Tier 1 work.
Out of scope = hostile actors, a compromised account, multi-user use, prompt injection beyond the normal
review route. Put findings beyond this under OUT_OF_SCOPE; they do not block.

Slices: U1 = `docs/specs/multi-tier-orchestration.md`, `roles/*.md`, `tests/test_roles.py`.
U2a = `scripts/antigravity-tier3-hook.py` and the hook tests in `tests/test_q186_tier3.py`.
U2b = the dispatch script, `scripts/release-settled-workers.py`, `changesets/q186-antigravity-tier3/`,
`tests/fixtures/q186-worker-list.json`, `tests/test_codegraph_ensure.py`, and the rest of `tests/test_q186_tier3.py`.

Check:
1. Spec conformance per section S1-S7, and that the Tier 2 amendments hold (hook path = tracker checkout).
2. SECURITY section: can a Tier 3 worker, through the hook as written, run any command outside the S4 table,
   write anywhere except the exact draft path, call `mcp_*`, or invoke a subagent on another model? Does the
   hook ever give a decision outside the reserved `tier3-*` namespace (Tier 1 must be unchanged)? Is there a
   fail-open path (missing/corrupt slot, exception, unknown tool name, unknown argument key)?
3. Release: can it release a retained OpenCode 2 master or a worker of another Run, or clear the slot
   without a confirmed release?
4. Tests: is every deny or absence assertion paired with a positive control through the same entry point?
   Any vacuous test?
5. Codex and OpenCode 2 dispatch paths unchanged.
Known and accepted: 9 suite failures in `test_derive_v2_config.RealConfig` and
`test_verifier_v2_config` also fail on the base; S8 live checks are owner-only and not run; agy tool
argument names are unverified live (S8 covers them).
