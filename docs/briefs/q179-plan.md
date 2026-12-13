# Q179 initial plan r1 (Tier 2, 13/12/26)

Owner decision 13/12/26: option 1. Pin the core (OpenCode CLI, gentle-ai); keep the guarded plugin patch
timer; add a source-to-live drift check; hold a maintenance session every two weeks, plus one for each
security release.

**Threat model:** in scope: an upstream release that silently changes hook, relay or review fields; drift
between the source config and the live config. Out of scope: a compromised npm registry or a hostile
package author (other controls cover those). Findings beyond this go under OUT_OF_SCOPE and do not block.

**Risk:** medium (operational contract, no security guard change). Route: lean; Codex writes the spec (D1).

## Facts (Tier 2, checked 13/12/26)

| Item | Now | Source of change |
|---|---|---|
| OpenCode CLI | `@opencode/cli` 2.5.1, exact in `~/.local/share/opencode-v2/prefix/package.json` (backup `package.json.bak-2.2.5`) | manual `npm install --prefix` (sandbox `docs/upgrades/opencode-v2-install-checklist.md:55`) |
| gentle-ai | 5.3.0, Homebrew (`/home/linuxbrew/.linuxbrew/Cellar/gentle-ai/5.3.0`), not pinned (`brew list --pinned` shows only `nono`) | `~/.local/bin/check-updates.sh` offers `brew upgrade` for all outdated formulae |
| npm plugins | exact in workflow `global-config/opencode.json`; `scripts/derive-v2-config.py` writes `~x.y.z`; `v2-plugin-autoupdate.timer` (daily) moves patches with a gate and pin-back | `aft-opencode` source `0.62.0`, live `~0.66.0` (drift) |
| `autoupdate`, `automations` | not set in source or live config | - |
| Maintenance doc | sandbox `docs/upgrades/opencode-v2-maintenance.md` (update loop, per-artifact procedure, rollback, resolved-version record, quick checklist) | sandbox Tier 2 owns |
| gentle-ai upstream rule review | procedure in `docs/TODO.md` Q179 "Upstream rule review" (persona and orchestrator block diff, owner approval) | - |

The four Q178 relay fixes (S4-3o to S4-3s) came from OpenCode 2.5.1 field changes, so the CLI and gentle-ai
are the pins that matter.

## Units

1. **U1 pins (host, owner commands).** `brew pin gentle-ai`. `check-updates.sh` keeps the pinned core out of
   its "apply all" script and reports it as "held for maintenance session" (OpenCode CLI prefix and
   gentle-ai). The OpenCode CLI stays exact in the prefix `package.json`; record the rule that only a
   maintenance session changes it. Set `"autoupdate": false` in the source if OpenCode 2.5.1 reads that key
   for the CLI (Codex to check against the binary or docs; omit if not read).
2. **U2 drift check (workflow repo).** A verifier check (or `derive-v2-config.py --check`) that reports each
   npm plugin whose live range base differs from the source pin, and the live CLI and gentle-ai versions
   against a recorded expected-version file. Report-only, no write. Decide whether the plugin timer writes its
   accepted patch back to the source pin (proposal: no; the maintenance session reconciles the source).
3. **U3 checklist (tracker).** `docs/maintenance/checklist.md`: one session procedure that links the sandbox
   maintenance doc for OpenCode and plugins, the gentle-ai upstream rule review, the Q178 relay probe
   (`docs/specs/q178-probe/`) and a native-review smoke run on a tiny candidate, then the report shape
   (release notes read, hook and API diffs: subagent report gate, session create, tool editor,
   permission.assert, context and model.request hooks; magic-context and gentle-ai contract checks; proposed
   upgrade set with risk; owner commands). Cadence: every two weeks plus each security release; a reminder
   mechanism (proposal: a systemd user timer that sends a desktop notification, as `check-updates.timer` does).
4. **U4 first session.** Run the checklist once, record the report, reconcile the `aft-opencode` drift.

## Coordination

The sandbox Tier 2 owns `opencode-v2-maintenance.md`, the install checklist and the relay. U3 links them
and does not copy them. Tell the sandbox Tier 2 the cadence and the pin rule before U4.

## Questions for the Codex spec

1. Does OpenCode 2.5.1 auto-update the CLI or npm plugins by itself (config keys `autoupdate`, `automations`,
   or a default)? Give evidence.
2. Where does the U2 check fit best: verifier module, derive `--check`, or the plugin timer report?
3. Exact done-means and tests for U1-U3; U4 is the owner-run trial.
