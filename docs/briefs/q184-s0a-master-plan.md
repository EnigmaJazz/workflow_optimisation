# Q184 S0a master plan (verbatim from master session ses_de083b806ffeHO93cZXHIf3SGg seq 1812, 28/11/26 14:14 UTC)

Facts gathered. Plan below — no code written.

---

# PLAN — Q184 S0a: derive stops depending on the V1 config root

**Baseline** `2862c3b`, branch `feat/q184-s0a-derive`. **Threat model (D41, owner accepted).** IN SCOPE: accidental breakage of the live V2 stack (derive output changes, a required input silently dropped, a refusal weakened) and loss of a working V1 rollback. OUT OF SCOPE: hostile actors, a compromised account, multi-user or enterprise concerns. **Risk HIGH.** Cap 200 authored lines, tests included.

## Two facts that shape the plan

**F-a (`observed`).** `carry_gentle_ai_skills` (`:145-146`) genuinely gives a repo copy precedence over the live root, so vendoring is correctly forbidden — the brief's caution is already the behaviour, and my change must not disturb it. Order in code today: repo copy → live V1 root → `DeriveError`.

**F-b (`observed`, `tests/test_derive_v2_config.py:37-47`).** `copied_note_offences` permits **only** the two Q116 skill notes containing the literal `copied from the live V1 root`; `RealConfig:244` fails on any other line carrying that phrase. So the new target-copy fallback note **must not** reuse that wording, or it will trip an existing guard.

## Functions changed (`scripts/derive-v2-config.py`)

| Function / site | Change |
|---|---|
| module constants (`:28-37`) | Two new named settings (below). `GENTLE_AI_SKILLS` and `FORK_NAME` unchanged. |
| `carry_gentle_ai_skills` (`:134-164`) | `live_root` → `gentle_ai_skills_dir`; add a third source `<root_path>/skills/<name>` after it; reword the second note; extend the refusal message to name all three paths. Repo-copy precedence (`:145-146`) untouched. |
| `resolve_file_refs` (`:168-184`) | Drop the V1 branch entirely. A ref absent from `source_dir` is now a `DeriveError`, even if a V1 root has it. `..` escape refusal unchanged. |
| `derive_plugins` (`:61-84`) | Unchanged; the fork's `exports` check stays. |
| `build` (`:407-439`) | `live_root=None` → `gentle_ai_skills_dir=None`; pass `fork_source` into the copy at `:415-418`; wire the new settings with their defaults. |
| `main` (`:476-492`) | Two new optional flags, defaults preserving today's behaviour. `V1_ROOTS` target refusals (`:489-492`) untouched. |

### The two named settings

| Setting | CLI flag | Default (unchanged behaviour) | Read at |
|---|---|---|---|
| gentle-ai skills dir | `--gentle-ai-skills-dir` | `HOME/.config/opencode/skills` (i.e. `V1_ROOTS[0]/skills`) | `build` → `carry_gentle_ai_skills` |
| rate-limit fork source | `--rate-limit-fork-source` | `HOME/.config/opencode/plugins/opencode-rate-limit-fallback-mapped` (= `V1_ROOTS[0]/plugins/FORK_NAME`) | `build:415-418` copy source |

Both remain *V1 paths by default* — that is deliberate and is what the brief authorises: the dependency becomes **one named seam** instead of an implicit whole-root assumption. The plugin spec at `global-config/opencode.json:2857` is still recognised by `FORK_NAME`, so the config shape and `fork_ref` output are unchanged. The script reads no environment today, so CLI flags (not env) are the consistent choice; `v2-config-check.py:25` invokes derive without them and therefore gets the defaults.

### Exact fallback order and note text

Per skill, first hit wins:

1. **Repo** `source_dir/skills/<name>/SKILL.md` → no note, no copy (unchanged, `:145-146`).
2. **gentle-ai dir** `gentle_ai_skills_dir/<name>/SKILL.md` → copy, note *unchanged*: `skill <name>: copied from the live V1 root (<dir>); gentle-ai owns it and the repo does not carry it` — preserved verbatim so `Q116_COPIED_NOTE_RE` keeps matching.
3. **V2 target copy** `<root_path>/skills/<name>/SKILL.md` → copy, new note, deliberately **not** containing `copied from the live V1 root` (F-b): `skill <name>: not in the gentle-ai skills dir; carried from the existing V2 root (<root_path>/skills/<name>) and not vendored into global-config`.
4. **Neither** → `DeriveError` naming all three paths, keeping the actionable tail `install gentle-ai, or add the skill under global-config/skills`.

