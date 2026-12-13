# Q179 — Pin the core and review updates in maintenance sessions

**Risk:** medium (operational contract; no security guard change).

**Threat model:** In scope: upstream changes to hook, relay or review fields; drift between source and live config.
**OUT_OF_SCOPE:** A compromised npm registry or a hostile package author. These findings do not block Q179.

The 13 December 2026 decision supersedes the older requirement for exact live plugin pins in `docs/TODO.md:1008–1010`.
Keep exact source pins and the guarded patch timer. Hold maintenance every two weeks and for each security release.
Limit each unit to fewer than 400 authored changed lines. Do not change sandbox guards or the relay in these units.

## Answers to the plan questions

1. **OpenCode 2.5.1 has separate CLI and plugin update paths.** The installed bundle `@opencode/cli/bin/opencode.exe:997715` maps legacy `autoupdate: false` to `disable`. The modern `update` key takes precedence within a file. The updater uses the last valid policy from `config.json`, `opencode.json`, and `opencode.jsonc` in its config directory. The default is `notify`; automatic mode can apply a CLI update. `OPENCODE_DISABLE_AUTOUPDATE` also stops the CLI check. `automations` controls scheduled actions and defaults to true (`opencode.exe:998459`). It is not an update control.

   The plugin supervisor checks at activation and on a 24-hour cycle. It applies available updates for targets that follow their spec, then reloads plugins (`opencode.exe:1003679`, `:1007313`). The npm rule follows explicit ranges and explicit `latest`, but not exact versions (`opencode.exe:997976`). Neither CLI update key controls that supervisor. No separate disable control was verified in the installed build. The guarded timer is therefore not the only update path for live `~` ranges. Do not accept a load check after restart as proof that every update passed the timer gate. The bundle references count newline bytes in the installed executable; the CLI updater, automation schema, and supervisor start near byte offsets 171988500, 174186408, and 185159570.

2. **Put U2 in the verifier.** Use a standalone read-only checker and print its result in the V2 verifier section. This covers both core versions and plugin pins without calling derive or the timer. The existing checker runs a derive dry run and reports whole-file differences (`verify/checkers/v2-config-check.py:23–50`). Keep that behavior. The timer updates and can restore the live pin (`scripts/v2-plugin-autoupdate.py:152–163,193–211`). It must not write accepted patches to source.

3. **Use S1–S9 and the done conditions below.** Tier 5 supplies fixture results. The owner supplies live trial evidence for U4.

## U1 — Hold the core

**Files:** Host `~/.local/bin/check-updates.sh` and generated `~/.local/bin/apply-updates.sh`. Workflow `global-config/opencode.json`. Host `~/.local/share/opencode-v2/prefix/package.json` and `package-lock.json` change only on an approved CLI install.

- **S1.** Keep `@opencode/cli` at exact `2.5.1` in the V2 prefix (`prefix/package.json:2–4`). Use the V2 `opencode2` binary (`sandbox scripts/secure-launcher-v2.conf:14–23`). Pin installed gentle-ai `5.3.0` with Homebrew. If either installed version differs, report it before changing a pin. Only an owner-approved maintenance session changes a core version.
- **S2.** Report both packages as `held for maintenance session`, even when there are no other updates. Do not generate an unqualified `brew upgrade` or `opencode upgrade`. Apply only the allowlisted results of the existing Homebrew scan, with gentle-ai excluded. Preserve unrelated updates and remove a stale apply script when only held items remain. The current script emits a bulk Homebrew command and resolves a bare OpenCode command at apply time (`~/.local/bin/check-updates.sh:105–115,198–224,315–328,385–399`).
- **S3.** Set `"autoupdate": false` in source. Set `"automations": false` unless the owner opts in. Verify the derived V2 file carries these values (`scripts/derive-v2-config.py:728–736`). Check that no later effective update policy overrides the CLI setting. These settings must not be reported as a plugin update guard.

**Behavior tests:** Use an isolated HOME and stubbed managers. With gentle-ai and one unrelated formula outdated, generate and run the apply script against the stubs. Only the unrelated formula must receive an upgrade. With held items only, verify the two notices, no apply command, and stale-script removal. Use a V2 binary alias in a fixture and verify no OpenCode upgrade runs. Verify both settings in a derived fixture and verify that plugin range projection is unchanged.

