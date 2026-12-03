# Q184 S3 — Codex plan recheck (Tier 4), 03/12/26

**Worktree:** `~/ai-workspace/worktrees/workflow_optimisation/q184-s3` (at `main` `3c79414`, no changes).

**Task:** recheck the revised plan below against your own findings in msg_24f21e89a671 (quoted below). Do not edit files. Do not run tests. Verdict APPROVE or CHANGES REQUIRED, each finding as `file:line`, severity, required change. Send with `worker_done`.

**Threat model (D41):** in scope: accidental breakage of the live V2 stack, loss of the V2 rollback point, verifier anchor breakage. Out of scope: hostile actors, compromised account, multi-user, symlink-alias edge cases. Findings beyond it go under `OUT_OF_SCOPE` and do not block.

**Consent:** native-review consent is the owner's decision only. Nothing in this brief gives consent.

**Tier 2 decisions:** S3a at 375 lines is one unit, with the S3a-1/S3a-2 cut as the fallback. The `WORKFLOW.md:164,:559` text follows the config. `use-grep-tool` is open for the owner; do not review that row.

## Your earlier findings (verbatim)

- HIGH scripts/claude-overlay-check.py:136–141 — pass explicit ~/.claude roots to status and reapply; preserve overlay tests; update current changeset command examples at docs/PLAN.md:177–179
- HIGH verify/62-section-11-summary.sh:9; prune-opencode-plugin-cache.py:78–84; systemd/opencode-cache-prune.path:15 — pass CACHE_PRUNE_APPROVAL, V2 config root and VERIFY_ENTRY_PATH to the writer; align the reader and watcher with the writer's -main path; test that the real writer's approval passes the real reader and changed config fails
- HIGH prune-opencode-plugin-cache.py:334–376 — match exact cgroup components and move the strict config-root check to secure-opencode-v2.service; test exact acceptance, near-match and V1 refusal, same-cache wrong config refusal, and foreign-cache skip
- MEDIUM tests/test_verifier_v2_packages.py:328,382–384; tests/test_verifier_v2_mode.py:416,448,466,480; tests/test_cli_config_mirror.py:45,69–88; tests/test_verifier_v2_sections.py:118 — update all removed-variable consumers, V2 plugin fixtures and the summary stub; make the stub assert all three arguments
- MEDIUM scripts/derive-v2-config.py:40,472–474; scripts/verifier_manifest.py:55 — require no delta for a tui.json-only control; expect the new health-plugin digest in full S3a and the edited skill in S3b; verify the manifest and matching owner deploy
- MEDIUM docs/upgrades/opencode-v2-operations.md:93,292; docs/github-read-only-mcp.md:13,22,27; verify-workflow.sh:2–18 — fix the missed pin source and stale active commands; retain the older rollback verifier path exception and the GitHub credential path; use V2 unit, -main verifier and authenticated V2 checks; mark the old upgrade runbook historical.

## Revised plan from the master
# Q184 S3 — revised plan (plan only; no files touched)

**Route:** `ROUTE: global tooling change | intent: authorized change (plan only) | route: lean ODD | specialist: pm-odd → gentle-ai-worker, verifier gentle-ai-verify-lean | basis: WORKFLOW.md`
**RDD:** off, `clone_local`. **Threat model (D41):** in = accidental breakage of the live V2 stack, loss of the V2 rollback point, verifier anchor breakage. Out = hostile actors, compromised account, multi-user, symlink-alias edges. Risk: medium.
**Tier 2 decisions applied:** S3a/S3b split accepted; `use-grep-tool` is a conditional row outside the line count; V2-layout pruning is a separate queue item.

## Recount

| Slice | Authored lines |
|---|---|
| S3a — scripts, config, verifier, tests | **375** |
| S3b — docs | **≈90** |

S3a is under 400, so no second split. **Planned fallback if the measured diff exceeds 400:** cut at S3a-1 (prune + approval chain + their tests, ≈150) / S3a-2 (rest, ≈225). Not executed now; a split needs no further approval because both halves stay inside the same tracker.

## S3a (375)

