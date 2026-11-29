# Codex recheck 2: Q184 S0b-2 fix cycle 2 (B1, B2)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack and loss of a
working V1 rollback; test vacuity. OUT OF SCOPE - hostile actors, compromised account, multi-user, symlink-alias
edge cases. Findings beyond it go under OUT_OF_SCOPE and do not block.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean, branch feat/q184-s0b2-detection,
HEAD a903063. Do not run tests. Do not edit. Candidate: the uncommitted worktree tree (`git diff a903063`;
ignore ROUTER-LOG.md and untracked odd/). The fix-2 delta is
~/.local/state/opencode-sandbox/apply-preview/ses_ddb39f9f4ffepIhMYrRk0cZFop.diff (now applied), plus one
Tier 2 line at docs/upgrades/opencode-v2-operations.md:143 (new error text).

Your recheck-1 blockers (msg_932b0b4a26e8): B1 forced 1 must reject the attach wrapper on PATH without running
it; B2 forced 2 with no prefix must not execute the PATH binary. Tier 2 decision on your trust question (YAGNI;
the owner's V2 lives only at the prefix): a forced 2 requires the prefix binary reporting 2, else exit 2
OPENCODE_MAJOR_MISMATCH and nothing on PATH runs; an auto-detected 2 from a name-checked PATH binary keeps
PATH with no second probe. Do not reopen that choice; judge the code against it.

Tier 2 host evidence: unittest 1259 run OK (skipped 1); routing-guard 125 pass; manifest ok. RED: reverting only
the verify/21 hunk fails 7 tests in tests.test_verifier_v2_mode incl. T-B1, T-B2a, T-B2a2, T-B2b; restoring it
passes 66.

Check B1 and B2 are closed (file:line), the invocation markers really observe execution, no regression in A2
precedence, UNKNOWN/MISMATCH exits, load-only exemption or V1-only-host behaviour.

Verdict: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, a unified diff for each simple fix),
OUT_OF_SCOPE, short SECURITY section. Under 300 words.
