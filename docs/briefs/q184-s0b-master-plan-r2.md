## Q184 S0b — plan **rev 2** (Codex CHANGES REQUIRED, msg_1b6d38675f17)

Every finding is answered below with the mechanism that closes it. **No code written.** Re-measured size changes the shape: this is now **two units**, ordered so V2 is never left writable-into-V1.

### Threat model (unchanged)
IN SCOPE: a verifier V2 run that mutates `~/.config/opencode`, takes the V1 path by mistake, or passes vacuously; loss of a working V1 rollback. OUT OF SCOPE: hostile actors, compromised account, multi-user, symlink-alias edges.

---

### A. Detection and PATH (answers findings 1, 2, 3, 5) — S0b-2

**A1. PATH must be set in the parent, not inside the substitution.** `21:25` is `OC_MAJOR=$(detect_opencode_major)`, so anything the function exports dies with the subshell. The detector therefore stays pure (it only prints the major), and the module does the PATH work at top level, after the assignment:

- `OC_MAJOR == 2` **and** `-x "$V2_BASE_DIR/prefix/node_modules/.bin/opencode"` → `PATH="$V2_BASE_DIR/prefix/node_modules/.bin:$PATH"; export PATH`.
- No `OC_MAJOR_BIN_DIR` hand-off through the substitution; the condition is recomputed in the parent, so a forced-2 run **also** gets the prefix first and `oc-probe.sh` (`:15-24`), `59` and `61` all resolve V2. That closes finding 2.

**A2. Detection precedence**, in the function:
1. `WORKFLOW_VERIFY_OPENCODE_MAJOR` ∈ {1,2} → return it.
2. V2 prefix binary reports 2 → `2`.
3. `command -v opencode` reports 1 → `1`; reports 2 → `2`, **unless** the resolved path's basename is `opencode2` → `0` (the attach wrapper; brief CONTEXT 35-38 says never use it for detection). This is the reconciliation finding 5 asked for.
4. Otherwise → `0`.

**A3. Exit codes.** At module level: `OC_MAJOR=0` → `exit 2` with `OPENCODE_MAJOR_UNKNOWN: <v2 bin path> and opencode on PATH reported no supported major; set WORKFLOW_VERIFY_OPENCODE_MAJOR=1 or 2`. **Exemption:** `WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY=1` skips the fatal exit, because that mode probes no runtime and mutates nothing — this preserves `tests/test_plugin_load_check.py:14-22` (explicit-dir load-only, no `opencode`) without touching it.

**A4. Forced V1 must resolve a V1 binary (finding 3).** When the override is 1, verify the resolved `opencode --version` reports 1; if it reports 2 → `exit 2` with `OPENCODE_MAJOR_MISMATCH: WORKFLOW_VERIFY_OPENCODE_MAJOR=1 but opencode on PATH reports 2`. A "V1 run" can no longer probe the V2 binary.

**A5. Startup hook selects V1 explicitly (finding 3, second half).** `global-config/plugins/workflow-health-check.ts` currently launches `bash verify-workflow.sh` with `env: process.env` (`:135-139`), so with the V2 prefix installed a V1 startup silently switches to V2. Fix: `startHealthCheckOnce(major)` → `runHealthCheck(major)` → `env: { ...process.env, WORKFLOW_VERIFY_OPENCODE_MAJOR: major }`; `serverV1()` (`:281-282`) passes `"1"` and the V2 entry (`setupV2`) passes `"2"`. Auto-detection then only runs for manual invocations, which is exactly the case the brief cares about.

---

### B. 57 — guard the whole legacy surface (answers blocking findings 6 and 7) — S0b-1

Three column-0 guards, **no re-indentation** of the bodies (deliberate: keeps the reviewed diff small and every existing line byte-identical):