**Owner commands:** Inspect the installed versions before pinning. If a version differs, stop before `brew pin`. Run the update scan after the owner installs the reviewed script. Do not run the generated apply script to prove the hold.

```fish
~/.local/share/opencode-v2/prefix/node_modules/.bin/opencode2 --version
jq -r '.dependencies["@opencode/cli"]' ~/.local/share/opencode-v2/prefix/package.json
brew list --versions gentle-ai
brew pin gentle-ai
brew list --pinned
~/.local/bin/check-updates.sh
```

**Done:** The owner confirms the two installed pins and held notices. Fixture results prove the apply script cannot select either core package. U4 records the live config check.

## U2 — Report source-to-live version drift

**Workflow files:** New `verify/checkers/v2-version-drift.py`, `verify/checkers/v2-expected-versions.json`, and `tests/test_v2_version_drift.py`. Update `verify/50-section-0-recover.sh`, `verify-workflow.sh`, and `global-config/plugins/workflow-health-check.ts`. Regenerate and check the digests with `scripts/verifier_manifest.py` (`verify-workflow.sh:78–88`). Do not change derive or the timer in U2.

- **S4.** Compare the exact source npm pins with the configured live `~x.y.z` bases or exact versions, by package name. Accept scoped names and live `{ "package": ... }` entries. Exclude local references and the V2 drops named in `scripts/derive-v2-config.py:253–275`. Report missing or unexpected npm entries. Report duplicate or unsupported entries as unreadable comparisons. Do not substitute resolved versions or the derive override for the source pin. Report AFT source `0.62.0` against live `~0.66.0`, including when derive produced that range (`global-config/opencode.json:1769–1775`; `scripts/derive-v2-config.py:94,269–275`). A same-base exact pin is not base drift.
- **S5.** Compare `opencode2 --version` from the V2 prefix and `gentle-ai --version` from the owner’s Homebrew installation with checked-in expectations `2.5.1` and `5.3.0`. Print component, expected or source version, and observed version or reason. Label missing or failed inputs as unavailable, not clean. The checker exits `0` for a clean result, `1` for drift, and `2` if a comparison is unavailable. Report valid comparisons even if another input is unavailable.
- **S6.** The checker writes nothing. It does not derive, update, restart, edit a cache, or read credentials. The V2 verifier displays its output as advisory and keeps the existing health result and recovery behavior. Do not call the full verifier a report-only command (`verify-workflow.sh:2–20`; `verify/50-section-0-recover.sh:8–25`).

**Behavior tests:** Invoke the public checker with fixture paths and stub version commands. Assert output, exit code, and unchanged config, version record, and cache bytes. Use these controls:

| Input | Required result |
|---|---|
| Matching core binaries; scoped npm `1.2.3` against `~1.2.3` and then exact `1.2.3` | Clean, exit `0`; both core versions and the package comparison were read. |
| Change only the scoped live base to `~1.2.4` | Name the package and both versions, exit `1`; leave core matches clean. |
| Change each core stub independently; keep the other inputs equal | Name the changed core component and both versions, exit `1`. |
| Remove one expected package and add a different live npm package | Show both differences, exit `1`; omit local references and known V2 drops. |
| Invalid config, duplicate package, or failed binary | Name the unavailable input, exit `2`; keep independent comparisons visible. |
| V2 verifier with checker drift and a clean existing check, then a failing existing check | Print the advisory in both cases. Do not change the existing health outcome. |

**Owner command:** Run the checker by itself to avoid verifier side effects. The flags also accept fixture paths.

```fish
cd ~/ai-workspace/workflow_optimisation-main
python3 -B verify/checkers/v2-version-drift.py --source global-config/opencode.json --live ~/.local/share/opencode-v2/config/opencode/opencode.json --expected verify/checkers/v2-expected-versions.json --opencode ~/.local/share/opencode-v2/prefix/node_modules/.bin/opencode2 --gentle-ai /home/linuxbrew/.linuxbrew/bin/gentle-ai
```

**Done:** The test report covers the comparison controls and the advisory path. The owner captures an initial drift report. The check does not change the drift it finds.

