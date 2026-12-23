#!/usr/bin/env bash
# verify-workflow.sh — health check + self-heal for the global workflow setup.
#
# Run after updating OpenCode, Systematic, gentle-ai, or the workflow plugins:
#   bash /home/james/ai-workspace/workflow_optimisation/verify-workflow.sh
#   bash /home/james/ai-workspace/workflow_optimisation/verify-workflow.sh --behavioral
#   bash /home/james/ai-workspace/workflow_optimisation/verify-workflow.sh --recover-config-only
#
# Re-verifies:
#   - Gentle AI v4 ODD assets and user-selected RDD/telemetry modes are readable
#   - the active Systematic bundle contains the required workflow skills
#   - obsolete Systematic compatibility symlinks are absent
#   - the global AGENTS.md routing contract is present and canonical
#   - Gentle AI sync drift in opencode.json / AGENTS.md and accidental rollback
#     of systematic.jsonc / the mapped fallback policy are recovered from the
#     reviewed user-owned sources after a timestamped backup; unknown future
#     top-level OpenCode keys and allowlisted auto-updated plugin version pins
#     are preserved, while the fallback policy remains fixed
#   - the reviewed V2 plugin set is mirrored into the runtime config root;
#     shared package refs stay pinned to the reviewed opencode.json source
#   - the gentle-ai skill registry refresh succeeds
#   - reviewed workflow plugins are mirrored into ~/.config/opencode/plugins
#   - the Astra alias plugin is mirrored and dynamically exposes non-writing
#     Sol roles as per-session `-astra` upgrades without freezing plugin prompts
#   - orphaned opencode-plugin-auto-update locks are safely self-repaired when
#     their recorded PID is no longer running
#   - the reviewed local auto-update build remains authoritative in
#     opencode.json and is never replaced by its stale npm package
#   - workflow-health-check.ts pins this exact script digest and suppresses
#     recursive health checks during OpenCode runtime probes
#   - WORKFLOW.md / requirements / AGENTS.md remain mutually consistent
#   - systematic.jsonc contains an explicit overlay for every bundled agent and
#     no stale agent/category entries
#   - the exact configured Magic Context version is materialized in the cache
#   - other Magic Context cache trees are reported as ignored diagnostics; a
#     successful unrepaired run issues a config-bound approval for the separate
#     scheduled cache-maintenance service, while this verifier never deletes them
#   - every bundled Systematic agent is registered at runtime; representative
#     resolved agents match systematic.jsonc model/variant allocations
#   - the primary orchestrator's resolved runtime model/variant exactly match
#     its current opencode.json assignment (data-driven; no model hard-code)
#   - every active OpenCode and Systematic primary model has an exact, effective
#     mapped fallback chain; the deployed policy is byte-identical to its
#     reviewed canonical source and contains no stale/unsupported entries
#   - DeepSeek V4.1 Flash replaces all Muse and older DeepSeek primaries;
#     provider/model failures use the current direct DeepSeek alias and the
#     exact OpenRouter V4.1 slug, while provider-wide OpenCode Go failures
#     correctly skip all same-provider targets
#   - Gentle/GGA and Judgment Day critical reviewers retain deliberate primary
#     and first-fallback diversity and never silently collapse onto defaults
#   - the primary orchestrator keeps Task visible with an ask fallback and
#     explicit allows for approved Gentle/Systematic subagents, mandatory
#     asi-review relay routing, and denies for the plain provider review names
#   - protected read-path denies remain intact; narrow read-only
#     Git/system-metadata/custom/sandbox tools are prompt-free, while generic
#     content-reading/search shell fallbacks remain ask-gated
#   - native host edit/write are denied for every agent; project mutation is
#     sandbox-only, and the orchestrator is read-only
#   - Systematic agents that declare Edit/Write are automatically detected from
#     the active bundle and sandbox-routed through supported systematic.jsonc
#     permission overlays (never shadowed by opencode.json agent stubs)
#   - AFT/CodeGraph/Context7/custom tools remain available to ordinary workers;
#     deliberately tool-less immutable reviewers remain exempt
#   - context-dependent fixed host-control tools are authorization-checked from
#     resolved permission rules; neutral debug-tool absence is diagnostic only
#   - native/AFT grep is allowed only for the orchestrator because it returns content without
#     inheriting protected read-path rules; glob is allowed for path discovery only
#   - an active secure-opencode.service is bound to a certified content-hash
#     generation; startup-time rewrites do not create a false restart loop
#   - optional --behavioral mode proves two independent Task calls are emitted
#     in one assistant turn and checks a planning-only request never dispatches
#     a writer or creates an ODD tracker
#
# Important deployment invariant:
#   Editing this file changes its SHA256. Update VERIFY_SCRIPT_SHA256 in the
#   reviewed workflow-health-check.ts source before expecting this verifier to
#   pass its plugin-integrity section.
#
# Structure (queue Q04): this file is only the entry. The checks live in verify/NN-*.sh and are
# sourced in order after every module's sha256 is verified against the manifest below, so the single
# VERIFY_SCRIPT_SHA256 pinned in workflow-health-check.ts still binds the whole verifier. After
# editing any module run `python3 scripts/verifier_manifest.py update`; it regenerates the manifest
# and re-pins the plugin. `python3 scripts/verifier_manifest.py check` verifies both without writing.

