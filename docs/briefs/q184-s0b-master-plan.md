## Q184 S0b — plan (no code written; awaiting "plan approved")

**Baseline re-checked at `8cd9a8b`.** Three line refs in the brief were slightly off and one is structurally impossible as written; both are called out below.

### Threat model (restated)
IN SCOPE: accidental breakage of the live V2 stack — a verifier V2 run that **mutates** `~/.config/opencode`, **takes the V1 path** by mistake, or **passes vacuously** — and loss of a working V1 rollback. OUT OF SCOPE: hostile actors, compromised account, multi-user/enterprise, symlink-alias edge cases.

### 1. Detection order and exit code (`verify/21-opencode-major.sh:5-24`)

New `detect_opencode_major`, in this exact precedence:

1. `WORKFLOW_VERIFY_OPENCODE_MAJOR` ∈ {1,2} → return it. Unchanged, wins over everything (fixtures, and now the documented V1 switch).
2. `$V2_BASE_DIR/prefix/node_modules/.bin/opencode --version` (same 10s `timeout` wrapper, stdin closed) reports major 2 → **major 2**, remember the directory in `OC_MAJOR_BIN_DIR`.
3. `opencode` on PATH (`command -v`) reports major 1 **or 2** → return it (step 2 already covered the V2-prefix case; a PATH-resolved 2 needs no PATH change).
4. Neither → return `0`, and the module-level call turns that into **`exit 2`** with `OPENCODE_MAJOR_UNKNOWN: <v2 bin path> and opencode on PATH reported no supported major; set WORKFLOW_VERIFY_OPENCODE_MAJOR=1 or 2`.

Then, only when step 2 fired: `PATH="$OC_MAJOR_BIN_DIR:$PATH"; export PATH`, so `checkers/oc-probe.sh`, `59` and `61` all resolve the V2 binary.

Unknown is never V1 any more — this is the behavioural change that makes a bare `bash verify-workflow.sh` safe on this host today.

**Structural point the brief missed.** `10-env.sh:84-89` derives `HEALTH_PLUGIN_DEPLOYED`, `ROUTING_GUARD_DEPLOYED`, `ASTRA_PLUGIN_DEPLOYED`, `RELAY_PLUGIN_DEPLOYED`, `HOST_APPROVAL_HELPER_DEPLOYED` from `$PLUGINS_DIR` — but module **10 runs before 21**, so `OC_MAJOR` does not exist yet. I therefore re-point `PLUGINS_DIR` and those `*_DEPLOYED` paths **inside 21's existing `OC_MAJOR = 2` block (`:27-44`)** and leave `10-env.sh` untouched. One place, after detection, no duplicated logic.

### 2. Every V1 write or read, gated (lines at `8cd9a8b`)

| Site | Kind | Gate |
|---|---|---|
| `57:79` `cp` health plugin → `$HEALTH_PLUGIN_DEPLOYED` | **write** | On V2 the path points at `$V2_CONFIG_ROOT/plugins/…`; drift becomes `fail "V2_PLUGIN_MIRROR_DRIFT: run derive --apply"`, no copy |
| `57:97` `cp` routing guard | **write** | same |
| `57:129` `cp -R` `lib/` → `$PLUGINS_DIR/lib` | **write** | skipped on V2 |
| `57:151` `cp` astra | **write** | same as `:79` |
| `57:158` `check_plugin_loads "$PLUGINS_DIR" factory` | read/exec | keeps running, now against V2 plugin bytes (loading V2 plugins is the point) |
| `57:206` `rm "$AUTO_UPDATE_LOCK"` | **write** | replaced on V2 by an `info:` line, lock left in place (auto-update retired on V2) |
| `57:75/93/147` `cmp -s` against deployed | read | reads V2 deployed bytes via the re-pointed vars |
| `57:164` `$OLD_TIERING_PLUGIN_ACTIVE` | read | becomes a V2-path no-op; left as-is (cannot mutate) |
| `57:361-375` `CAN_RUNTIME_PROBE` | read | reads `$HEALTH_PLUGIN_DEPLOYED`, which is now V2 on V2 — unchanged code, correct input |
| `50:185` `$OPENCODE_CONFIG_FILE` in the retired-model grep | read | **→ `$RUNTIME_CONFIG_FILE`** (identical on V1 at `10:45`, the V2 config on V2). Note: the brief says "not `$RUNTIME_CONFIG_FILE`"; I read that as "not the V1 file", and `RUNTIME_CONFIG_FILE` *is* the V2 config — flagging the interpretation |
| `55:70` `$COMMANDS_DIR/$retired_cmd.md` | read | skipped on V2 with a `skip` line: derive carries no `commands/` |
| `20:128-139` advisory `check_plugin_loads` + `PLUGIN_LOADS_ONLY` exit | read/exec | **must move** — see below |

