# Codex diff review: Q184 S0a, derive stops depending on the V1 config root (lean route)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (derive
output changes, a required input silently dropped, a refusal weakened) and loss of a working V1 rollback;
test vacuity. OUT OF SCOPE - hostile actors, a compromised account, multi-user or enterprise concerns.
Findings beyond it go under OUT_OF_SCOPE, one line each, never blocking.

Review the UNCOMMITTED diff in ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean (branch
`feat/q184-s0a-derive`) against HEAD 2862c3b: `git diff 2862c3b` (2 files: `scripts/derive-v2-config.py`,
`tests/test_derive_v2_config.py`; 304+/71-). Do not run tests. Do not edit.

Tier 2 host evidence on this tree: `python3 -m unittest discover -s tests` 1236 OK, skipped 1 (main 1226:
-4 FileRefs tests, +14 new); derive test file 91 OK; routing-guard 125 pass; `verifier_manifest.py check`
ok; derive dry-run with default flags (`--source global-config --sandbox-repo ~/agent-sandbox-integration
--target ~/.local/share/opencode-v2/config/opencode`) prints output identical to main's (non-WARNING
lines, sorted, `diff` empty).

Approved plan the diff implements (rev 2, after your CHANGES REQUIRED msg_c737b552b90a):
`~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q184-s0a-master-plan-r2.md`.
Your earlier plan review brief: `docs/briefs/q184-s0a-codex-plan.md` (same directory).

Check, with file:line evidence:
1. Your five plan items are each implemented: fallback source correct in `--out` mode (no fallback) and
   `--target` mode; the `kept skill ...` note reaches `verify/checkers/v2-config-check.py` output; RED tests
   fail for the intended reason on 2862c3b; fork-flag relation to `--root-path` as planned; drift check.
2. Default-flag behaviour unchanged; the fallback refuses a source inside staging; no self-copy.
3. Removing the V1 `{file:}` branch of `resolve_file_refs` breaks no current caller.
4. New tests have real positive controls and never touch the real HOME.

Verdict: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, a unified diff for each simple
fix), OUT_OF_SCOPE list, short SECURITY section. Under 600 words.