set -uo pipefail

# BEGIN VERIFY_MODULES
VERIFY_MODULES=(
  "10-env.sh 2e40e24ab384302f3b7e8227e04ffc61a66ddbbd6006041b9e74129340b9208f"
  "20-helpers.sh 41defb1951d0601c30c0e2aec294c145d0655a4f6f635b36207a0963cab26b38"
  "21-opencode-major.sh c904c221e4536a6d2346eef12b8c41a8ccd0302445055f7f0fd3d943601f817f"
  "30-recover-config.sh 50eb3f5592291f08c3121b56cebb572aaa8661c00390e152763ff02a837dd2f7"
  "40-temp-and-routing.sh 8516dec379a9c711ff398d2e6117e3d4df93d49cb02c126419999752f9db65d8"
  "41-checker-systematic.sh d2b24934715d00f7d56fc86402bc20554bd9665b18f43c613ea19c402ad3dd14"
  "42-checker-runtime-agents.sh e3ab3706ce136917b46df9bc73a338dc00e4e0aaf809bf834ef8ac6e5ba4a8be"
  "50-section-0-recover.sh 9c41e6f18994edf64bf10e7d0a8b89ebd2157c0e60704d8812453f5348a066c4"
  "51-section-1-gentle-ai.sh 60fb3f944efe602aee7752b13aac9cadafcbb977785554eda5489f784db04d7b"
  "52-section-2-systematic-install.sh e77d591c848140f313d6cd1ae03697a52a21c7fcd51c99fcdf84903599703858"
  "53-section-2b-magic-context.sh 935a9d8b0b131e78814fd5c8d6d9c8770fbc9487f41993007321a25fe3541691"
  "55-section-3-skills.sh a0fedd41a62d8ddbedc81fb11430c3bf57b69d980e28640b68ba2b75597d247a"
  "55b-section-3b-prompt-references.sh d65fec7399283d3b95ee0bb03b4945359da73950f0133f158dfe6740a80fc487"
  "56-section-4-5-agents-registry.sh ccab683ef87f3ccd0fefc3f0933cdfebce702f0f55e1b398c5a19e46e9f7e56e"
  "57-section-6-plugin-mirrors.sh f9abb758f70f43a04c4ce76b2b9218e1d38ce8d4dc1fee56537a488fcd9c7180"
  "57b-section-6b-tool-decisions.sh 793aa16c003fc93d36166158ea92e6a50940042b234137b153f9639445d568b0"
  "58-section-7-recipe.sh 5685df71a06c6a7882b09ff2ef299eda1ec91084b67468d1ba2def128c167d8f"
  "59-section-8-9-config-runtime.sh 3be2b68805573d33d2e265f08213ef56e48f5d01f1b83ea9713b09397576a935"
  "60-section-9a-9b-secure-service.sh 5477749994b18573620191eeef79f90d856e16174e527c20bdcc7380a2f8ea64"
  "61-section-10-behavioural.sh 128bae59aa7c2fea31056d3a953552f02c34d79430fbf63b130d684a82ef9488"
  "61b-section-10b-claude-overlay.sh c1e23f35336d55dd1cb3e6c211c8c78e67243a4fa849ac6814903211799ec3cb"
  "62-section-11-summary.sh 2ef8566d73e15964e6f250084fcb791f50ac2c7e33ff20d40cc42fdf4672ab6d"
  "checkers/check-engram-v2.cjs 68542837eef3591c0d80898d38abe98147f692c23b413f30377fbe94787f8dde"
  "checkers/check-orchestrator-prompt-v2.py 8b8d1ff1af45f666d03a06b9043040cd19f9bbbb0d729d41f3e6c707034cd0cd"
  "checkers/check-orchestrator-skills-v2.py eb5e08fe84813cbfe2716ed6d35c73215789b15d953260c4ebabeca18fe7603f"
  "checkers/check-parallel-dispatch.py d970c748791710131a667b6cc1cd08ea280494c021d9b2bde520b1620208447e"
  "checkers/check-prompt-references.py 42171a0e2859e216c85e3efdb30c3e8553838bf75074cad8ae9421d34f13dce1"
  "checkers/check-q182-v2.cjs 4ea1e98f2b2ee03570366665dcca27f749c8064de3c03487e8e93cddae45b07a"
  "checkers/check-runtime-agents.cjs 33e7952d53e45b7ec0b691d860fb8278237db81fb0f475d446e1d6671f749e72"
  "checkers/check-stage-review-v2.cjs b02baa701b3d7498d2d816cadf79f6b999c397422ac67b3c5a4a737f2e2a56a7"
  "checkers/check-systematic-resolution.cjs ec8997e05b9b5cc390529abc62bb7608e11cf8885155ef7ea0606ac47bd16499"
  "checkers/oc-probe.sh e5b2ba64cad39b90ef5702dfb00c527bd67a275799b9f5542c5c9f25af117301"
  "checkers/routing-canonical.md 7633b396a383b4809ec0b949b6fb4978a57b677b4edd3b1117dfebec1262696f"
  "checkers/sandbox-tool-decisions.py f41c7462f36aee16235fbb9d6d3921e77f669218aacfbf91948067941d180732"
  "checkers/v2-agents-shim.cjs 93e716e96f9cc7cdcfaa73ecf7e64bed42bbbab70a04240b6433108353cf11e6"
  "checkers/v2-codegraph-grant-check.py 48988a33851707194e483eddada5f4973cb2defee47a4fdce4346535c5f3a1f7"
  "checkers/v2-config-check.py d1b3df3161a7b9b18f21d42610dcabff6951886d171ebc5caccadd39aebd79ae"
  "checkers/v2-expected-versions.json cf74fe0858dffda646a2852b5640dcf2c56e1c1ce00dff731ea9943d61e65a1f"
  "checkers/v2-github-mcp-check.py fa24359ddfcf24c21d52f4cfc2948a5813167116fb2574cc98b82f2edce9d386"
  "checkers/v2-plugin-resolve.py 5792db1b5ddf8b3bc72f03546d2046946a6b3a6404843aafa52d2e51cd4a0bbd"
  "checkers/v2-runtime-config.py 8756fc5aca544acbd8d262845e3ae83fa2dbe5f8fc8f5bbca96342477cae6c60"
  "checkers/v2-sandbox-plugins-check.py a26e2b97a6fcc668a2aa2f457877542ec780eb304380082c7634a1adafd6e3bd"
  "checkers/v2-version-drift.py 5bb995db1570bbf753a33bc8e32b95124153ba25275bb020f88fb33ae1ab3d48"
)
# END VERIFY_MODULES

