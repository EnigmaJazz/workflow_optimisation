# Codex diff review: Q184 S0b-2, verifier detection, PATH and startup hook (lean route)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a verifier
run that takes the V1 path by mistake, mutates ~/.config/opencode, or passes vacuously) and loss of a working
V1 rollback; test vacuity. OUT OF SCOPE - hostile actors, compromised account, multi-user, symlink-alias edge
cases. Findings beyond it go under OUT_OF_SCOPE.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean, branch feat/q184-s0b2-detection,
HEAD a903063 (main; S0b-1 landed). Do not run tests. Do not edit. Candidate: `git diff a903063 895e9c4`
(the worktree's uncommitted tree equals 895e9c4; ignore ROUTER-LOG.md and the untracked odd/ tracker).
7 files, 274+/35-; authored 301 excluding regenerated manifest/pin (Tier 2 accepted 301 over the 300 cap).

Approved plan: `~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q184-s0b-master-plan-r2.md`,
sections A1-A5, D, H and the S0b-2 tests (T1, T2-T2h, T4). Item E (the 20-helpers.sh block move) was DROPPED
to a follow-up. Build brief: docs/briefs/q184-s0b2-build.md in the same tracker repo.

Tier 2 host evidence on the worktree: unittest 1251 run OK (skipped 1); routing-guard 125 pass; manifest ok.

Known limitation the master reported: T2g (load-only, no opencode) is vacuous, because 20-helpers.sh:136-139
exits in PLUGIN_LOADS_ONLY mode before module 21 is sourced; the test re-sources 21 in isolation. Say whether
the real entry path is still correct in that mode (no new failure), and whether this matters in scope.

Check, with file:line evidence: detection precedence matches A2 exactly (override, V2 prefix by absolute
path, PATH opencode with the opencode2 wrapper refused, else 0); unknown exits 2 OPENCODE_MAJOR_UNKNOWN except
load-only; forced 1 with a V2 PATH binary exits 2 OPENCODE_MAJOR_MISMATCH; PATH is prepended in the parent
for major 2 (forced or detected) so oc-probe.sh, 59 and 61 resolve V2; the health plugin passes "1" from
serverV1 and "2" from setupV2; 50 greps RUNTIME_CONFIG_FILE and V1 still greps the same file as before;
the rollback doc matches H; V1 behaviour on a V1-only host is unchanged; tests discriminate (RED on a903063)
with no real HOME. Note any host where V2_BASE_DIR is unset or the V2 prefix is absent.

Verdict: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, a unified diff for each simple fix),
OUT_OF_SCOPE, short SECURITY section. Under 500 words.
