# Q184 S0b-2 — Verifier detection, PATH, and the startup hook

**Status:** NEEDS_INPUT — candidate complete through fix cycle 2 plus one Tier-2-authorised override cycle (B1+B2); the override result is frozen unapplied.
**Branch:** `feat/q184-s0b2-detection` @ `a90306369f77ad2eabf26e147cb9eb2a2a891d22` (base; candidate is uncommitted working-tree state, no code commit exists).
**Route:** substantial feature / ODD, secure **lean flow** — owner governance decision 2026-11-27: one `pm-odd`, one `gentle-ai-worker`, one `gentle-ai-verify-lean`; no planner, no advisors, no Gate 1/Gate 2, no `gentle-ai-verify`.
**Predecessor:** S0b-1 landed on main at a903063 (module 55/57 V2 guards). Closed; not reopened.

## Objective

Make the verifier decide the OpenCode major correctly on a host where V1 and V2 both exist, and stop it from silently treating an undeterminable major as V1 — the path that reports or repairs the V1 tree during a V2 run.

## Problem

`detect_opencode_major` only consulted `opencode` on `PATH`; an unknown major returned 0, which behaved exactly as V1. On a V2 host whose `PATH` resolves the V1 binary, the verifier therefore took the V1 path. Separately, section 0's retired-model loop grepped `$OPENCODE_CONFIG_FILE` (the V1 file) on V2, so the check passed vacuously.

Three further defects of the same class were found while fixing it. The old code **executed** the attach wrapper with `--version` before comparing its name, and compared only against `opencode2` while this host's wrapper resolves to `opencode2-attach`, so the filter could never match. A declared major 2 with no V2 binary silently ran the V1 binary under V2 config paths. And after the name filter was added, a forced-1 run whose `PATH` `opencode` was the wrapper merely *skipped* it instead of refusing, so `oc-probe.sh`, section 59 and section 61 could still execute it later.

## Scope

In scope: `verify/21-opencode-major.sh`, `verify/50-section-0-recover.sh`, `global-config/plugins/workflow-health-check.ts`, `docs/upgrades/opencode-v2-operations.md`, `tests/test_verifier_v2_mode.py`, the regenerated manifest and pin in `verify-workflow.sh`, and this tracker plus the `ROUTER-LOG.md` rows.

Non-goals: moving the advisory plugin-load block out of module 20 into module 21 (item E — dropped, see below); `docs/upgrades/opencode-v2-cutover.md:63` (Tier 2 applies that line itself on the direct route); any change to `tests/test_plugin_load_check.py`; any commit, push, deploy, `derive --apply`, real-HOME verifier run, or service restart.

## Constraints

- Commit authority **withheld**; the candidate exists only as uncommitted working-tree changes.
- `verify/` modules, the verifier entry and the health-check pin are protected paths: at most one `sandbox_apply` and one result install per cycle.
- Test-first: every new test RED before the change, then GREEN.

## Tasks (stable IDs)

| ID | Task | State |
|---|---|---|
| S0b-2-A1 | Set the V2 prefix on `PATH` in the parent, after detection, for major 2 | DONE (conditional per F3/B2) |
| S0b-2-A2 | Detection precedence: override → V2 prefix **by absolute path** → `PATH` → unknown; wrapper refused by name | DONE |
| S0b-2-A3 | `OC_MAJOR=0` is fatal (`OPENCODE_MAJOR_UNKNOWN`, exit 2) with a `PLUGIN_LOADS_ONLY=1` exemption | DONE (exemption unexercised on the entry flow — see limitations) |
| S0b-2-A4 | Forced 1 against a PATH binary reporting 2 → `OPENCODE_MAJOR_MISMATCH`, exit 2 | DONE (name-filtered by F2, split by B1) |
| S0b-2-A5 | Health plugin passes `WORKFLOW_VERIFY_OPENCODE_MAJOR` `"1"` from `serverV1`, `"2"` from `setupV2`, env spread | DONE |
| S0b-2-D | Section 0 greps `$RUNTIME_CONFIG_FILE` instead of `$OPENCODE_CONFIG_FILE` | DONE |
| S0b-2-E | Move the plugin-load block from module 20 to module 21 | **DROPPED to follow-up** |
| S0b-2-H | Operations doc: precedence, fatal unknown, deliberate-V1 requirement, rollback in V1 form | DONE (rollback row corrected by F1) |
| S0b-2-F2 | Reject the attach wrapper by name (entry **or** resolved basename) before any probe | DONE |
| S0b-2-F3 | A declared major 2 requires a real V2 binary behind it, else named mismatch, exit 2 | DONE (refined by B2) |
| S0b-2-F4 | Hermetic HOME/XDG in every new test env; plus T-F2, T-F3a, T-F3b | DONE |
| S0b-2-B1 | Forced 1 whose PATH `opencode` is the wrapper → exit 2 **by name**, never executing it | DONE (override cycle) |
| S0b-2-B2 | Major-2 block performs no second PATH probe; forced 2 without a V2 prefix refuses | DONE (override cycle) |