**The one architectural move.** `20-helpers.sh` runs *before* `21`, so that advisory check can never know the major where it stands. I move the 12-line block `20:128-139` to the end of `21` (after detection, still before every mirror section, still pre-mirror bytes) and point it at the V2 plugin dir on V2. `PLUGIN_LOADS_ONLY` keeps working because the block moves whole. Alternative if Codex rejects the move: leave it on V1 and add a 3-line inline V2-prefix probe at `20:134` — I prefer the move because it duplicates no detection.

### 3. Tests (RED first, fixture `WORKFLOW_VERIFY_V2_BASE_DIR`, never the real HOME)

| Test | File | RED on `8cd9a8b` because |
|---|---|---|
| T1 V2 prefix wins over a V1 `opencode` on PATH: `MAJOR=2` **and** `command -v opencode` resolves inside the fixture prefix | `test_verifier_v2_mode.py` | baseline returns 1 (PATH binary) and rewrites no PATH |
| T2 exit 2 + `OPENCODE_MAJOR_UNKNOWN` when neither reports a major | same | baseline returns 0 / `MAJOR=0` |
| T2b update the two existing tests that pin the old "unknown is 0" contract (`:66-70`) to the new exit-2 contract | same | contract change, by design |
| T2c controls (green before and after): V1 on PATH → 1; override 1 with a V2 prefix present → 1; override 2 → 2 | same | controls, not RED |
| T3 module 57 leaves a fixture V1 tree byte-identical on V2 | `test_verifier_v2_sections.py` | baseline `cp`s the health plugin, routing guard, lib tree and astra into it |
| T3b positive control: same fixture on V1 gets the mirrors written | same | control, not RED |
| T4 retired-model grep reads the V2 config: retired model only in the fixture V2 runtime config | same | baseline greps the V1 file and passes |
| T5 `bash -n` on every touched module + the existing suites stay green | `test_verifier_split.py` (already covers) | — |

T3's harness: source `10`+`21` (override 2, fixture base), stub `fail`/`repair_note`/`sha256_file`/`read_verify_script_pin`/`check_plugin_loads`/`command_exists`, set `RECOVERY_ONLY=0`, `V2_SANDBOX_REPO` to a non-directory, then source `57` and compare the fixture V1 tree before/after. `read_verify_script_pin` lives in `32-recover-systematic.sh:205`, so it must be stubbed rather than sourced.

### 4. Rollback doc
`docs/upgrades/opencode-v2-operations.md:137-141` (step 8) — replace "if detection returns 0 … set `WORKFLOW_VERIFY_OPENCODE_MAJOR=2`" with: detection probes the V2 prefix first and puts it on `PATH`; unknown now **exits 2** with `OPENCODE_MAJOR_UNKNOWN` instead of repairing V1; a deliberate V1 run needs `WORKFLOW_VERIFY_OPENCODE_MAJOR=1`. Add the same one-liner to the Rollback section.

### 5. Size forecast (authored lines = adds + dels, measured from the hunk shapes, not guessed)

| File | adds | dels | total |
|---|---|---|---|
| `verify/21-opencode-major.sh` | 55 | 16 | **71** |
| `verify/20-helpers.sh` (block moved out) | 0 | 12 | **12** |
| `verify/57-section-6-plugin-mirrors.sh` | 22 | 5 | **27** |
| `verify/50-section-0-recover.sh` | 1 | 1 | **2** |
| `verify/55-section-3-skills.sh` | 5 | 1 | **6** |
| `tests/test_verifier_v2_mode.py` | 70 | 7 | **77** |
| `tests/test_verifier_v2_sections.py` | 60 | 0 | **60** |
| `docs/upgrades/opencode-v2-operations.md` | 8 | 4 | **12** |
| **total** | 221 | 46 | **267** |

Excluded from the cap as regenerated: `verify-workflow.sh`'s manifest block and the `VERIFY_SCRIPT_SHA256` line in `global-config/plugins/workflow-health-check.ts` (both produced by `python3 scripts/verifier_manifest.py update`; `check` must say `ok: manifest and pin are current`).

**267 of 300 = 89% — too tight to trust.** Given the 3–4× miss history I am pre-committing to the trigger rather than discovering it late: after the first compiling draft, measure `git diff --numstat 8cd9a8b`; if the trajectory projects above 300, split with no further asking:

- **S0b-1** — item 1 + item 4: `21`, the `20` block move, `50:185`, `test_verifier_v2_mode.py`, doc, manifest/pin. Forecast ≈ 185.
- **S0b-2** — items 2 + 3: `57`, `55`, `test_verifier_v2_sections.py`, manifest/pin. Forecast ≈ 82.

Each unit regenerates the manifest/pin in its own commit, because the loader refuses to run on a digest mismatch.

**Not in this unit, deliberately:** `57:164`'s V1-path read (cannot mutate), `20`'s embedded-prompt check, and any V1 code retirement.

---

Plan is on screen. No code will be written until Tier 2 replies **"plan approved"**.