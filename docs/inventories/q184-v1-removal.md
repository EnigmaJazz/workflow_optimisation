# Q184 inventory: V1-only code in the workflow repo (28/11/26)

Read-only inventory of `~/ai-workspace/workflow_optimisation-main` at `2862c3b`, made by three Haiku
explorers and spot-checked by Tier 2. Rows marked *provisional* were classified from greps only.

## Host facts (Tier 2, checked)

- `opencode` on PATH is still V1 1.19.5 (`~/.opencode/bin/opencode`). V2 is `opencode2` 2.3.2.
- `verify/21-opencode-major.sh:5-24` detects the major from `opencode --version`, so a bare
  `bash verify-workflow.sh` takes the V1 path and mutates `~/.config/opencode`. Unknown (0) behaves as V1.
- `secure-opencode.service` and `ai-proxy.service` are inactive; `secure-opencode-v2.service` is active.

## V2 still depends on V1-era state (fix first, slice S0)

| Dependency | Where | Fix |
|---|---|---|
| gentle-ai skills `work-unit-commits`, `chained-pr` are copied from the live V1 root | `scripts/derive-v2-config.py:134-162` | carry them under `global-config/skills/` or install them into the V2 root; derive stops reading the V1 root |
| `{file:./x}` refs in `opencode.json` may resolve from the live V1 root | `derive-v2-config.py:168-183`, `:438` | resolve from `global-config/` only |
| `write_cache_prune_approval` reads V1 `$OPENCODE_CONFIG_FILE`, `$TUI_CONFIG_FILE` on V2 | `verify/30-recover-config.sh:1-59`, caller `62:9` | point at the V2 config |
| Probe-list extraction reads the V1 runtime-agent checker copy | `verify/59:113-118`, written by `42:1` | move the extraction input off module 42 |
| `CAN_RUNTIME_PROBE` gating fed by the V1 health-plugin re-check and V1-only `$SELF_SHA` | `verify/57:361-375`, `10:84`, `57:40`, `59:34` | gate from V2 state |
| Retired-model grep reads V1 `$OPENCODE_CONFIG_FILE`, unguarded | `verify/50:183-190` | read the V2 config |
| Version detection defaults to V1 | `verify/21:5-24`, `checkers/oc-probe.sh:24` | detect via `opencode2`; refuse, never fall back to V1 |
| Health plugin's verifier path is the stale checkout | `global-config/plugins/workflow-health-check.ts:84` | V2 entry path (folds in cancelled Q143) |

Checked and *not* a V1 dependency: Systematic's `systematic.jsonc` is synced into the V2 overlay HOME
(`<config root>/home/.config/opencode`, `derive-v2-config.py:462-473`), not the V1 root.

## Verifier (`verify/`)

| Module | Class | V1 part (approx lines) |
|---|---|---|
| 10-env.sh | shared | V1 paths `:34-49`, `:84-94` (`secure-opencode.service` at `:94`) |
| 20-helpers.sh | shared | `check_plugin_loads` on V1 `$PLUGINS_DIR` `:134` |
| 30-recover-config.sh | mixed | `recover_opencode_config` `:61`, `recover_tui_config` `:352`; keep `write_cache_prune_approval` |
| 31-, 32-recover-*.sh | V1-only | whole modules (callers `50:130`, `:147`, `:164`) |
| 40-temp-and-routing.sh | shared, *provisional* | V1 plugin and auto-update-lock checks `:136-212` run on V2 too |
| 42-checker-runtime-agents.sh, checkers/check-runtime-agents.cjs | V1-only | whole, after the S0 move |
| 50-section-0-recover.sh | mixed | V1 branch `:20-181` (~160) |
| 52-section-2-systematic-install.sh | mixed | V1 `:30-175` (~146) |
| 53-section-2b-magic-context.sh | mixed | V1 `:17-108` (~92) |
| 54-section-2c-package-integrity.sh | mixed | V1 `:5-63` (~58) |
| 57-section-6-plugin-mirrors.sh | mixed | V1 `:16-358` (~343), incl. `secure-opencode.service` witness `:221-358` |
| 59-section-8-9-config-runtime.sh | mixed | V1 `agent list` `:51-53`, V1 checker `:174-182` |
| 60-section-9a-9b-secure-service.sh | mixed | V1 `/agent`, `/mcp`, `/config` on :4096 `:15-34`, `:46-90` (~65); keep `classify_github_mcp_result` |
| checkers/recover-cli-config.py | V1-only | caller `50:58` |
| checkers/oc-probe.sh | switch | V1 fall-through `:24` |
| 41, 51, 55, 55b, 56, 57b, 58, 61, 61b, 62, `checkers/v2-*` | shared or V2 | none (41, 51, 55-58 *provisional*) |

Digest pin: `verify-workflow.sh:88-128` manifest, loader `:136-159`; regenerate with
`python3 scripts/verifier_manifest.py update` after every verifier edit
(re-pins `workflow-health-check.ts:92`).

