# Q179 U4a — exact plugin pins on V2 and timer parse fix

## Status

Implemented, verified and installed in the working tree; deliberately UNCOMMITTED. The owner commits. No push, PR or merge.

## Identity and authority

- Unit: `q179-u4a-exact-pins`; worktree `q179-u1`; branch `feat/q179-exact-pins` from `main` at `53089a0` (U1 and U2 merged).
- Class: global tooling change. Route: `workflow-odd-secure`; writers `general` (sandbox), because `gentle-ai-worker` is refused in an Orca-dispatched `gentle-orchestrator` session (project memory 203); verifier `gentle-ai-verify-lean`.
- Threat model: In scope: upstream changes to hook, relay or review fields; drift between source and live config. Out of scope: a compromised npm registry or a hostile package author.
- Owner decision 13/12/26: exact pins everywhere; derive writes exact versions; AFT source pin `0.66.0`; the timer only reports.

## Problem

1. `derive_plugins` wrote `name@~version`. OpenCode 2.5.1 refreshes every range (`~`, `^`) or `@latest` spec by itself every 24 h and at activation, and no config key stops it, so a `~` live pin bypasses the guarded timer.
2. `read_specs` in `scripts/v2-plugin-autoupdate.py` ran `re.sub(r"/\*.*?\*/", ...)` over the whole file, so it deleted text inside JSON strings (the permission glob `"**/*.key"`) and the parse failed with "Expecting ',' delimiter". `v2-plugin-autoupdate.service` refused every run from 11/12.
3. `verify/checkers/v2-runtime-config.py` required a `~` range for `opencode-magic-context`, so the verifier would reject the derived live config once pins became exact.

## Tasks

- T1 `scripts/derive-v2-config.py`: `derive_plugins` emits `name@version` exact; `V2_PLUGIN_VERSIONS` and its dead override note removed; docstring and constants comment updated.
- T2 `global-config/opencode.json`: AFT pin is `@cortexkit/aft-opencode@0.66.0`.
- T3 `scripts/v2-plugin-autoupdate.py`: `read_specs` parses plain JSON first and falls back to `_strip_jsonc`, a character scanner that removes `//`, `/* */` and trailing commas only OUTSIDE strings.
- T4 `verify/checkers/v2-runtime-config.py`: magic-context ref must be an exact `@x.y.z` pin.
- T5 Tests updated: `test_derive_v2_config.py` (exact output, `ExactPins`, `T10_FILES` re-captured to `9f02df9f46d998bae174bdf7bf00a859dfcc03bdeee597d2401d47b476c76b24`, `PINNED_MAIN_OUTPUT`), `test_plugin_pins.py`, `test_v2_plugin_autoupdate.py` (`ConfigParsing`, exact-pin timer test), `test_v2_version_drift.py`, `test_q179_hold_core.py`, `test_verifier_v2_sections.py`, `test_orchestrator_prompt_source.py` (`NONPROMPT_CONFIG_SHA256` = `721c93fba387f00d23d3ef563c87c2ad98d069e535a2768be8f23d1532e25b88`).
- T6 `python3 scripts/verifier_manifest.py update`, then `check`.

## Acceptance criteria

- `derive_plugins(["@fro.bot/systematic@3.27.2"])` returns `["@fro.bot/systematic@3.27.2"]` and no notes. Met.
- The source config holds `@cortexkit/aft-opencode@0.66.0` and every registry entry is an exact pin. Met (`test_every_registry_entry_is_an_exact_pin`).
- `read_specs` reads a config that holds both a `"**/*.key"` glob and a `/* comment */`; plain JSON is never rewritten. Met, and the test now fails RED if the old whole-text regex returns.
- An exact live pin is never moved by the timer while a newer version is reported. Met (`test_an_exact_pin_is_never_moved_even_when_an_update_is_available`).
- `v2-version-drift.py` reports AFT clean against an exact live `0.66.0`. Met, checker unchanged.
- `verifier_manifest.py check` clean. Met.

## Authorized scope

`scripts/derive-v2-config.py`, `scripts/v2-plugin-autoupdate.py`, `global-config/opencode.json`,
`verify/checkers/v2-runtime-config.py`, `verify-workflow.sh`, `global-config/plugins/workflow-health-check.ts`,
and the seven test files named above. No sandbox guard, relay, live config, docs, or `odd/**` change beyond this tracker.

## Checks (observed)

- `python3 -m unittest tests.test_derive_v2_config tests.test_plugin_pins tests.test_v2_plugin_autoupdate tests.test_v2_version_drift tests.test_q179_hold_core tests.test_verifier_v2_sections tests.test_orchestrator_prompt_source`
  -> `Ran 518 tests`, `FAILED (failures=1, skipped=9)`.
- The single failure `B3dFingerprint.test_7b_an_unreadable_ancestor_refuses_instead_of_reading_as_no_symlink` reproduces identically on a pristine `53089a0` tree (`git archive` paired run). It exercises `_linked_ancestor`, which this unit does not touch; sandbox Python 3.13.5 does not route `Path.lstat()` through the mocked `os.lstat`. Pre-existing, non-blocking.
- `python3 scripts/verifier_manifest.py check` -> `ok: manifest and pin are current`.
- Lean verifier: `VERDICT: PASS`. Its one finding (the JSONC regression test was not discriminating) was fixed in one correction cycle; the restored old regex now raises `JSONDecodeError: Invalid control character at: line 2 column 30 (char 31)` on the same input.

## Progress

- T1–T6 complete. 14 changed paths, 205 authored lines (cap 400); `review-size-exception` not needed.
- `odd/tasks/q179-u4a-exact-pins.md` is a new untracked file to include in the owner's commit.

## Residual findings (not fixed, deliberately)

- `docs/upgrades/opencode-v2-operations.md` lines 63, 114, 312, 319, 344, 373, 377, 409, 428 and `docs/upgrades/opencode-v2-cutover.md:39` still describe `~x.y.z` derivation and the removed `V2_PLUGIN_VERSIONS`. Line 409's AFT rollback instruction now names a constant that does not exist and needs an owner rewrite.
- `scripts/patch-aft-v2-schema.py` (`VERSION = "0.62.0"`, Q44 backport) and `tests/test_patch_aft_v2_schema.py` default to the old AFT version; dormant, unchanged.

## Next step

Owner: commit the 14 paths, then run `derive --apply` before the next verifier run, then restart `secure-opencode-v2.service`.


## Revisions
- r1 2026-12-13T23:43:17Z gentle-orchestrator: Q179 U4a tracker: exact plugin pins on V2 and the timer JSON parse fix.
- r2 2026-12-14T00:20:36Z gentle-orchestrator: Q179 U4a tracker: implemented, verified, installed uncommitted; owner commits and runs derive.