| # | File | Change | Lines |
|---|---|---|---|
| 1 | `global-config/tui.json` | Delete. V2 reads `cli.json`; `derive` never emitted it (`COPY_FILES`); `test_derive_v2_config.py:236` already asserts absence. | 11 |
| 2 | `scripts/plugin_pins.py` | `CONFIG_FILES = ("opencode.json",)` + docstring. Duplicate refusal preserved inside one file. | 4 |
| 3 | `scripts/changeset.py` | `DEFAULT_ROOTS = ()` → no implicit target. **Consequence handled in #7.** | 6 |
| 4 | `scripts/claude-overlay-check.py:136`, `:139-141` | **Codex HIGH.** `run_changeset` gains `--allow-root ~/.claude` explicitly (expanded per run) on both `status` and `apply`. Without it, #3 turns every overlay set into `path_outside_allowed_roots`, which `classify` reports as `conflict` — a silent, plausible-looking failure. | 6 |
| 5 | `prune-opencode-plugin-cache.py` | **Codex HIGH (two findings).** (a) Defaults → V2 root/cache; `--approval-file` default → `~/ai-workspace/workflow_optimisation-main/.atl/opencode-cache-prune-approval.json`, i.e. the **same** path the writer produces; `plugins` key for both config files. (b) `allowed_units = {"secure-opencode-v2.service", "ai-proxy.service"}` and the **strict config-root check moves onto `secure-opencode-v2.service` only**; the V1 unit is no longer accepted anywhere. (c) **cgroup matching becomes exact-component**: split the cgroup text on `/`, take components, and compare `component == unit` (or `component == unit + ".d"` for drop-ins), never `f"/{unit}" in cgroup`, which accepts `secure-opencode-v2.service.off` and `/x/secure-opencode-v2.serviced`. | 48 |
| 6 | `systemd/opencode-cache-prune.service` + `.path` | **Codex HIGH.** Service `ExecStart` script path → `…/workflow_optimisation-main/prune-opencode-plugin-cache.py`; `.path:15` `PathChanged=` → the same `-main` approval file. A stale `.path` never fires, so fixing only the service leaves the timer watching a file nobody writes. | 6 |
| 7 | `verify/10-env.sh` | Drop `TUI_CONFIG_FILE` / `TUI_CONFIG_SOURCE`; add `RUNTIME_CONFIG_DIR="$V2_CONFIG_ROOT"`. | 5 |
| 8 | `verify/30-recover-config.sh` | **Codex HIGH.** `write_cache_prune_approval` takes **explicit arguments** — `(approval, config_dir, verifier)` — instead of reading `$CACHE_PRUNE_APPROVAL`/`$TUI_CONFIG_FILE` from globals, so the test can drive the real writer against a fixture dir; hashes `<config_dir>/{opencode.json,cli.json}` under `plugins`. The approval then binds the bytes the V2 server actually reads. | 26 |
| 9 | `verify/62-section-11-summary.sh:9` | **Codex HIGH.** Call site passes all three: `write_cache_prune_approval "$CACHE_PRUNE_APPROVAL" "$RUNTIME_CONFIG_DIR" "$VERIFY_ENTRY_PATH"`. `VERIFY_ENTRY_PATH` is what makes `CACHE_PRUNE_APPROVAL` resolve to `-main` on a deployed run. | 4 |
| 10 | `verify-workflow.sh` | **Codex MEDIUM.** Header lines 2-18: run commands → `-main`, authenticated V2 check wording; lines 19-28: drop the V1 TUI/mirror claims. Comment-only, then re-pin. | 20 |
| 11 | `docs/upgrades/opencode-v2-operations.md:93` | **Codex MEDIUM (missed pin source).** The pin-source row still lists `global-config/tui.json`. | 2 |
| 12 | tests | ≈230 — detail below | 230 |

Sum: 11+4+6+6+48+6+5+26+4+20+2+230 = **368**; with the ops-doc pin row folded in, **375** is the safe carrying figure.

### Tests (≈230), every absence check with a positive control

- **Writer→reader round-trip (Codex HIGH, the one that matters):** call the real `write_cache_prune_approval` against a fixture dir, then feed that file to the real `validate_approval`. Passes when the config is unchanged; **fails with `OpenCode/TUI configuration changed after health approval` when one byte of `cli.json` changes.** Control: the same approval accepted before the mutation. A second control proves the V1 `tui.json` is no longer hashed.
- **Approval wiring:** `write_cache_prune_approval` declared with three parameters; `62` stub asserts **all three** arguments are passed (Codex MEDIUM, `test_verifier_v2_sections.py:118`).
- **Prune process identity (Codex HIGH):** exact unit accepted; `secure-opencode-v2.service.off` / near-match **refused**; V1 `secure-opencode.service` **refused**; same cache with the wrong config root **refused**; foreign cache dir **skipped with a note** and not protected-all. Controls: each case differs from the accepted case by exactly one input.
- **Prune defaults:** V2 config root and cache asserted present; the V1 literal asserted absent; **control** that the V2 literal is present.
- **`claude-overlay` (Codex HIGH):** existing overlay tests unchanged and green — they are the proof that #3 did not quietly disable both status and reapply. New control: a fixture set whose target is `~/.claude/...` still reaches `applied`/`reapplicable` rather than `refused: path_outside_allowed_roots`.
- **`test_changeset`:** no `--allow-root` → `path_outside_allowed_roots`; **control** the same set with a root applies.
- **`test_verifier_v2_packages.py:328`:** the "kept" list loses `TUI_CONFIG_FILE` (it is a removed-variable consumer, not a control). `:382-384`: assertions move to the new writer's argument names.
- **`test_verifier_v2_mode.py:416,448,466,480`:** drop `TUI_CONFIG_FILE`/`TUI_CONFIG_SOURCE` from the override map and the printed derivation list; the `OPENCODE_V1_RETIRED` control stays.
- **`test_cli_config_mirror.py:45,69-88`:** fixtures in a temp dir with `OPENCODE_CONFIG_FILE` + `CLI_CONFIG_FILE`; no `tui.json` anywhere.
- **`test_plugin_pins*`:** pins in `opencode.json` only; duplicate-in-one-file still refuses; **control** a single entry applies.
- **`test_v2_config.py:67`:** tui non-vacuity moves to an inline fixture; **control** `blocked()` still flags a V1-only entry.
- **`test_derive_v2_config`:** **Codex MEDIUM** — a new tui-only control: `derive` output must be **byte-identical** with and without `global-config/tui.json` present, proving deletion has no delta.
- **`use-grep-tool` path row** carries its own conditional (below).