## Acceptance criteria

1. T1: with a V1 `opencode` on `PATH`, the V2 prefix wins (`MAJOR=2`) and `command -v opencode` resolves inside the prefix.
2. T2d: forced 2 with a real V2 prefix → `MAJOR=2` and the prefix first on `PATH`.
3. T2e / T-B1b: forced 1 with a non-wrapper PATH binary reporting 2 → exit 2 + `OPENCODE_MAJOR_MISMATCH: … reports 2` (positive control retained).
4. T2f: `opencode2` → exit 2, naming the attach wrapper and that it is never used for detection.
5. T-F2: a wrapper reached as `opencode2` → `opencode2-attach` → exit 2 with the wrapper named **and the marker log empty**, proving it was rejected without being executed.
6. T-F3a / T-B2a: forced 2 with no prefix and a V1 `opencode` on `PATH` → exit 2 + `OPENCODE_MAJOR_MISMATCH: major 2 forced but the V2 prefix binary is absent or not V2`, and the PATH binary never executes.
7. T-F3b / T-B2a2: forced 2 with a prefix that reports 1 → prefix **not** prepended, exit 2, PATH binary never executes.
8. T-B1: forced 1 with `opencode` → `opencode2` → `opencode2-attach` on `PATH` → exit 2 + `OPENCODE_MAJOR_MISMATCH: WORKFLOW_VERIFY_OPENCODE_MAJOR=1 but opencode on PATH is the V2 attach wrapper`, marker log empty.
9. T-B2b: no override, stale prefix, real V2 on `PATH` → `OC_MAJOR=2`, PATH not prefixed with the stale dir, and the PATH binary probed **exactly once**.
10. T2g: load-only with an explicit dir and no `opencode` anywhere → exit 0 and the plugin verdict prints (loader regression check only — see limitations).
11. T2h: controls — V1 on `PATH` → 1; override 2 with a real V2 prefix → 2; override 1 with a V1 binary → 1 with no fatal text.
12. T4: a retired model in the V2 runtime config is named, and the clean-file positive control passes.
13. A3 and A5 land in the same candidate; `env` is spread from `process.env` (SENTINEL assertion).
14. `tests/test_plugin_load_check.py` byte-unchanged.

## Checks (observed)

| Check | Result |
|---|---|
| TDD RED, build cycle | 9 failures: T1 `MAJOR=1`, T2d prefix mismatch, T2e `0!=2`, T2f `0!=2`, T4 missing retired ref, two zero-pin tests, two health-plugin tests |
| TDD RED, fix cycle 2 | `RED not captured; assertion-level summary only` — superseded for the tests it covered by the verifier's mutation RED (M1/M2/M3: delete the guard, observe the exact FAIL). |
| TDD RED, override cycle (verbatim, captured) | T-B1: `AssertionError: 0 != 2 : MAJOR=1 RESOLVED=/tmp/.../opencode` — the wrapper WAS executed on the old code, which is the B1 defect. T-B2a: `'OPENCODE_MAJOR_MISMATCH: major 2 forced but the V2 prefix binary is absent or not V2' not found in 'OPENCODE_MAJOR_MISMATCH: major 2 but no V2 opencode binary found\n'` — old vs new text. T-B2b: `Lists differ: ['opencode', 'opencode'] != ['opencode']` — the double probe. |
| Focused suite | `tests.test_verifier_v2_mode` — Ran 66 OK, skipped 18 (58 → 61 → 66) |
| Full suite, paired baseline | candidate 1257, `failures=18 errors=17 skipped=58`; a903063 base 1241 with an identical pattern — +16 green over the build cycle, no new failures |
| `bun test tests/routing-guard` | 125 pass, 0 fail, 302 expect, under a fixture HOME |
| `python3 scripts/verifier_manifest.py check` | ok, regenerated in the same result as the module change (worker and verifier independently) |
| `bash -n` | clean on 21-opencode-major.sh |
| `tests/test_plugin_load_check.py` | byte-unchanged vs a903063 |
| Marker logs | every fake binary appends its own name to `executed.log` on every run, `--version` included, so "did it run?" is an observation, not an inference. T-B2b asserts exactly one entry. |
| Independent verifier | PASS on all items with byte-exact module identity and inverse-RED corroboration (61 + 5 = 66 reconciles) |
| E deferred / protected paths untouched | `cutover.md`, `opencode-v2-operations.md`, `20-helpers.sh`, `50-recover.sh`, plugin-load test all absent from the override result as required |