| Guard | Lines | On V2 |
|---|---|---|
| G1 | `57:74-160` | skip: source-pin check stays (majors-agnostic, `:51-72`), but the deployed mirror `cmp`/`cp` repairs (`:75,79,93,97,129,147,151`) and the **fatal factory probe** (`:158`) do not run. Redundant anyway: `derive`'s `sync` and section 0 (`50:7-19`) already own byte-identity of the V2 plugin tree. |
| G2 | `57:164-212` | skip: obsolete-tiering probe (`:164`) and the V1 auto-update lock (`:175-212`, incl. the `rm` at `:206`) never read or fail on V1 state. |
| G3 | `57:220-358` | skip: the secure-runtime witness (`:220-358`) certifies `secure-opencode.service` with mixed V1/V2 paths; on V2 that is `scripts/opencode-v2-preflight.py --stack`'s job. |

**Kept on V2:** `SELF_SHA` (`:39-46`) and the `CAN_RUNTIME_PROBE` block (`:361-375`) — the deployed recursion guard **and** digest pin, fed by `HEALTH_PLUGIN_DEPLOYED`, which 21 re-points to `$V2_CONFIG_ROOT/plugins/workflow-health-check.ts`. No V1 write or V1 read survives on V2.

**Documented consequence:** `verifier_manifest.py update` changes the entry digest → the health plugin pin → the derived copy. The owner must run `derive --apply` after re-pin, then restart; section 0's `V2_CONFIG_ROOT_DRIFT` is that signal. Written into the runbook, not papered over.

### C. 55 (answers blocking finding 8) — S0b-1
`55:70`'s retired-SDD-command scan is V1-state only; on V2 it becomes a single `echo "   info: retired SDD command scan skipped on V2; derive carries no commands/"` — **never `skip()`**, because `62:25-41` turns any entry in `SKIPPED_MESSAGES` into `VERIFICATION_INCOMPLETE` + exit 3. A healthy V2 run already reports incomplete via `59:173`; this unit must not add a second reason.

### D. 50 (answers finding 9) — S0b-2
`:185` `$OPENCODE_CONFIG_FILE` → `$RUNTIME_CONFIG_FILE` (identical on V1 at `10:45`, the V2 config on V2). Test isolates the grep block only and asserts the specific `RETIRED_MUSE_OR_DEEPSEEK_MODEL_REFERENCE: <v2 path>` marker.

### E. 20 block move — S0b-2
`20:128-139` moves whole to the end of 21 (detection first, still pre-mirror, `PLUGIN_LOADS_ONLY` early exit preserved), so the advisory load check can read the V2 plugin dir on V2. If Codex rejects the move, the fallback is a 3-line inline V2-prefix probe at `20:134`.

---

### F. Deterministic tests (answers finding 9 in full)

Every test sets fixture `HOME`, `WORKFLOW_VERIFY_*` config paths, `WORKFLOW_VERIFY_V2_BASE_DIR` and `PATH`; none reads the real HOME.

**S0b-2 — `tests/test_verifier_v2_mode.py`**
| Test | RED on `8cd9a8b` |
|---|---|
| T1 V2 prefix wins with a V1 `opencode` on PATH: `MAJOR=2` **and** `command -v opencode` resolves inside the fixture prefix in the *parent* shell | baseline `MAJOR=1`, PATH untouched |
| T2 neither reported → rc 2 + `OPENCODE_MAJOR_UNKNOWN` | baseline rc 0, `MAJOR=0` |
| T2b update exactly the two tests that pin zero (`:66-70`); leave `ProbeWrapper.test_unknown_major_behaves_as_v1` (`:215-216`) untouched, so `oc-probe.sh`'s `0` handling stays pinned | contract change |
| T2c `detect()` helper fixed: read rc/stderr when stdout is empty (today `splitlines()[-1]` raises `IndexError`) | harness defect blocking T2 |
| T2d forced-2 with a V2 prefix → `MAJOR=2` and the prefix is first on PATH | baseline leaves V1 first |
| T2e forced-1 with a PATH `opencode` reporting 2 → rc 2 + `OPENCODE_MAJOR_MISMATCH` | baseline silently returns 1 |
| T2f PATH `opencode` named `opencode2` reporting 2 → rc 2 + attach-wrapper message | baseline returns 2 |
| T2g load-only with an explicit dir, no `opencode` anywhere → rc 0 and the plugin verdict prints | new prerequisite must not break it |
| T2h V1 on PATH → 1; override 2 → 2 (controls, green before and after) | controls |

