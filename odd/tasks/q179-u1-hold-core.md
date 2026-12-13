# Q179 U1 — Hold the core

## Status

Implemented and verified in the working tree; deliberately UNCOMMITTED. Tier 2 and the
owner review and commit. No push, PR or merge.

## Identity and authority

- Unit: `q179-u1-hold-core`.
- Project: repository `workflow_optimisation`, worktree `q179-u1`.
- Branch: `feat/q179-u1-hold-core` (Tier 2 branched it from `main` at `a9e8707`).
- Class: global tooling change. Route: `workflow-odd-secure`; writer `gentle-ai-worker`.
- Spec: `docs/specs/q179-version-pinning.md` section U1, quoted verbatim in the Tier 2 brief.
- Threat model: In scope: upstream changes to hook, relay or review fields; drift between source and live config. Out of scope: a compromised npm registry or a hostile package author.

## Problem

`~/.local/bin/check-updates.sh` treated `@opencode/cli` and `gentle-ai` as ordinary
packages: it ran a bare `opencode upgrade` and a bulk `brew upgrade`, so a boot-time
scan could move a held core package. Source `global-config/opencode.json` carried no
`autoupdate` or `automations` setting.

## Build

- T1 — `host-scripts/check-updates.sh`: exclude `gentle-ai` from the Homebrew
  allowlist, build `brew upgrade '<formula>'...` from the allowlist only, delete the
  OpenCode-resolution/upgrade path, always report both held packages in the report and
  the notification, and drop the stale apply script when only held items remain.
- T2 — `global-config/opencode.json`: `"autoupdate": false` and `"automations": false`
  at the top level. The derive logic is not edited.
- T3 — `tests/test_q179_hold_core.py`: isolated-`HOME` behavior tests with stubbed
  managers, plus a derive fixture proving the settings are carried and the plugin range
  projection is unchanged.

## Acceptance criteria

- With `gentle-ai` plus one unrelated formula outdated, the generated script names only
  the unrelated formula, and running it upgrades only that formula.
- With held items only, the report carries exactly two `held for maintenance session`
  notices, no apply command, and the stale apply script is removed.
- An `opencode2` alias in a fixture causes no OpenCode upgrade.
- A derived fixture keeps `autoupdate=false` and `automations=false`, and the
  `name@version` -> `name@~version` plugin projection is unchanged.

## Constraints

- Under 400 authored changed lines (observed 215 additions; 55 added plus 59 removed
  in the script, 2 config lines, 158-line new test file).
- Sandbox guards, the relay, derive logic and the plugin timer are unchanged.
- No `brew`, `opencode upgrade` or generated apply script ran on the host; the tests
  use stubs in an isolated `HOME`.
- Both settings are not a plugin update guard.

## Evidence

- `bash -n host-scripts/check-updates.sh` — exit 0.
- `python3 -m json.tool global-config/opencode.json` — valid JSON (the exact
  `python3 -c` form was blocked by the sandbox argv guard).
- `python3 -m unittest tests.test_q179_hold_core tests.test_v2_config` — `Ran 15 tests`,
  `OK`.
- Installed pin read on the host: `~/.local/share/opencode-v2/prefix/package.json` has
  `"@opencode/cli": "2.5.1"`, which matches S1. The `gentle-ai` Homebrew version was
  not readable without running `brew`, so the owner confirms it.
- Native RDD mode at verification: `on` (decided by global). Assessment and review
  belong to the committed candidate, which Tier 2 owns.

## Log

- 2026-12-13 — tracker created by the orchestrator via `host_plan_write`; writer
  dispatched. Mirror write remains unimplemented.
- 2026-12-13 — `gentle-ai-worker` (`ses_d8eb76b60ffe45xHaRrw9LzcNr`) applied the
  three-file change; orchestrator read-only verification matched the brief; tracker
  updated to revision 2. No commit. Unused `ver_lt` helper retained (out of scope).


## Revisions
- r1 2026-12-13T21:20:26Z gentle-orchestrator: Q179 U1 hold-the-core tracker created before writer dispatch
- r2 2026-12-13T21:28:31Z gentle-orchestrator: Record writer result and read-only verification evidence