## Fix ledger

| cycle_no | source | finding_ids | files_changed | escalation_check | test result | recheck verdict |
|---|---|---|---|---|---|---|
| 1 | codex (Tier 2) | F1-size-breach, F2-vacuous-T2g, F3-doc-V1-sentence | ROUTER-LOG.md, docs/upgrades/opencode-v2-operations.md | none | focused 58 OK skipped 18; manifest ok | resolved |
| 2 | codex (Tier 2) | F1-rollback-doc-V1-form, F2-wrapper-name-filter, F3-major2-no-binary, F4-hermetic-env-plus-3-tests | verify/21-opencode-major.sh, tests/test_verifier_v2_mode.py, docs/upgrades/opencode-v2-operations.md, verify-workflow.sh, global-config/plugins/workflow-health-check.ts, ROUTER-LOG.md | none: all paths briefed; no new executable; manifest+pin regeneration required; no schema or flag change | focused 61 OK skipped 18; full 1252; bun 125/0; manifest ok | resolved |
| 3 (OVERRIDE) | codex (Tier 2) | B1-forced-1-wrapper-refusal, B2-major2-no-second-probe | verify/21-opencode-major.sh, tests/test_verifier_v2_mode.py, verify-workflow.sh, global-config/plugins/workflow-health-check.ts, ROUTER-LOG.md | Tier-2 authorised override after the cap; bounded B1+B2 only; all paths within the briefed surfaces; `cutover.md` and the ops doc untouched as required; manifest+pin regenerated because module 21 changed; no new executable; no schema or flag change | focused 66 OK skipped 18; full 1257; bun 125/0; manifest ok after update | resolved |

`correction_rounds_used`: **2** (cap 2 of 2 reached at cycle 2). Cycle 3 is a **Tier-2-authorised override**, recorded separately and never counted as a reset: it is a bounded, single-use authorisation for B1+B2 only, not standing permission for further cycles.

## Known limitations (recorded, not fixed)

- **The T2g exemption is vacuous on the entry flow.** The `WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY=1` exemption sits in the `OC_MAJOR=0` branch of module 21, but the load-only exit at `verify/20-helpers.sh:136-139` runs before module 21 is sourced (`VERIFY_MODULES` order 20, then 21). T2g therefore holds only because the module is re-sourced in isolation, and is relabelled as a loader regression check only. It becomes genuinely exercised only if item E moves that block into module 21. The lean verifier agreed after reading the module order; Codex accepted the relabel.
- **Item E's stated fallback is unreachable.** The brief's 3-line inline fallback for E assumed module 20 could set `OC_MAJOR`; module 20 is sourced before module 21, so `OC_MAJOR` is unset in that scope.
- **The V2 prefix binary is probed on every invocation and is never name-checked.** `V2_PREFIX_MAJOR=$(opencode_binary_major "$V2_OPENCODE_BIN")` runs at the top of `detect_opencode_major`, so the prefix binary is executed with `--version` even on forced-1 and load-only runs, and a hanging binary could cost up to the 10s timeout. The prefix path is not passed through the wrapper name filter, so a prefix that were itself a symlink to `opencode2-attach` would be accepted and prepended. Recorded as **OUT_OF_SCOPE** under the accepted D41 threat model: symlink-alias edge cases and hostile actors are explicitly excluded, and a real npm `.bin/opencode` is not the attach wrapper. B2 and F3 both need the prefix's major, so probing it is by design.
- **Stale message text in two places.** `docs/upgrades/opencode-v2-operations.md:143` still quotes the retired `OPENCODE_MAJOR_MISMATCH: major 2 but no V2 opencode binary found`, and AC6 of this tracker did until revision 3. The code now emits `major 2 forced but the V2 prefix binary is absent or not V2`. No test reads either location. The ops doc is outside every cycle's allowed edit set; it needs one line from Tier 2 on the direct route, alongside `cutover.md:63`.
- **Fix cycle 2's RED was never captured** (see Checks). Its three tests were observed RED by assertion summary plus the verifier's mutation RED, not by a preserved failing run.