**S0b-1 — `tests/test_verifier_v2_sections.py`**
| Test | RED on `8cd9a8b` |
|---|---|
| T3 extract `57` from `SELF_PATH=` through the witness block, seed fixture paths and a **matching synthetic digest** (`SELF_SHA` = fixture source's own `VERIFY_SCRIPT_SHA256`, deployed file differing) → on V2 the fixture V1 tree is byte-identical and `plugins/lib` absent | baseline copies health/routing/astra + lib into it |
| T3b same fixture on V1 → the deployed files are rewritten and lib is created (positive control proving the harness can observe writes) | control |
| T3c on V2, `SKIPPED_MESSAGES` stays empty from these guards and `SECURE_OPENCODE_SERVICE` is never queried (stub records calls) | baseline calls `systemctl` and fails on V1 state |
| T4 isolate `50:183-190`, fixture V2 runtime config carries the retired model, V1 file clean → `fail` names the **V2** path | baseline greps the V1 file and passes |
| T5 isolate `55:60-78` on V2 → an `info:` line, and `SKIPPED_MESSAGES` gains **nothing** | baseline reads `$COMMANDS_DIR` and (if it skips) adds an entry |

`bash -n` on every touched module runs in the existing `test_verifier_split.py`; manifest/pin stay `ok` via `verifier_manifest.py update`.

---

### G. Re-measured size, and the split (answers the last two findings)

Rev 1's 267 was wrong: it omitted the 57 witness/tiering guards, the 55 summary interaction, the health-plugin selection, forced-V1 checking and wrap-per detection. **Re-measured at 337 authored lines** (adds+dels, manifest/pin excluded) — over the 300 cap, so it splits. I adopt Tier 2's split rather than my own, because prefix-first plus plugin re-pointing landing before the 57 guards would leave a window where a V2 run writes into V1.

**S0b-1 — guard the V2 legacy surface, detection UNCHANGED (≈105)**
| File | adds | dels | total |
|---|---|---|---|
| `verify/57-section-6-plugin-mirrors.sh` | 14 | 1 | 15 |
| `verify/55-section-3-skills.sh` | 4 | 1 | 5 |
| `tests/test_verifier_v2_sections.py` | 78 | 2 | 80 |
| `verify-workflow.sh` manifest + health pin | regenerated | — | excluded |

Detection untouched ⇒ V2 is only reachable today through the explicit override, so the guards are inert on the default host and safe the moment they land.

**S0b-2 — detection, PATH, startup hook, block move, grep, doc (≈232)**
| File | adds | dels | total |
|---|---|---|---|
| `verify/21-opencode-major.sh` | 78 | 14 | 92 |
| `verify/20-helpers.sh` | 0 | 12 | 12 |
| `verify/50-section-0-recover.sh` | 1 | 1 | 2 |
| `global-config/plugins/workflow-health-check.ts` | 10 | 4 | 14 |
| `docs/upgrades/opencode-v2-operations.md` | 10 | 4 | 14 |
| `tests/test_verifier_v2_mode.py` | 88 | 10 | 98 |
| `verify-workflow.sh` manifest + health pin | regenerated | — | excluded |

Forecast method: counted from the exact hunk shapes (function bodies, guard lines, per-test line counts), not by analogy. Each unit re-runs `git diff --numstat` against `8cd9a8b` at its first compiling draft and reports the measured value before continuing; a projection above 300 in S0b-2 drops the 20-block move to a follow-up rather than reordering anything.

### H. Rollback doc (S0b-2)
`docs/upgrades/opencode-v2-operations.md:137-141` — detection probes the V2 prefix first and puts it on `PATH`; unknown now exits 2 with `OPENCODE_MAJOR_UNKNOWN` instead of repairing V1; a deliberate V1 run needs `WORKFLOW_VERIFY_OPENCODE_MAJOR=1` **and** a V1 binary on `PATH`. Add to the Rollback section, plus the post-re-pin `derive --apply` + restart note from §B.

---

**Rev 2 on screen. Nothing written. STOP — awaiting "plan approved" (and whether you want S0b-1 dispatched first, as the plan assumes).**