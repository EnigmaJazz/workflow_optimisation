# Q184 S0a master plan rev 2 (verbatim, session ses_de083b806ffeHO93cZXHIf3SGg seq 1862, 28/11/26)

§283§ All five points confirmed against the source. Revised plan below — no code written.

---

# PLAN v2 — Q184 S0a: derive stops depending on the V1 config root

**Baseline** `2862c3b`, branch `feat/q184-s0a-derive`. **Threat model (D41).** IN SCOPE: accidental breakage of the live V2 stack (derive output changes, a required input silently dropped, a refusal weakened) and loss of a working V1 rollback. OUT OF SCOPE: hostile actors, a compromised account, multi-user or enterprise concerns. **Risk HIGH.** Cap 200 authored lines incl. tests.

## Codex changes folded in

**C1 — fallback source (my defect, confirmed).** `--root-path` (`:483`) is the fork's `file://` output location, and in `--out` mode it defaults to `DEFAULT_ROOT` — **the live V2 root** (`:495`). Reading skills from it would make `--out` read live state, and a target inside staging could self-copy. Fix: the fallback comes **only** from `Path(args.target).resolve()`, threaded into `build` as an explicit `target_root` parameter that is **`None` in `--out` mode**. With no target there is no fallback: a skill missing from repo and gentle-ai dir refuses exactly as today. `build` refuses if the fallback resolves inside `staging` (both `.resolve()`d, comparing equality or `Path.is_relative_to`).

**C2 — fallback must stay visible (confirmed at `v2-config-check.py:53`).** `sync` (`:446-458`) skips byte-equal files, so a skill re-carried from the target emits no change line; and the checker only surfaces notes starting `moved ` or `kept `. New note, starting with `kept `, and free of `copied from the live V1 root` (preserving F-b against `copied_note_offences`, test file `:37-47`):

> `kept skill <name> from the existing V2 root <path>; not in the gentle-ai skills dir, not vendored`

The gentle-ai-dir note stays **byte-identical** so `Q116_COPIED_NOTE_RE` keeps matching.

