# Codex recheck 1: Q184 S0b-2 fix cycle 1 (verifier detection)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a verifier
run that takes the V1 path by mistake, mutates ~/.config/opencode, or passes vacuously) and loss of a working
V1 rollback; test vacuity. OUT OF SCOPE - hostile actors, compromised account, multi-user, symlink-alias edge
cases. Findings beyond it go under OUT_OF_SCOPE and do not block.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean, branch feat/q184-s0b2-detection,
HEAD a903063. Do not run tests. Do not edit. Candidate: the uncommitted worktree tree (`git diff a903063`;
ignore ROUTER-LOG.md and untracked odd/). Your previous review was of frozen result 895e9c4; the fix delta
is `git diff 895e9c4 -- . ':!ROUTER-LOG.md'` against the working tree. 8 files, 367+/40- whole branch.
Tier 2 accepted the size over cap. Tier 2 added one line itself: docs/upgrades/opencode-v2-cutover.md:63
(same V1 rollback form as your finding 1).

Your four findings: (1) rollback command must force major 1 with V1 first on PATH; (2) reject both wrapper
names opencode2 and opencode2-attach before probing; (3) forced 2 must not probe V1 when the prefix is absent,
and a stale prefix must not shadow a real V2 on PATH (validate the binary's major before prepending/fallback);
(4) fixtures isolate HOME and exercise the real wrapper shape (opencode2 -> opencode2-attach symlink).

Tier 2 host evidence on the worktree: unittest 1254 run OK (skipped 1); routing-guard 125 pass; manifest ok.

Check each finding is closed with file:line evidence, that the fix introduced no regression in A2 precedence,
OPENCODE_MAJOR_UNKNOWN / MISMATCH exits, load-only exemption, or V1-only-host behaviour, and that new tests
would fail on 895e9c4 (discriminate) without touching the real HOME.

Verdict: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, a unified diff for each simple fix),
OUT_OF_SCOPE, short SECURITY section. Under 400 words.
