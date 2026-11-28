# Codex plan review: Q184 S0b, verifier V2 runs stop depending on V1 state (lean route)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a V2
verifier run that mutates ~/.config/opencode, takes the V1 path by mistake, passes vacuously, or now
false-fails on the live V2 root) and loss of a working V1 rollback; test vacuity. OUT OF SCOPE - hostile
actors, compromised account, multi-user, symlink-alias edge cases. Findings beyond it go under
OUT_OF_SCOPE, one line each, never blocking.

Review a PLAN (no code yet). Do not run tests. Do not edit.
- Plan: `cat ~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q184-s0b-master-plan.md`
- Brief: `docs/briefs/q184-s0b-verifier.md`; parent plan `docs/briefs/q184-s0-plan.md` (same directory).
- Code at HEAD 8cd9a8b in this worktree: `verify/10-env.sh`, `20-helpers.sh`, `21-opencode-major.sh`,
  `50-section-0-recover.sh`, `55-section-3-skills.sh`, `57-section-6-plugin-mirrors.sh`, the V2 checks
  (`verify/checkers/v2-config-check.py`, modules 59/61/62), `scripts/derive-v2-config.py` (what V2 plugin
  bytes are), `tests/test_verifier_v2_mode.py`, `tests/test_verifier_v2_sections.py`.

Tier 2 already confirmed: `RUNTIME_CONFIG_FILE` is the V2 config on V2 (`21:38`), so the plan's reading of
the retired-model grep is right and the brief was wrong.

Check, with file:line evidence:
1. Detection: precedence and exit 2 are sound; the PATH prepend reaches oc-probe and modules 59/61; the
   two pinned "unknown is 0" tests are the only callers of the old contract.
2. Re-pointing PLUGINS_DIR and the *_DEPLOYED vars inside 21's V2 block: any later module that still
   needs the V1 values on V2, or that already checks V2 plugins (duplicate or conflicting checks).
3. Module 57 on V2 comparing repo plugin bytes with the V2 root: does derive copy those files byte for
   byte, or would the new `V2_PLUGIN_MIRROR_DRIFT` false-fail on today's live root?
4. Moving `20:128-139` after detection: ordering effects, `PLUGIN_LOADS_ONLY` still works.
5. Tests: RED claims correct, positive controls real, no real HOME.
6. Size: 267 forecast under a 300 cap, with a pre-committed split (S0b-1 detection+doc+grep, S0b-2
   module 57+55). Should it split now?

Verdict: APPROVE or CHANGES REQUIRED, numbered findings with severity, then OUT_OF_SCOPE. Under 600 words.
