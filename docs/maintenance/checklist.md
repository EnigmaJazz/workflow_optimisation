# Maintenance session checklist (Q179 U3)

Spec: `docs/specs/q179-version-pinning.md` (S7, S8). This file is the tracker procedure and report
template. It links the sandbox procedures and does not copy them.

## Cadence and triggers (S7)

- **Regular session:** every two weeks. The owner keeps a calendar reminder that repeats every two
  weeks. The reminder only starts a session. It does not apply updates.
- **Extra session:** each security release of `@opencode/cli`, gentle-ai or a pinned plugin.
- **Lead:** the tracker Tier 2. It coordinates with the workflow Tier 2 and the sandbox Tier 2.
- **Held cores:** `@opencode/cli` `2.5.1` (V2 prefix, exact) and gentle-ai `5.3.0` (`brew pin`). Only an
  owner-approved session changes a core version.

## Linked procedures (S8)

| Item | Where | Owner of the procedure |
|---|---|---|
| V2 maintenance guide | `~/agent-sandbox-integration/docs/upgrades/opencode-v2-maintenance.md` | sandbox Tier 2 |
| V2 install checklist | `~/agent-sandbox-integration/docs/upgrades/opencode-v2-install-checklist.md` | sandbox Tier 2 |
| gentle-ai upstream rule review | `docs/TODO.md` Q179, "Upstream rule review" | tracker Tier 2 |
| Q178 live probes | `docs/specs/q178-probe/README.md` | tracker Tier 2 |

## Session steps

1. Read the current state. Run the U1 and U2 commands below. Record every output.
2. Collect release notes for each candidate version: `@opencode/cli`, gentle-ai, each npm plugin.
3. Compare the current and proposed binaries or types for these contracts:
   subagent report gate, session create, tool editor, `permission.assert`, context, `model.request`.
4. Check Magic Context isolation and the gentle-ai contract (upstream rule review, `docs/TODO.md` Q179).
5. Run the Q178 probes (`docs/specs/q178-probe/README.md`).
6. Run a native-review smoke check on a small authorized candidate. Record the result.
   If consent is necessary, the owner gives it. If the check cannot run, record the reason.
   Tier 2 does not grant consent and does not change the review mode.
7. Write the report (template below). Give the owner one decision for each proposed change.
8. After the owner decides, apply only the approved changes. Verify them. Repin the cores.
9. Run U2 again. Record the result. Commit the report under `docs/maintenance/`.

## Commands

U1, current core versions and the hold (Fish):

```fish
~/.local/share/opencode-v2/prefix/node_modules/.bin/opencode2 --version
jq -r '.dependencies["@opencode/cli"]' ~/.local/share/opencode-v2/prefix/package.json
brew list --versions gentle-ai
brew list --pinned
~/.local/bin/check-updates.sh
```

U2, source-to-live drift (report only; exit 0 clean, 1 drift, 2 unavailable):

```fish
cd ~/ai-workspace/workflow_optimisation-main
python3 -B verify/checkers/v2-version-drift.py --source global-config/opencode.json --live ~/.local/share/opencode-v2/config/opencode/opencode.json --expected verify/checkers/v2-expected-versions.json --opencode ~/.local/share/opencode-v2/prefix/node_modules/.bin/opencode2 --gentle-ai /home/linuxbrew/.linuxbrew/bin/gentle-ai
```

Approved CLI change. Set `approved_cli` to the approved exact version first:

```fish
set approved_cli <exact-version>
npm install --prefix ~/.local/share/opencode-v2/prefix --save-exact --no-audit --no-fund @opencode/cli@$approved_cli
systemctl --user restart secure-opencode-v2.service
```

Rollback of the CLI: run the same `npm install` with the previous exact version, then restart.

Approved gentle-ai change. Record the exact formula version and the rollback route before you unpin.
Do not use a general `brew upgrade`:

```fish
brew list --versions gentle-ai
brew unpin gentle-ai
brew upgrade gentle-ai
brew pin gentle-ai
```

After a CLI or gentle-ai change, update `verify/checkers/v2-expected-versions.json` and its digest
files (`python3 scripts/verifier_manifest.py update`), then derive and restart.
After a gentle-ai change, follow the sync procedure in `docs/TODO.md` Q179 "Upstream rule review".

## Report template

Copy to `docs/maintenance/<yyyy-mm-dd>-session.md`.

```markdown
# Maintenance session <dd/mm/yy>

- Trigger: regular | security release <link>
- Lead: tracker Tier 2. Sandbox Tier 2 handoff: confirmed <date> | open

| Component | Current | Proposed | Resolved | Release notes |
|---|---|---|---|---|
| @opencode/cli | | | | |
| gentle-ai | | | | |
| <plugin> | | | | |

| Contract | Result | Evidence |
|---|---|---|
| subagent report gate | | |
| session create | | |
| tool editor | | |
| permission.assert | | |
| context | | |
| model.request | | |
| Magic Context isolation | | |
| gentle-ai contract | | |
| Q178 probes | | |
| native-review smoke | | consent or reason not run |

- Risk:
- Owner decision (verbatim):
- Fish commands applied:
- Verification after the change (U2 output, exit code):
- Rollback route:
- Remaining holds:
```
