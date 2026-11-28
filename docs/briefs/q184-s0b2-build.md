TIER 2 BRIEF: Q184 S0b-2, verifier detection + PATH + startup hook, LEAN FLOW. PLAN ALREADY APPROVED.

S0b-1 LANDED on main a903063 (owner, 28/11/26): the module 57/55 V2 guards are in. Your S0b-1 work is closed.

Repository and branch: workflow repo, worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean,
branch feat/q184-s0b2-detection, HEAD a903063. Tier 2 made this branch. Never commit. Never deploy, run the
verifier against the real HOME, derive --apply or restart.

LEAN FLOW (build only; the plan below is approved by Codex, do not re-plan):
1. Hand this brief, the approved plan, VERBATIM to ONE fresh `pm-odd` session. It dispatches exactly ONE
   `gentle-ai-worker` and, after it, ONE `gentle-ai-verify-lean`. The same PM, worker and verifier handle fix rounds.
   The worker first confirms the host baseline is a903063.
2. Tests first: each new test RED on a903063, then GREEN. Report RED output.
3. Line refs below are from 8cd9a8b; S0b-1 moved lines in 55/57 only. Re-check every ref.
4. Delivery: verify/ modules, the verifier entry and the health-check pin are protected. Try sandbox_apply and the
   result install once at most. Finish with the frozen apply-preview diff path, its `git diff --stat`, test names,
   RED evidence and the verifier's report, printed on screen. The owner applies it; Tier 2 runs host suites;
   Codex reviews the diff.

Threat model (D41, owner accepted): IN SCOPE - accidental breakage of the live V2 stack (a verifier V2 run that
mutates ~/.config/opencode, takes the V1 path by mistake, or passes vacuously) and loss of a working V1 rollback.
OUT OF SCOPE - hostile actors, a compromised account, multi-user or enterprise concerns, symlink-alias edge cases.

Risk class: HIGH (verifier gating, digest pin). Codex reviews the diff.

SIZE: cap 300 authored changed lines (numstat vs a903063, tests included, regenerated manifest/pin excluded).
Forecast 232. Measure at the first compiling draft and print it. Above 300: drop item E (the 20 block move) to a
follow-up and use the 3-line inline fallback; nothing else is reordered.

APPROVED PLAN (S0b-2 parts of plan rev 2):

A1. PATH set in the parent, not inside the substitution. `21:25` is `OC_MAJOR=$(detect_opencode_major)`. The
detector stays pure (prints the major only); after the assignment, at module top level:
OC_MAJOR == 2 and -x "$V2_BASE_DIR/prefix/node_modules/.bin/opencode" ->
PATH="$V2_BASE_DIR/prefix/node_modules/.bin:$PATH"; export PATH. Recomputed in the parent, so a forced-2 run
also gets the prefix first and oc-probe.sh, 59 and 61 resolve V2.

A2. Detection precedence: (1) WORKFLOW_VERIFY_OPENCODE_MAJOR in {1,2} -> it. (2) V2 prefix binary reports 2 -> 2.
(3) `command -v opencode` reports 1 -> 1; reports 2 -> 2 unless the resolved basename is `opencode2` -> 0 (attach
wrapper; never use it for detection). (4) Otherwise 0.

A3. Module level: OC_MAJOR=0 -> exit 2 with `OPENCODE_MAJOR_UNKNOWN: <v2 bin path> and opencode on PATH reported
no supported major; set WORKFLOW_VERIFY_OPENCODE_MAJOR=1 or 2`. Exemption: WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY=1
skips the fatal exit (preserves tests/test_plugin_load_check.py:14-22 untouched).

A4. Override 1 -> resolved `opencode --version` must report 1; if 2 -> exit 2 with
`OPENCODE_MAJOR_MISMATCH: WORKFLOW_VERIFY_OPENCODE_MAJOR=1 but opencode on PATH reports 2`.

A5. global-config/plugins/workflow-health-check.ts launches `bash verify-workflow.sh` with env: process.env
(~:135-139). Change: startHealthCheckOnce(major) -> runHealthCheck(major) ->
env: { ...process.env, WORKFLOW_VERIFY_OPENCODE_MAJOR: major }; serverV1() passes "1", setupV2 passes "2".

D. verify/50-section-0-recover.sh:185 `$OPENCODE_CONFIG_FILE` -> `$RUNTIME_CONFIG_FILE`. Test isolates the grep
block and asserts `RETIRED_MUSE_OR_DEEPSEEK_MODEL_REFERENCE: <v2 path>`.

E. verify/20-helpers.sh:128-139 moves whole to the end of 21 (detection first, still pre-mirror,
PLUGIN_LOADS_ONLY early exit preserved), so the advisory load check reads the V2 plugin dir on V2.

H. docs/upgrades/opencode-v2-operations.md:137-141 Rollback section: detection probes the V2 prefix first and
puts it on PATH; unknown exits 2 OPENCODE_MAJOR_UNKNOWN instead of repairing V1; a deliberate V1 run needs
WORKFLOW_VERIFY_OPENCODE_MAJOR=1 AND a V1 binary on PATH; after any verifier re-pin run derive --apply, then restart.

Then `python3 scripts/verifier_manifest.py update`.

TESTS (tests/test_verifier_v2_mode.py; fixture HOME, WORKFLOW_VERIFY_* paths, WORKFLOW_VERIFY_V2_BASE_DIR, PATH;
never the real HOME):
T1 V2 prefix wins with a V1 `opencode` on PATH: MAJOR=2 AND `command -v opencode` resolves inside the fixture
   prefix in the parent shell (RED: MAJOR=1, PATH untouched).
T2 neither reported -> rc 2 + OPENCODE_MAJOR_UNKNOWN (RED: rc 0, MAJOR=0).
T2b update exactly the two tests pinning zero (~:66-70); leave ProbeWrapper.test_unknown_major_behaves_as_v1
   untouched.
T2c fix the detect() helper: read rc/stderr when stdout is empty (today splitlines()[-1] raises IndexError).
T2d forced-2 with a V2 prefix -> MAJOR=2 and the prefix is first on PATH.
T2e forced-1 with a PATH `opencode` reporting 2 -> rc 2 + OPENCODE_MAJOR_MISMATCH.
T2f PATH `opencode` named `opencode2` reporting 2 -> rc 2 + attach-wrapper message.
T2g load-only with an explicit dir, no `opencode` anywhere -> rc 0 and the plugin verdict prints.
T2h controls: V1 on PATH -> 1; override 2 -> 2 (green before and after).
T4 isolate 50:183-190: fixture V2 runtime config carries the retired model, V1 file clean -> fail names the V2
   path (RED: greps the V1 file and passes).
Plus a test that the health plugin passes WORKFLOW_VERIFY_OPENCODE_MAJOR "1" from serverV1 and "2" from setupV2
(source-level or a bun test, your choice; RED on a903063).
Existing suites stay green: python3 -m unittest discover -s tests; HOME="$(mktemp -d)" bun test tests/routing-guard;
python3 scripts/verifier_manifest.py check.
