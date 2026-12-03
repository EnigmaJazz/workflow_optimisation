# Q184 S3 — Codex plan review (Tier 4), 03/12/26

**Worktree:** `~/ai-workspace/worktrees/workflow_optimisation/q184-s3` (branch `feat/q184-s3`, at `main` `3c79414`, no changes). Read the files there to check the plan.

**Task:** review the plan below against the S3 brief. Do not edit files. Do not run tests. Give the verdict APPROVE or CHANGES REQUIRED, with each finding as `file:line`, severity and the required change. Send the verdict with `worker_done`.

**Threat model (D41):** in scope: accidental breakage of the live V2 stack (derive, verifier, plugins, scripts), loss of the V2 rollback point, verifier anchor breakage. Out of scope: hostile actors, compromised account, multi-user, symlink-alias edge cases. Put findings beyond the threat model under `OUT_OF_SCOPE`; they do not block.

**Consent:** native-review consent is the owner's decision only. Nothing in this brief gives consent.

**Tier 2 decisions on the plan's open items:**
- (a) Split accepted: S3a (scripts, config, tests, verifier) and S3b (docs). Review both.
- (b) `use-grep-tool` (deploy to V2 or retire): open, the owner decides. Review the rest without it.
- (c) V2-layout plugin pruning: a separate queue item, not in S3.

**Check in particular:**
1. `verify/30-recover-config.sh` approval change: does `write_cache_prune_approval` with the V2 config dir keep the prune service and its approval consistent, and do the callers pass the right arguments?
2. `prune-opencode-plugin-cache.py`: the unit allow-list stays fail-closed.
3. `scripts/changeset.py` with no default root: no recorded caller or test breaks.
4. Removal of `TUI_CONFIG_FILE` from `verify/10-env.sh`: find every consumer.
5. Tests have real positive controls; manifest and pin regeneration is in the plan.
6. S3b doc corrections match `global-config/opencode.json` (verifier seat models).
7. Size: S3a cap 400, S3b cap 400.

## Plan from the master
# Q184 S3 plan — retire V1 text, defaults and paths

**Route:** `ROUTE: global tooling change | intent: authorized change (plan only) | route: lean ODD (owner default) | specialist: pm-odd → gentle-ai-worker, verifier gentle-ai-verify-lean | basis: WORKFLOW.md`
**RDD:** off, decided by `clone_local`. **Threat model (D41):** in scope = accidental breakage of the live V2 stack (derive, verifier, plugins, scripts), loss of the V2 rollback point, pin/anchor breakage, stale-checkout paths. Out of scope = hostile actors, compromised account, multi-user, symlink-alias edges. Risk: medium.

## Size cap → split

Measured authored estimate ≈ **370 lines**: S3a (scripts, config, tests, verify) ≈ 270, S3b (docs) ≈ 100. Both fit 400 but the two halves carry different review budgets (S3a is normative — verifier, scripts, tests; S3b is docs-only). **Recommendation: split into S3a and S3b**, one tracker `odd/tasks/q184-s3-v1-retirement.md`, task IDs `S3a-1..n` / `S3b-1..n`.

## S3a — scripts, config, tests, verifier (≈270)

| # | File | Change | Lines |
|---|---|---|---|
| 1 | `global-config/tui.json` | **Delete.** V2 reads `cli.json`; `derive` never carried `tui.json` (`COPY_FILES` excludes it) and `tests/test_derive_v2_config.py:236` already asserts its absence. | 11 |
| 2 | `scripts/plugin_pins.py` | `CONFIG_FILES = ("opencode.json",)` + docstring. Duplicate-pin refusal stays (now within one file). | 4 |
| 3 | `scripts/changeset.py` | `DEFAULT_ROOTS = ()` → no implicit target; every recorded invocation already passes `--allow-root`. Spec §2 updated. | 6 + 4 |
| 4 | `prune-opencode-plugin-cache.py` | `--config-dir` → V2 root, `--cache-dir` → V2 cache; `allowed_units` drops `secure-opencode.service` (fail-closed, not silently widened), launcher `start-secure-opencode-v2`, `plugins` key for both config files, `config_mtime`/error text. | 30 |
| 5 | `systemd/opencode-cache-prune.service` **and** `.path` | Both `workflow_optimisation` → `workflow_optimisation-main`. The brief names only the service, but a `.path` left on the old checkout never fires, so the pair must move together. Owner installs. | 6 |
| 6 | `verify/10-env.sh` | Drop `TUI_CONFIG_FILE` / `TUI_CONFIG_SOURCE`; add `RUNTIME_CONFIG_DIR="$V2_CONFIG_ROOT"`. | 5 |
| 7 | `verify/30-recover-config.sh` | `write_cache_prune_approval` takes `(approval, config_dir, verifier)` and hashes `<config_dir>/{opencode.json,cli.json}` under `plugins`. **Substantive fix:** today's approval binds V1 bytes, so it does not certify what the V2 server reads. | 26 |
| 8 | `verify-workflow.sh` header | Lines 19-28: drop the V1 TUI/mirror claims. Comment only; re-pin follows. | 12 |
| 9 | tests | ≈190 (detail below) | 190 |
| 10 | `docs/upgrades/opencode-v2-operations.md:179,:257` | Remove `tui.json` as a pin source. (Its `:237,:257,:292,:298-312` prose belongs to S3b.) | 4 |

