# Q179 U4a brief: exact plugin pins on V2 and timer parse fix (Risk: medium)

Repository: workflow_optimisation. Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q179-u1
Branch: feat/q179-exact-pins. Tier 2 made the branch from main 53089a0 (U1 and U2 are merged).

Threat model: In scope: upstream changes to hook, relay or review fields; drift between source and live config. Out of scope: a compromised npm registry or a hostile package author.

Owner decision (13/12/26, verbatim "Yes" to): "Exact pins everywhere. Derive writes exact versions to the live config, with no `~`. The AFT source pin becomes `0.66.0`. The timer only reports. All updates come from the maintenance sessions."

Evidence (sandbox Tier 2, 13/12/26): the OpenCode 2.5.1 plugin supervisor applies updates by itself for every npm plugin spec that is a range (`~`, `^`) or `@latest`, every 24 h and at activation. It does not follow an exact version. No config key controls it. So `~` ranges in the live config let OpenCode bypass the guarded timer.

Defect (Tier 2 verified): `v2-plugin-autoupdate.service` refused every run from 11/12 with "Expecting ',' delimiter". Cause: `read_specs` in `scripts/v2-plugin-autoupdate.py:77-78`. The regex `/\*.*?\*/` deletes text inside JSON strings, for example the permission glob `"**/*.key"`.

Outcome:
1. `scripts/derive-v2-config.py` `derive_plugins` writes `name@version` (exact) for each registry pin, not `name@~version`. Update the comments and the module docstring that describe `~x.y.z` ranges.
2. `global-config/opencode.json`: set `@cortexkit/aft-opencode@0.66.0`. Remove the now redundant `V2_PLUGIN_VERSIONS` entry for AFT, and its note logic if it becomes dead code.
3. `scripts/v2-plugin-autoupdate.py` `read_specs`: parse the config without changes to string content. Use `json.loads` first; strip JSONC comments only outside strings when plain JSON fails. Add a test with a `"**/*.key"` glob and a `/* comment */`.
4. With exact live pins, the timer must not move a pin. Confirm this with a test. It may still report available updates.
5. Update the tests that pin `~` output, plugin pins or config digests (for example `tests/test_derive_v2_config.py`, `tests/test_plugin_pins.py`, `tests/test_v2_plugin_autoupdate.py`, `NONPROMPT_CONFIG_SHA256` in `tests/test_orchestrator_prompt_source.py`).
6. The U2 checker (`verify/checkers/v2-version-drift.py`) must report AFT clean against an exact live `0.66.0`. Do not change the checker unless a test shows a defect.

Constraints:
1. Stay under 400 authored changed lines.
2. Do not change sandbox guards, the relay, or the live config. The owner runs derive and restart.
3. If you edit verify-workflow.sh or a verify module, run `python3 scripts/verifier_manifest.py update`, then `check`.
4. Run only the affected test files. Tier 2 runs the full suite.

Report: changed files, test commands and results, a derive dry run to a scratch `--out` folder with its `plugins` list, and any other consumer of the AFT source pin that you found. Do not commit; the owner commits.