## U3 — Publish the session checklist

**Tracker file:** `docs/maintenance/checklist.md`. The sandbox Tier 2 keeps ownership of its maintenance guide and install checklist.

- **S7.** Tracker Tier 2 leads a session every two weeks and starts an extra session for each security release. Coordinate with workflow and sandbox Tier 2. Use an owner calendar reminder that repeats every two weeks. Treat security release notices as extra triggers. The reminder does not apply updates.
- **S8.** Link the sandbox `docs/upgrades/opencode-v2-maintenance.md`, its install checklist, `docs/TODO.md` Q179 upstream rule review, and `docs/specs/q178-probe/README.md`. Do not copy their procedures. Require release notes and binary or type comparisons for the subagent report gate, session create, tool editor, `permission.assert`, context, and `model.request`. Check Magic Context isolation and the gentle-ai contract. Run the Q178 probes and a native-review smoke check on a small authorized candidate. Record the smoke result, including consent or the reason it could not run. Do not grant consent or change review mode for the owner.

**Behavior check and done:** Follow the links and trace a sample report from trigger through review, owner decision, verification, and rollback. The template records the exact current, proposed, and resolved versions; release links; each contract result; risk; exact Fish commands; rollback; and remaining holds. Include the U1 and U2 commands. Use `npm install --prefix ~/.local/share/opencode-v2/prefix --save-exact --no-audit --no-fund @opencode/cli@$approved_cli` for an approved CLI change. Set `$approved_cli` to the approved exact version first. For gentle-ai, record the exact formula version and rollback route before unpinning. Repin after a verified install or rollback. Do not use a general Homebrew upgrade. The owner confirms the reminder and Tier 2 confirms the handoff.

## U4 — Run the first session

**Files:** Tracker `docs/maintenance/q179-first-session.md`. Workflow `global-config/opencode.json` and `scripts/derive-v2-config.py` for AFT reconciliation. If the owner approves a core change, update `verify/checkers/v2-expected-versions.json` and its two digest files from U2 after verification. The owner deploys the generated live config; do not edit it by hand.

- **S9.** Record the first session, including a no-upgrade result if applicable. Review AFT `0.62.0` versus `0.66.0`, the resolved version, and the timer log. If the owner approves `0.66.0` for the shared source, set that exact source pin and remove its redundant V2 override. Verify the change for other source consumers first. Do not overwrite an exact rollback pin or deploy a live range on the assumption that the timer gates native updates. Before accepting the guarded live update path, require sandbox Tier 2 evidence that the native path cannot bypass its gate. If that proof is absent, record the blocker and leave live state unchanged. Do not claim reconciliation or U4 completion.

**Owner commands:** Run U2 before and after reconciliation. Review the derive dry run before applying.

```fish
cd ~/ai-workspace/workflow_optimisation-main
python3 scripts/derive-v2-config.py --source global-config --sandbox-repo ~/agent-sandbox-integration --target ~/.local/share/opencode-v2/config/opencode
```

If the dry run would reopen a rollback pin or the update gate lacks proof, stop before `--apply`.

```fish
python3 scripts/derive-v2-config.py --source global-config --sandbox-repo ~/agent-sandbox-integration --target ~/.local/share/opencode-v2/config/opencode --apply
systemctl --user restart secure-opencode-v2.service
jq '{update, autoupdate, automations}' ~/.local/share/opencode-v2/config/opencode/opencode.json
cd ~/agent-sandbox-integration
bun scripts/check-v2-stack.ts
```

**Done:** The report has the owner’s decision, resolved versions, Q178 and review smoke evidence, and the post-change drift result. The AFT source and live bases agree. The guarded live path has evidence. A blocked trial is a record, not completion.

## Order and handoff

1. Complete U1, then U2. Do not deploy unrelated changes to make the drift report clean.
2. Complete U3. Give sandbox Tier 2 the cadence, exact core pins, and report-only checker command.
3. Give sandbox Tier 2 the native-follow evidence and the required gate proof before U4. Request exact-install wording, restart and rollback instructions, and resolved plugin evidence. Keep sandbox changes in its own review and delivery path.
4. Run U4 with the owner. Keep the existing timer and rollback records. Do not grant the timer authority to edit source.