**Recorded, not built (needs an owner decision):** the V2 cache layout is `npm/<spec>@<range>/<epoch>/node_modules/...`, not `packages/<pkg>@<ver>/`. So after #4 the plugin-prune pass will legitimately find nothing on V2 — today it *already* skips, because the running V2 unit is unrecognised and raises `SafetyRefusal`. The AFT-temp pass is what carries present value. Porting to the V2 layout is a separate unit; I recommend a queue item rather than smuggling it into a doc-cleanup slice.

**Observed at #4's neighbours:** `verify/50-section-0-recover.sh` is not in scope and needs no change (it already branches on `OC_MAJOR=2`).

### Tests (≈190), each absence check with a positive control

- `test_plugin_pins*` — pins live in `opencode.json` only; a name duplicated twice in that one file still refuses; **control:** a single entry still applies.
- `test_v2_config.py:67` — the "tui.json is not vacuous" assertion must move to an inline fixture; **control:** `blocked()` still flags a V1-only entry.
- `test_cli_config_mirror.py` — approval fixtures into a temp dir with `OPENCODE_CONFIG_FILE`/`CLI_CONFIG_FILE`; **control:** a dir without `cli.json` yields exactly one digest.
- `test_prune_aft_temp.py` / new prune tests — accepts `secure-opencode-v2.service`, notes a foreign cache dir; **control:** an unknown unit still refuses; V2 default asserted and the V1 literal asserted absent; **control:** the V2 literal is present.
- `test_changeset.py` — new: no `--allow-root` refuses `path_outside_allowed_roots`; **control:** the same set with a root applies.
- `test_verifier_v2_mode.py:480` — expected derivation list loses `global-config/tui.json`.
- `tests/use-grep-tool/use-grep-tool.test.ts` — `PLUGINS` → the V2 plugins dir. **Observed:** the V2 tree has no `use-grep-tool.ts` or `lib/use-grep-check.ts`, and the V2 `plugins` array has no `file://` entry, so this suite is **already red** on this host (the V1 tree is OS-denied). Rewriting the path surfaces the gap; it does not create it. Deploy-to-V2 or retire is the owner's call — see decisions.

## S3b — docs, no source (≈100)

- `CLAUDE.md` :33, :41, :53-59, :73, :100-102 — commands, V1 live-copy text, deployment sentence.
- `WORKFLOW.md` :26, :425, :436 (the V1-activation and V1-mirror clauses), and :164, :559.
  **Observed contradiction to resolve, not inherit:** WORKFLOW calls `gentle-ai-verify` `opencode-go/grok-4.7`, but `global-config/opencode.json:323,:346` sets `openai/gpt-6.2-sol`, and `tests/test_grok_seat_policy.py:133` asserts grok on that seat must be **rejected**. The text is wrong; the config is authoritative. (:164's "Haiku 5.5" label also disagrees with the live `claude-agent/haiku` id, which `test_verify_routine.py:60` pins — the id is the literal to state.)
- `docs/upgrades/opencode-v2-operations.md` :237, :257, :292, :298-312 — the rollback row still names the pre-S2 checkout; correct to `-main` per #213/#206.
- `docs/upgrades/gentle-ai-v4.md` :142-146, :275-276 — the three-service restart is a V1 runbook step.
- `docs/github-read-only-mcp.md` :13, :22 — verifier path → `-main`. **Keep** `~/.config/opencode/github-review.env`: the installed drop-in `changesets/opencode-v2-units/github-review.conf` points there, and `EnvironmentFile=` does not expand to the V2 XDG root. Moving it is a changeset, not a text edit.
- `global-config/skills/workflow-route/references/session-decisions.md:91` — restart line.
- `docs/PLAN.md` :35-42, :188-203 — **keep history**; add a dated `Q184 S3 (2026-12-03): V1 retired` parenthetical in the file's existing style, and flip "V1 kept as rollback" to past tense.
- One-line `V1 retired 28/11/26` banner on `docs/upgrades/opencode-v2-cutover.md`, `docs/HANDOFF-2026-10-02.md`, `docs/handoffs/2026-10-19-multi-agent-v2-workflow-config.md`. No rewriting of history.

## Verification (run inside the branch)

1. `python3 scripts/verifier_manifest.py update` **before any suite** — `test_verifier_split.py:100-102` and `test_health_check_v2_only.py:97` pin the entry and every module.
2. `python3 -m unittest discover -s tests` — the base is already red on this host (no `node`, no `sqlite3`, denied `/nonexistent` HOME). Compare **failure/error/skip ID sets** against a base run; never accept a green total as the only evidence, and never report this as all-green.
3. `HOME="$(mktemp -d)" bun test tests/routing-guard`.
4. `python3 scripts/verifier_manifest.py check` → rc 0.
5. Derive **dry run only**, no `--apply`: `--source global-config --sandbox-repo ~/agent-sandbox-integration --target ~/.local/share/opencode-v2/config/opencode`. Control: identical to the pre-change dry run (derive never emitted `tui.json`, so the diff must be empty).
6. After the WORKFLOW/skill edits: `python3 -m unittest tests.test_anchor_manifest -v` (39 anchors / 99 tokens) and `python3 -m json.tool global-config/opencode.json`.
7. `bun test tests/use-grep-tool` — expected red; must match the base pattern exactly.