`root_path` is used for step 3 rather than `staging`, because staging is the temp tree being built; it is the same value in `--out` and `--target` modes (`:495`/`:498`).

## Tests (`tests/test_derive_v2_config.py`) — RED first on `2862c3b`

- **Skills, no V1 root** (new, ~20 lines): fixture with `live`/gentle-ai dir populated and no V1-root reference anywhere → derive succeeds, both skills staged, both notes present. RED today? No — this stays GREEN; it is the **positive control** proving the harness is non-vacuous.
- **Target-copy fallback** (new, ~15): gentle-ai dir empty, `<root>/skills/<name>` populated → staged copy appears and the new note is emitted. **RED today** (`DeriveError`, since only the V1 root was consulted).
- **Refusal names all three paths** (new, ~10): neither has it → error mentions repo path, gentle-ai path **and** target path. **RED today** (message lacks the third).
- **Repo copy still wins** (existing `:701-714`, kept as the F-a control): unchanged, must stay GREEN — proves I did not vendor or reorder.
- **`{file:}` ref only in a fixture V1 root → fails** (rewrite of `:640-645`, ~6): today it copies and reports; new expectation is `DeriveError` naming the ref. **RED today** — this is the behaviour change.
- **Same ref in global-config passes** (existing `:636-638`): the positive control, unchanged.
- **Ref in neither fails** (existing `:647-649`): unchanged.
- **Fork setting honoured** (new, ~15): `build(..., rate_limit_fork_source=<fixture fork>)` with no V1 root → vendor tree copied from the fixture, plugin entry `<root>/vendor/...`. **RED today** (source comes from the V1-derived spec path).
- **`build` no longer needs `live_root`** (adapt `:690-699`, ~6): existing missing-skill test switches its 5th positional to the gentle-ai dir; assertions extend to the third path.

Fixtures are `tempfile.mkdtemp()` trees only; `HOME` is never touched and no test writes `~/.config/opencode`. Existing `RealConfig` tests read the real repo but write only to a temp `--out`.

## Pins

`scripts/derive-v2-config.py` is **not** in `VERIFY_MODULES` (grep: 0 matches) and no digest pins it, so **no manifest update is required for this unit**. I will still run `python3 scripts/verifier_manifest.py check` at the end and report it — if it disagrees, that is a finding, not something to silently re-pin. `CURRENT_PROMPT_SHA256` and `NONPROMPT_CONFIG_SHA256` do not move (no `opencode.json` edit in this unit).

## Size forecast

`derive-v2-config.py` ≈ 35-40 changed lines · `tests/test_derive_v2_config.py` ≈ 95-120 → **≈ 130-160 authored**, under the 200 cap with headroom. If tests push past 200 I will report real counts rather than thin coverage; a natural split is (a) skills order, (b) `{file:}` refs, (c) fork setting.

## Deliberately not changed

`V1_ROOTS` refusals (`:29`, `:489-492`) kept as guards per the brief. `check_v1_paths` and `rewrite_mcp` keep their hard-coded V1 path — they are MCP-path diagnostics, not sources. The fork is not moved. No V1 code deleted.

## Execution after approval

ONE fresh `pm-odd` → ONE `gentle-ai-worker` (plan verbatim, baseline `2862c3b`, tests first, RED reported) → ONE `gentle-ai-verify-lean` on the result. Same three handle fix rounds. Then `sandbox_apply` / `host_sandbox_result_install`; report numstat, ranges, test names, RED, and the verifier's report. No commit, no derive, no deploy.

---

**Stopping here.** One note: `host_orca_report` on `ctx_acb4adbffd0d` is still refused (`no dispatch object`), so this plan is on screen only — tell me if you want me to retry the relay or if reading it here is enough.