# BEGIN VERIFY_LOADER
VERIFY_ENTRY_PATH=$(readlink -f "$0" 2>/dev/null || printf '%s' "$0")
: "${VERIFY_MODULE_DIR:=$(dirname "$VERIFY_ENTRY_PATH")/verify}"
verify_loader_fail() { echo "verify-workflow.sh: $*" >&2; exit 2; }
verify_listed=" "
for verify_module_entry in "${VERIFY_MODULES[@]}"; do
  verify_module_name=${verify_module_entry%% *}
  verify_module_want=${verify_module_entry##* }
  verify_listed="$verify_listed$verify_module_name "
  [ -f "$VERIFY_MODULE_DIR/$verify_module_name" ] || verify_loader_fail "module missing: $verify_module_name"
  verify_module_got=$(sha256sum "$VERIFY_MODULE_DIR/$verify_module_name" 2>/dev/null | awk '{print $1}')
  [ "$verify_module_got" = "$verify_module_want" ] || verify_loader_fail "module digest mismatch: $verify_module_name"
done
for verify_module_file in "$VERIFY_MODULE_DIR"/*.sh "$VERIFY_MODULE_DIR"/checkers/*; do
  [ -f "$verify_module_file" ] || continue
  verify_module_rel=${verify_module_file#"$VERIFY_MODULE_DIR"/}
  case "$verify_listed" in
    *" $verify_module_rel "*) ;;
    *) verify_loader_fail "unlisted module file: $verify_module_rel" ;;
  esac
done
for verify_module_entry in "${VERIFY_MODULES[@]}"; do
  case "${verify_module_entry%% *}" in
    checkers/*) ;; # run by the sections (bash "$OC_PROBE" ...), never sourced: sourcing oc-probe.sh would exec a bare opencode (the TUI)
    *.sh)
      # shellcheck source=/dev/null
      source "$VERIFY_MODULE_DIR/${verify_module_entry%% *}" ;;
  esac
done
# END VERIFY_LOADER