## Plugins (`global-config/plugins/`)

Each plugin exports `{id, setup (V2), server (V1)}`; the host picks by key. Remove `server` and keep `setup`.

| File | V1 part |
|---|---|
| systematic-routing-guard.ts | `serverV1` `:1348-1371`; V1 comments in the shared core `:956`, `:966`, `:984` |
| workflow-health-check.ts | `serverV1` `:280-293` (launches the V1 verifier) |
| astra-sol-upgrade.ts | `serverV1` + `addAliasesV1` `:67-109`; V1 `modelID` spelling in `normalizeModel` `:31-32` |

`docs/PLAN.md` Constraints require dual-mode plugins: the same unit must amend that constraint.

## Config, scripts, units

- `global-config/tui.json`: V1-only (derive skips it, `derive-v2-config.py:11`); read by `scripts/plugin_pins.py:20`.
- V1-referencing: `prune-opencode-plugin-cache.py:334`, `:376`; `scripts/changeset.py:27` default `~/.config/opencode`;
  `scripts/opencode-v2-db-swap.sh:31` and `opencode-v2-preflight.py:24` (comparison lists, keep or trim);
  `derive-v2-config.py:29`, `:437`, `:489` (refuse V1 dirs; keep as guards).
- `systemd/opencode-cache-prune.service:10` runs from the stale checkout `~/ai-workspace/workflow_optimisation`.
- `changesets/opencode-v2-units/secure-opencode-v2.service:12` `Conflicts=secure-opencode.service` (harmless; drop with the V1 units).

## Tests

- Mostly V1: `tests/routing-guard/routing-guard.test.ts` (drives `server`; V2 counterpart is `routing-guard-v2.test.ts`).
  Keep its `setup` shape check (`:159-168`) if not already covered.
- Path rewrite, not delete: `tests/use-grep-tool/use-grep-tool.test.ts:7` loads `~/.config/opencode/plugins`.
- V1 cases inside dual-mode files (keep V2 cases and positive controls): `test_verifier_v2_mode.py`
  (`:60`, `:110`, `:120`, `:126`, `:179`, `:210`, `:215`, `:336`, `:341`, `:421`, `:443`, `:463`), `test_verifier_v2_stream.py`
  (`:43`, `:70`), `test_verifier_v2_sections.py` (`:58`, `:68`, `:95`), `test_verifier_v2_packages.py` (`:96`, `:272`, `:285`),
  `test_verifier_v2_github_mcp.py` (`:130-137`), `test_health_check_dual_mode.py` (`:123`), `test_derive_v2_config.py`
  (`:140`, `:259-280`, `:293`, `:475`, `:500`, `:714`, `:772`).

## Docs

- Operational V1 text: `CLAUDE.md:53`, `:59`, `:73`, `:100-102`; `WORKFLOW.md:26`, `:436`;
  `docs/upgrades/opencode-v2-operations.md:237`, `:287-312`; `docs/upgrades/gentle-ai-v4.md:142-146`, `:275-276`;
  `docs/github-read-only-mcp.md:13`, `:22`; `global-config/skills/workflow-route/references/session-decisions.md:91`.
- Stale verifier models (Tier 2 grep; the explorer missed these): `WORKFLOW.md:164`, `:559` name
  `claude-agent/haiku` and `opencode-go/grok-4.7`; the live high-risk seat is `openai/gpt-6.2-sol`.
- History, keep with a "V1 retired 28/11/26" banner: `docs/upgrades/opencode-v2-cutover.md`, `docs/HANDOFF-2026-10-02.md`,
  dated handoffs and brainstorms.

## Proposed slices (each under ~400 authored lines; deletions dominate)

- **S0, V2 independence** (high risk: derive and verifier gating). The eight fixes in the first table, with tests.
  After S0, V2 derive and verify must pass with `~/.config/opencode` moved aside.
- **S1, verifier V1 branches**: modules 30-32, 42, 50, 52-54, 57, 59, 60, `oc-probe.sh`, and their V1 test cases.
  Likely two units (S1a: 30-32, 50, 52-54; S1b: 42, 57, 59, 60, probe). Manifest and pin regenerated in each.
- **S2, plugins**: drop `server` branches, the V1 routing-guard suite, the PLAN dual-mode constraint.
- **S3, scripts, config and docs**: `tui.json`, `plugin_pins.py`, `changeset.py` default, prune script, unit file path,
  CLAUDE.md, WORKFLOW.md (incl. stale models), upgrade docs banners.
- **S4, owner host cleanup** (owner actions only, after S0-S3 deploy): disable the V1 units, archive `~/.config/opencode`,
  remove `~/.opencode/bin/opencode`.

Threat model (owner accepted 28/11/26, D41): in scope, accidental breakage of the live V2 stack (derive, verifier, plugins) and
loss of a working rollback; V2's known-good point is the rollback, so each slice must leave V2 deploy and verify green.
Out of scope: hostile actors, multi-user or enterprise concerns.
