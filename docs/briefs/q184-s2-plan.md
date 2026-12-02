TIER 2 BRIEF: Q184 S2, remove the V1 entries from the plugins. PLAN ONLY, LEAN FLOW.

S1a U4 LANDED on main a88801f (owner, 02/12/26). S1a is closed.

Repository and branch: workflow repo, worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean,
branch feat/q184-s2-plugins, HEAD a88801f. Tier 2 made this branch. Never commit. Never deploy, run the
verifier against the real HOME, derive --apply or restart.

LEAN FLOW (plan only in this round):
1. Hand this brief VERBATIM to ONE fresh `pm-odd` session. It dispatches ONE read-only explorer and returns a
   written plan. No edits in this round. Codex reviews the plan before any build.
2. Pre-code advice: one `advisor-*` pass on the plan (mandatory).
3. Write the plan to ~/.local/state/q184/s2-plan.md and print its path when done.

OWNER DECISIONS IN FORCE:
- V1 is retired; V1-specific code is removed (Q184). V2's own known-good point is the rollback, not V1.
- The V1 unit secure-opencode.service is stopped and disabled. The verifier refuses major 1 (S1a U1).
- S1b (verifier modules 42, 57, 59, 60, checkers/oc-probe.sh) is NOT done. Do not touch those files.

GOAL OF S2: the three repo plugins export only the V2 entry; no test, checker or doc requires a V1 `server`
entry; the health plugin points at the deployable checkout.

SCOPE (refs are from a88801f; re-check every ref):
1. global-config/plugins/workflow-health-check.ts: remove `serverV1` (~:280-293) and `server:` in the default
   export (~:324). `VERIFY_SCRIPT` (~:84) points at the stale checkout ~/ai-workspace/workflow_optimisation;
   change it to /home/james/ai-workspace/workflow_optimisation-main/verify-workflow.sh. The `major` parameter
   becomes V2 only. The V2 opt-in gate (WORKFLOW_HEALTH_CHECK_V2) stays; correct its comment, which says the
   verifier repairs the V1 tree. Update the header comment (~:70-77) that says the verifier mirrors the plugin
   to ~/.config/opencode (on V2 derive --apply deploys it).
2. global-config/plugins/astra-sol-upgrade.ts: remove `serverV1` and `addAliasesV1` (~:67-109) and `server:`
   (~:243). Remove the V1 `modelID` spelling in `normalizeModel` (~:31-32) only if no V2 caller can pass it
   (show the evidence).
3. global-config/plugins/systematic-routing-guard.ts: remove the V1 adapter `serverV1` (~:1348-1371) and
   `server:` (~:1479). Correct V1 wording in comments (~:809, :956, :966, :984, :1387, :1402, :1475). Keep the
   host-neutral core. Remove core methods that only the V1 adapter calls; list each.
4. verify/20-helpers.sh `check_plugin_loads` (~:72-120): the dual-mode rule requires `setup` and `server`
   (exit 6 for the three tracked plugins), and the factory mode invokes `server`. Change it to require
   `setup` and to fail a tracked plugin that still exports `server`. Factory mode must invoke `setup` with a
   minimal V2 stub context, or the plan must say why import mode is enough. This file is protected: the
   owner commits it. Run `python3 scripts/verifier_manifest.py update` after the edit.
5. Tests:
   - tests/routing-guard/routing-guard.test.ts (1237 lines) drives the V1 adapter. Do not delete coverage of
     the core. Port each case that tests core behaviour to the V2 adapter or to the core directly; delete
     only cases that test V1 payload mapping. List kept, ported and deleted cases by name, with counts.
   - tests/test_health_check_dual_mode.py, tests/test_astra_dual_mode.py: keep the V2 cases; assert the
     default export has no `server`; rename the files if their names become false.
   - tests/test_plugin_load_check.py: update for the new rule; add a RED case (a tracked plugin with `server`
     fails) with a positive control.
   - New absence tests must fail on a88801f (RED) and pass after the change (GREEN).
6. Docs that S2 makes false: docs/PLAN.md Constraints (~:78, ~:196, "plugins are dual-mode") and CLAUDE.md
   (~:132, "plugins dual-mode"). State the V2-only rule. Nothing else in docs (S3 owns the rest, including
   CLAUDE.md:43 and verify-workflow.sh:14-20).

OUT OF S2 (do not touch): verify modules 42, 57, 59, 60, checkers/oc-probe.sh (S1b); the user-owned
use-grep-tool plugin and tests/use-grep-tool (S3); tui.json, plugin_pins.py, changeset.py, prune script,
systemd units (S3); derive-v2-config.py.

PLAN MUST STATE: every file and line range to delete, every caller removed, every test removed, ported or added
by name, the measured or estimated authored size (numstat vs a88801f, tests included, regenerated manifest and
pin excluded), and the split into units under the cap.

Threat model (D41, owner accepted): IN SCOPE - accidental breakage of the live V2 stack (a plugin that fails to
load or loses a hook on V2, a guard rule that loses test coverage, a verifier load check that passes
vacuously) and loss of V2's working rollback point. OUT OF SCOPE - hostile actors, a compromised account,
multi-user or enterprise concerns, symlink-alias edge cases. Findings beyond it are OUT_OF_SCOPE and do not
block.

Risk class: HIGH (plugins loaded by the live V2 server, verifier load check, digest pin). Codex reviews the
plan and then each diff.

SIZE: cap 600 authored changed lines per unit; deletions count. Expect two units: S2-U1 = health-check +
astra + 20-helpers load check + their tests + docs; S2-U2 = routing guard + routing-guard suite port.
Propose the split.

Existing suites must stay green at build time: python3 -m unittest discover -s tests;
HOME="$(mktemp -d)" bun test tests/routing-guard; python3 scripts/verifier_manifest.py check.
Plugin changes must load: each plugin must import and its `setup` must register its hooks under bun.
