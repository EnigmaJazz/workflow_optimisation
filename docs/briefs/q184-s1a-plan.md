TIER 2 BRIEF: Q184 S1a, remove V1 branches from the verifier (part 1). PLAN ONLY, LEAN FLOW.

S0b-2 LANDED on main ff3080f (owner, 29/11/26). Your S0b-2 work is closed.

Repository and branch: workflow repo, worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean,
branch feat/q184-s1a-verifier, HEAD ff3080f. Tier 2 made this branch. Never commit. Never deploy, run the
verifier against the real HOME, derive --apply or restart.

LEAN FLOW (plan only in this round):
1. Hand this brief VERBATIM to ONE fresh `pm-odd` session. It dispatches ONE read-only explorer and returns a
   written plan. No edits in this round. Codex reviews the plan before any build.
2. Pre-code advice: one `advisor-*` pass on the plan (mandatory).
3. Print the plan on screen when done (and its path if you wrote one under odd/tasks/).

OWNER DECISIONS IN FORCE:
- V1 is retired; V1-specific code is removed (Q184). V2's own known-good point is the rollback, not V1.
- Forced V2 trusts only the V2 install-folder binary; no PATH version probe (owner confirmed 29/11/26). Keep it.

GOAL OF S1a: the verifier has no V1 execution path in modules 21, 30, 31, 32, 50, 52, 53, 54 and their
V1 test cases; a V1 run is refused up front instead of half-running.

SCOPE (inventory refs are from 2862c3b; S0a/S0b moved lines in 21, 50, 55, 57. Re-check every ref):
1. verify/21-opencode-major.sh: major 1 (forced or detected) becomes a refusal: exit 2 with a stable marker
   `OPENCODE_V1_RETIRED: ...` (name the marker in the plan). Detection order and the forced-V2 rule stay.
   This lands FIRST so modules 57/59/60, which keep V1 code until S1b, can never be reached on V1.
2. verify/30-recover-config.sh: remove `recover_opencode_config` (~:61) and `recover_tui_config` (~:352);
   keep `write_cache_prune_approval` and its V2 inputs.
3. verify/31-*.sh, verify/32-*.sh: delete whole modules; remove callers (~50:130, :147, :164) and manifest rows.
4. verify/50-section-0-recover.sh: remove the V1 branch (~:20-181); `checkers/recover-cli-config.py` (caller
   ~50:58) goes if nothing else calls it.
5. verify/52, 53, 54: remove V1 branches (~52:30-175, 53:17-108, 54:5-63). V2 branches unchanged.
6. Tests: delete V1-only cases for these modules; keep V2 cases and positive controls. Add: major 1 -> rc 2 +
   OPENCODE_V1_RETIRED (forced and detected), RED on ff3080f. Update the S0b-2 tests that expect a V1 run to
   proceed (list each by name in the plan).
7. Docs that S1a makes false: docs/upgrades/opencode-v2-operations.md rollback rows/section 8 and
   docs/upgrades/opencode-v2-cutover.md:63 stop offering a forced-V1 verifier run; point to the V2 rollback.
   Nothing else in docs (S3 owns the rest).
8. `python3 scripts/verifier_manifest.py update` after verifier edits.

OUT OF S1a (do not touch): modules 42, 57, 59, 60, checkers/oc-probe.sh, check-runtime-agents.cjs (S1b);
10-env.sh and 20-helpers.sh V1 paths unless a removal above leaves them dead AND unused by S1b modules (say
which in the plan); plugins (S2); other scripts/config/docs (S3).

PLAN MUST STATE: every file and line range to delete, every caller removed, every test removed/added/changed
by name, the measured or estimated authored size (numstat vs ff3080f, tests included, regenerated manifest/pin
excluded), and a split point if over 300.

Threat model (D41, owner accepted): IN SCOPE - accidental breakage of the live V2 stack (a V2 verifier run
that changes behaviour, passes vacuously, or loses a V2 check because shared code was removed) and loss of
V2's working rollback point. OUT OF SCOPE - hostile actors, a compromised account, multi-user or enterprise
concerns, symlink-alias edge cases. Findings beyond it are OUT_OF_SCOPE and do not block.

Risk class: HIGH (verifier gating, digest pin). Codex reviews the plan and then the diff.

SIZE: cap 300 authored changed lines; deletions count. Inventory suggests ~500 deleted lines, so expect a
split into S1a-1 (module 21 refusal + 30/31/32 + tests) and S1a-2 (50, 52-54). Propose the split.

Existing suites must stay green at build time: python3 -m unittest discover -s tests;
HOME="$(mktemp -d)" bun test tests/routing-guard; python3 scripts/verifier_manifest.py check.