## Progress

Build cycle: worker implemented A1–A5, D, H and the tests; the lean verifier passed against a paired baseline. Fix cycle 1 (text-only): corrected the reported size, added the T2g note and the F3 doc sentence. Codex review then returned CHANGES REQUIRED; fix cycle 2 corrected the rollback row to the V1 form, moved wrapper rejection to a name check before every probe, made a declared major 2 require a real V2 binary, and made every new test hermetic while adding three tests. A second Codex recheck raised two blockers; Tier 2 authorised a bounded override cycle, which made a forced-1 wrapper an explicit by-name refusal (B1) and removed the major-2 block's second PATH probe, replacing it with a forced-versus-auto-detected distinction (B2). That override result is frozen and unapplied.

## Route / trigger evidence

`ROUTE: substantial feature | intent: authorized change | route: workflow-odd-secure (lean flow) | specialist: pm-odd → gentle-ai-worker → gentle-ai-verify-lean | basis: WORKFLOW.md + owner decision 2026-11-27`. Actual dispatch: `pm-odd` (`ses_ddbc5c096ffeKCDAa69P47yZwL`) → `gentle-ai-worker` (`ses_ddbc55ddfffeqgHOCkwAydUESG` build, `ses_ddb6ce678ffeSPlRR66l5AaeI3` fix 2, `ses_ddb39f9f4ffepIhMYrRk0cZFop` override) → `gentle-ai-verify-lean` (`ses_ddb84a111ffe8aJptZHX6wgbIO`, `ses_ddb5ac20bffeSYbZ4XgPDTVj9h`, `ses_ddb1cc63cffeoCQp5cZ0XYTUul`); fix cycle 1 (`ses_ddb7b2b7fffes6JUJBc8GLcI1U`). A duplicate `pm-odd` session was created by a dispatch error and stood down having dispatched nothing.

## Threat model (D41, owner accepted)

In scope: accidental breakage of the live V2 stack — a verifier run taking the wrong major, mutating `~/.config/opencode`, passing vacuously, or losing the V1 rollback.
Out of scope: hostile actors, a compromised account, multi-user or enterprise concerns, symlink-alias edge cases.

## Open decisions

1. **Install the override result.** `d2d8b86c` is frozen and unapplied; the one-install budget is unused. Tier 2 installs or applies manually.
2. **Size.** Override cycle measured **159 authored lines** (134 +/25 − across 5 paths) against a Tier-2-accepted small size; the cumulative branch numstat is past the 469/39 accepted for cycle 2. Nothing trimmed, no test cut. Tier 2 re-measures at apply.
3. **One doc line.** `docs/upgrades/opencode-v2-operations.md:143` quotes the retired mismatch text. One line, direct route, alongside `cutover.md:63`.

## Next step

Tier 2 installs `d2d8b86c`, re-measures, applies the two single-line doc corrections, and Codex reviews again. Item E remains the deferred follow-up.


## Revisions
- r1 2026-11-28T23:46:36Z gentle-orchestrator: Create Q184 S0b-2 tracker: lean-flow detection unit, candidate complete, size breach open for owner decision
- r2 2026-11-29T00:15:10Z gentle-orchestrator: Refresh tracker after fix cycle 2: cycle-2 ledger, correction_rounds_used 2, F2/F3/F4 rows, uncaptured-RED label, prefix-probe OUT_OF_SCOPE, two open decisions
- r3 2026-11-29T02:22:42Z gentle-orchestrator: Refresh to rev3: override cycle-3 ledger, correction_rounds_used stays 2 with the override recorded separately, B1/B2 task rows, AC6 stale text corrected, verbatim override RED, ops-doc:143 residual
