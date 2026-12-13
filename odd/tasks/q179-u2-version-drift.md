# Q179 U2 — Report source-to-live version drift

## Status

Implemented and verified in the working tree; deliberately UNCOMMITTED. The owner commits. No push, PR or merge.

## Identity and authority

- Unit: `q179-u2-version-drift`; worktree `q179-u1`; branch `feat/q179-u2-version-drift` from `main` at `c2a41a4` (U1 merged).
- Class: global tooling change. Route: `workflow-odd-secure`; writer `gentle-ai-worker`.
- Spec: `docs/specs/q179-version-pinning.md` section U2, quoted verbatim in the Tier 2 brief.
- Threat model: In scope: upstream changes to hook, relay or review fields; drift between source and live config. Out of scope: a compromised npm registry or a hostile package author.

## Problem

The source `global-config/opencode.json` holds exact npm pins, but V2 runs derived `~x.y.z` bases and a newer AFT override. No check reports when a configured live version leaves its source pin, and no check compares the installed `opencode2` and `gentle-ai` binaries with checked-in expectations.

## Tasks

- T1 `verify/checkers/v2-version-drift.py` (new): read-only checker. Source npm pin vs live base by package name; local refs and the derive V2 drops are omitted; missing, unexpected, duplicate and unsupported entries are reported; `opencode2` and `gentle-ai` versions are compared with the expected record. Exit 0 clean, 1 drift, 2 unavailable.
- T2 `verify/checkers/v2-expected-versions.json` (new): `{"opencode2": "2.5.1", "gentle-ai": "5.3.0"}`.
- T3 `verify/50-section-0-recover.sh`: in normal V2 mode, run the checker and print each line as `advisory:`; never set FAIL and never change the recovery outcome.
- T4 `tests/test_v2_version_drift.py` (new): fixture-driven controls plus the section advisory path.
- T5 `python3 scripts/verifier_manifest.py update` then `check`: manifest rows and the health plugin pin.

## Acceptance criteria

- Scoped `1.2.3` against `~1.2.3` and against exact `1.2.3` is clean, exit 0, with both core versions read.
- Only the live base changed to `~1.2.4` names the package and both versions, exit 1; core matches stay clean.
- Each changed core stub names that component and both versions, exit 1.
- A removed source package plus an added live package shows both, exit 1; local references and known V2 drops are omitted.
- Invalid config, duplicate package or failed binary names the unavailable input, exit 2, and independent comparisons stay visible.
- Derive-produced AFT `0.62.0` -> `~0.66.0` reads as drift.
- The section prints the advisory with a clean and with a failing existing check, and the health outcome is unchanged.
- Checker writes nothing: config, expected record and cache bytes are unchanged.

## Constraints

- Under 400 authored changed lines (measured 394: 392 additions plus 2 replaced digest lines; the parent-owned tracker is excluded).
- No change to derive, the plugin timer, sandbox guards or the relay.
- No full verifier run on the host; fixtures and stubs only. Only affected test files run.
- The writer does not touch `odd/**`; the parent owns the tracker.

## Checks

- `python3 scripts/verifier_manifest.py check` -> `ok: manifest and pin are current`.
- `python3 -m unittest tests.test_v2_version_drift tests.test_v2_plugin_load_section50 tests.test_verifier_v2_config tests.test_verifier_v2_packages tests.test_verifier_split tests.test_health_check_v2_only tests.test_cli_config_mirror` -> `Ran 123 tests`, one error, 4 skipped. The error is `tests.test_verifier_split.Manifest.test_checkers_are_valid_scripts`: the sandbox PATH resolves `node` to the inaccessible `/.msb/scripts`, so exec fails with EACCES before any file is read. The verifier classified it environmental: `node --version` alone fails, no unit `.cjs` file exists, and the test does not read candidate content.
- `gentle-ai-verify-lean`: PASS. Manifest digests hand-verified; fixture controls for clean, base bump, missing/unexpected, invalid config and failed binary matched; local refs and drops were absent; a mutation copy turned 5 drift assertions RED; fixture bytes were identical before and after runs.

## Progress

- Tracker created via `host_plan_write`. Mirror write remains unimplemented.
- Writer `ses_d8e77e774ffe2Pi0axWPRtwrqS` implemented and applied T1-T5 to the host worktree.
- Verifier `ses_d8e6f4a1effeNi9bdX1zrllqww` returned PASS on the installed candidate.

## Next step

- The owner commits the six paths. After merge to `main`, run the read-only `python3 scripts/verifier_manifest.py check`, then the owner runs `python3 scripts/derive-v2-config.py --apply` and restarts `secure-opencode-v2.service`.

## Route evidence

- `ROUTE: global tooling | intent: authorized change | route: workflow-odd-secure | specialist: gentle-ai-worker | basis: WORKFLOW.md`
- Trigger: mutation rule; every file change needs a sandbox writer.
- Named Task dispatch observed: `gentle-ai-worker` `ses_d8e77e774ffe2Pi0axWPRtwrqS`; `gentle-ai-verify-lean` `ses_d8e6f4a1effeNi9bdX1zrllqww`.

## Log

- 2026-12-13 — tracker created; writer dispatch followed.
- 2026-12-13 — writer applied the change; manifest check ok; 123 tests with one environmental node error; verifier PASS. No commit.


## Revisions
- r1 2026-12-13T22:30:36Z gentle-orchestrator: Q179 U2 tracker created before writer dispatch
- r2 2026-12-13T22:51:00Z gentle-orchestrator: Record writer and verifier evidence; unit verified, uncommitted