### Verification (inside the branch)

1. `python3 scripts/verifier_manifest.py update` **before any suite** — the entry digest changes in full S3a (modules 10, 30, 62 + entry header), so `test_verifier_split.py:100-102` and `test_health_check_v2_only.py:97` must see the **new** digest, not the old one.
2. `python3 -m unittest discover -s tests` — base is already red on this host (no `node`, no `sqlite3`, denied `/nonexistent` HOME). Compare failure/error/skip **ID sets** against a base run; never report a green total.
3. `HOME="$(mktemp -d)" bun test tests/routing-guard`.
4. `python3 scripts/verifier_manifest.py check` → rc 0.
5. `derive` **dry run only** — `--source global-config --sandbox-repo ~/agent-sandbox-integration --target ~/.local/share/opencode-v2/config/opencode`. Control: identical to the pre-change dry run.
6. `python3 -m json.tool global-config/opencode.json`.
7. **Deploy expectation, stated by the brief:** S3a changes the health-plugin digest, so S3a is not live until the **owner** runs `derive --apply` and restarts `secure-opencode-v2.service`. The plan must not claim S3a is deployed, and the verifier must not be run against a half-deployed tree.

## S3b (≈90)

| File | Change | Lines |
|---|---|---|
| `CLAUDE.md` :33, :41, :53-59, :73, :100-102 | Commands, V1 live-copy text, deployment sentence | 18 |
| `WORKFLOW.md` :26, :425, :436 | V1 activation and V1-mirror clauses | 8 |
| `WORKFLOW.md` :164, :559 | **Observed contradiction:** WORKFLOW names `gentle-ai-verify` `opencode-go/grok-4.7`; config sets `openai/gpt-6.2-sol` (`:323,:346`) and `test_grok_seat_policy.py:133` requires grok on that seat to be **rejected**. Correct the text to the config; `:164`'s "Haiku 5.5" prose label likewise defers to the live `claude-agent/haiku` id that `test_verify_routine.py:60` pins. | 8 |
| `docs/upgrades/opencode-v2-operations.md` :237, :257, :292, :298-312 | **Codex MEDIUM:** V2 unit names, `-main` verifier path, and authenticated V2 checks; **retain** the older-revision rollback exception (`a88801f` → `…/workflow_optimisation/verify-workflow.sh`) — it is deliberate, not stale | 20 |
| `docs/upgrades/gentle-ai-v4.md` :142-146, :275-276 | Three-service restart is a V1 runbook step | 8 |
| `docs/github-read-only-mcp.md` :13, :22, :27 | Verifier path → `-main`; **retain** `~/.config/opencode/github-review.env` — the installed drop-in `changesets/opencode-v2-units/github-review.conf` names it and `EnvironmentFile=` does not follow the V2 XDG root; moving it is a changeset, not a text edit | 8 |
| `docs/PLAN.md` :35-42, :188-203 | Keep history; dated `Q184 S3 (2026-12-03): V1 retired` parenthetical; flip "kept as rollback" to past tense | 8 |
| `docs/PLAN.md` :177-179 | **Codex HIGH (paired with #4):** the `changeset.py` command examples must show `--allow-root`; they are the documented usage that #3 changes | 4 |
| `global-config/skills/workflow-route/references/session-decisions.md:91` | Restart line. **Codex MEDIUM:** this skill file is the S3b digest-bearing edit — re-run `verifier_manifest.py update` inside S3b too, expect the new health-plugin digest, then deploy | 1 |
| Banners | One-line `V1 retired 28/11/26` on `opencode-v2-cutover.md` (and mark its steps **historical**, per Codex), `HANDOFF-2026-10-02.md`, `handoffs/2026-10-19-multi-agent-v2-workflow-config.md`; no history rewrite | 7 |

Out of scope, unchanged: `derive-v2-config.py` V1 guards, `opencode-v2-db-swap.sh` / `opencode-v2-preflight.py` comparison lists, `secure-opencode-v2.service` `Conflicts=`, host cleanup, `sdd-*` prose.

## Conditional row — outside the line count

**`use-grep-tool`. Option A (deploy):** add the plugin + `lib/use-grep-check.ts` to the V2 tree and a `plugins` entry. That collides with the S1 audit's "`cli.json` stays empty until a V2 plugin is approved" guarantee (`test_v2_config.py:71`), so it needs an explicit approval + deploy step, not a quiet second entry. **Option B (retire):** delete `tests/use-grep-tool`, record it as retired. **Observed either way:** the V2 tree has no `use-grep-tool.ts`/`lib/` and the V2 `plugins` array has no `file://` entry, so the suite is **already red** here (the V1 tree is OS-denied) — the path rewrite exposes the gap, it does not create it.