**C3 — meaningful RED (confirmed: `build`'s signature is why a keyword test would be vacuous).** Every new test drives `main(argv)` through the CLI with fixture directories, so RED is a behavioural failure. The `{file:}` test patches the loaded module's `V1_ROOTS` to the fixture root so the **baseline** demonstrably copies the ref (RED shows the copy; GREEN shows the refusal). New tests never read the real HOME: the fixture sets `m.V1_ROOTS`, `m.HOME` and `m.DEFAULT_ROOT` to temp paths after `load()`, since `build`/`main` read those globals at call time.

**C4 — fork: exact relation.** The spec `file://…/opencode-rate-limit-fallback-mapped/index.ts` is matched by `FORK_NAME` + `/index.ts` (`:412`, `:69`); that match alone decides *"this entry is the fork"* and still emits the `<root>/vendor/…` directory entry. `--rate-limit-fork-source` overrides **only the copy source** at `:415-418`; the spec's URI is never used for copying when the flag is set. If flag and URI disagree, **the flag wins for the bytes and the spec wins for recognition** — no error, because the URI is a V1-path assumption we are deliberately removing. If the flag path is not a directory, the existing `the rate-limit fork is not at <path>` refusal fires.

**C5 — drift proof and recount** are Tier 2's, post-implementation; forecast restated at the end.

## Functions changed (`scripts/derive-v2-config.py`)

| Site | Change |
|---|---|
| constants `:28-37` | Add `GENTLE_AI_SKILLS_DIR` and `RATE_LIMIT_FORK_SOURCE` defaults derived from `V1_ROOTS[0]` (today's values, one place). |
| `carry_gentle_ai_skills` `:134-164` | Rename `live_root` → `gentle_ai_skills_dir`; add `target_root=None` third source; `kept ` note; refusal names all available paths. Repo precedence `:145-146` untouched. |
| `resolve_file_refs` `:168-184` | Delete the V1 branch; a ref absent from `source_dir` is a `DeriveError`. `..` refusal unchanged. |
| `build` `:407-439` | Drop `live_root`; add `gentle_ai_skills_dir`, `target_root`, `rate_limit_fork_source`. Refuse fallback-inside-staging. Fork copy from `rate_limit_fork_source`. |
| `main` `:476-504` | `--gentle-ai-skills-dir`, `--rate-limit-fork-source`; pass `target_root=str(target)` only in `--target` mode, `None` for `--out`. `V1_ROOTS` target refusals `:487-492` untouched. |

**Two named settings:** `--gentle-ai-skills-dir` (default `V1_ROOTS[0]/skills`) and `--rate-limit-fork-source` (default `V1_ROOTS[0]/plugins/FORK_NAME`). The script reads no environment, so CLI flags are the consistent mechanism, and `v2-config-check.py:25` invoking derive with no flags keeps today's defaults.

## Fallback order (per skill, first hit wins)

1. repo `source_dir/skills/<name>/SKILL.md` → no note (unchanged).
2. `gentle_ai_skills_dir/<name>/SKILL.md` → copy + **unchanged** `copied from the live V1 root (…)` note.
3. `target_root/skills/<name>/SKILL.md` — **only when `--target` mode** → copy + `kept skill …` note.
4. otherwise → `DeriveError` naming the repo path, the gentle-ai path, the target path when one exists, and the tail `install gentle-ai, or add the skill under global-config/skills`.

## Tests (`tests/test_derive_v2_config.py`), all via `main(argv)`, RED first

| Test | RED expectation on `2862c3b` |
|---|---|
| Skills from the gentle-ai dir with **no V1 root anywhere** (positive control) | GREEN before and after — proves the harness is non-vacuous |
| Target-copy fallback, gentle-ai dir empty | **RED: `DeriveError`** — baseline consults only the V1 root |
| Refusal names repo + gentle-ai + target paths | **RED: message lacks the target path** |
| Repo copy still wins (existing `:701-714`, kept) | GREEN both — the F-a no-vendoring control |
| `--out` mode has **no** target fallback (skill only in a would-be target dir) | **RED: baseline copies from its V1 root instead of refusing** |
| Fallback-inside-staging refused | **RED: no refusal exists** |
| `{file:}` ref only in fixture V1 root, `V1_ROOTS` patched | **RED: baseline copies it and reports** |
| `{file:}` ref in global-config passes | GREEN both — positive control |
| Fork: flag path used when the spec URI is absent | **RED: baseline raises `the rate-limit fork is not at …`** |
| Fork: flag wins over a disagreeing URI (vendored bytes = flag path) | **RED: vendor bytes come from the URI** |
| v2-config-check surfaces the `kept ` note | **RED: checker prints `clean` with no note** — stub derive in a fixture workspace emits the exact note shape and no change lines, so this tests the checker's surfacing contract; the skills test separately asserts derive emits that wording |

Fixtures are `tempfile` trees only; `~/.config/opencode` is never written and the real HOME is never read by new tests (`RealConfig:145-151` is untouched and may keep reading the real repo, writing only to a temp `--out`).

## Pins and drift

`scripts/derive-v2-config.py` is not in `VERIFY_MODULES` (grep: 0 matches), so no manifest update is required; I will run `python3 scripts/verifier_manifest.py check` and report it. `CURRENT_PROMPT_SHA256` / `NONPROMPT_CONFIG_SHA256` do not move. Tier 2's drift proof — `derive --target <live> ` dry-run with default flags printing zero `would` lines — is the acceptance gate; if the fallback or fork default changes any byte, that run shows it.

## Size forecast (restated)

`derive-v2-config.py` ≈ 40-48 changed lines (three signature changes, one deleted branch, two flags, one refusal) · `tests/test_derive_v2_config.py` ≈ 120-150 (11 tests, CLI-driven fixtures) → **≈ 160-198**, inside 200 but with thin headroom. If it exceeds 200 I report real counts and propose the split (a) skills order + target fallback, (b) `{file:}` refs, (c) fork setting — never trimming the RED tests.

## Not changed

`V1_ROOTS` refusals (`:29`, `:487-492`) kept as guards. `check_v1_paths` / `rewrite_mcp` keep their hard-coded V1 path (MCP diagnostics, not sources). The fork is not moved; no V1 code deleted.

---

**Stopping for Tier 2 / Codex.** No PM dispatched. `host_orca_report` remains refused; plan is on screen by your instruction.
