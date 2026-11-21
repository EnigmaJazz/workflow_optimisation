# verifier-split-determinism — Planner finalisation (unit 1 of 2)

## Identity and authority
- unit_id `verifier-split-determinism` (unit 1 of 2); brief `pm-unit-brief/v1`; `task_id none`; `tracker_path none`; feature_branch `chore/tooling-baseline`; task_class `global tooling change`; route `pm-odd` (ODD); RDD enabled (global).
- DELIVERY OVERRIDE (verbatim): "do NOT commit/stage/push; leave working tree uncommitted."
- This document is the Planner's plan-only Gate-1 binding, created through the ask-gated `host_plan_write` fixed tool (planning/lifecycle artifact, not an implementation diff). Implementation `allowed_paths` remain `tests/test_verifier_split.py` ONLY. Gate verdicts are append-only TECHNICAL records, never delivery, deployment, merge, release or user acceptance. The Planner dispatches no writer and no review lens and never calls `host_task_mark`.
- ROUTE: global tooling change | intent: authorized change (plan finalisation only in this Planner session) | route: workflow-odd-secure / Planner Gate 1 | specialist: planner | basis: WORKFLOW.md.

## Route and advice budget
- The ACTUAL diff is MEDIUM, test-only (one test file). Per WORKFLOW.md and pm-handoff "Verification and advice budget by task type", the actual diff (not the feature-class label) selects the budget: ONE pre-advice phase + ONE post-code check; NO independent verifier (no named exception: not a security boundary, uncertainty, live fallback/independence, or explicitly reduced small-model profile).
- PM advice budget (verbatim): "one pre-advice phase + one post-code check via Planner; no independent verifier unless named exception applies (medium test-only actual diff)".

## Root cause (observed from the Planner's own reads)
- `tests/test_verifier_split.py:40`: `on_disk = sorted(str(p.relative_to(MODULES)) for p in MODULES.rglob("*") if p.is_file())` — recursive glob, NO `__pycache__`/`.pyc` exclusion.
- `verify-workflow.sh:144-151` (VERIFY_LOADER): enumerates only `"$VERIFY_MODULE_DIR"/*.sh` + `"$VERIFY_MODULE_DIR"/checkers/*`, each filtered with `[ -f ]` (non-recursive, files only); membership-only, order-insensitive (case match, 147-149).
- `scripts/verifier_manifest.py:26` (render) and `:42` (drift): `rglob("*")` but explicitly excludes `"__pycache__" in parts` and `p.suffix == ".pyc"`; sorts globally.
- Consequence: ANY `__pycache__/` dir or `.pyc` anywhere under `verify/` (not only the transient probe) is seen by the test's rglob but absent from the manifest -> false exact-order mismatch -> flaky RED. The defect is TEST-ONLY: both pre-code advisors confirmed no real defect in loader/manifest (their rglob/globs divergence is latent fragility, not an active defect), so the brief's "any real defect -> NEEDS_INPUT" criterion is NOT triggered. Recorded as a later-work note, not NEEDS_INPUT.

## Work item

### Step 1 — fix (`tests/test_verifier_split.py` only)
- Add a module-level helper, e.g. `def loader_visible(root): return sorted(str(p.relative_to(root)) for p in (*root.glob("*.sh"), *root.glob("checkers/*")) if p.is_file() and not p.name.startswith("."))`. Non-recursive, deterministic `sorted()`, files-only, leading-dot names excluded so it is byte-exact with the loader's shell `*` glob on EVERY Python version (resolves spec-pre F1 / testing-pre F1; the advisors' Python-version disagreement becomes moot once the filter is explicit). Add a one-line comment: it mirrors the loader's SET (`verify-workflow.sh:144-151`) and the manifest's global ORDER (`verifier_manifest.py:26`) — NOT "byte-equivalent to the loader", whose order is irrelevant (testing-pre F1). Do not silently absorb the dotfile divergence.
- In `Manifest.test_manifest_matches_the_module_files_in_order` replace line 40 with `on_disk = loader_visible(MODULES)`. Keep line 41 `self.assertEqual([n for n, _ in listed], on_disk)` (exact-order equality) and lines 42-43 digest loop BYTE-FOR-BYTE UNCHANGED. No assertion skipped, softened, made tolerant, or wrapped.
- Honest narrowing statement (testing-pre F2): pinning to the loader-visible set intentionally transfers detection of unlisted non-`.sh` / non-`checkers/*` files under `verify/` to `python3 scripts/verifier_manifest.py check` (kept in acceptance). The exact-order and digest checks are NOT weakened; this is exactly the PM's "pin to what 144-151 loads". A depth>=2 entry under `checkers/` would now RED where the old test passed — a tightening aligned with what the loader verifies; the current manifest has only depth-1 entries, so no regression today (testing-pre (3)).

### Step 2 — positive controls (new unittest method(s); temp dirs ONLY; NO repo mutation)
Using `tempfile.mkdtemp()` scratch roots (cleaned with `shutil.rmtree(..., ignore_errors=True)`), build synthetic layouts and assert via `assertEqual`/`assertNotEqual` on `loader_visible(scratch)` vs a synthetic `listed` name list:
- (a) nested generated file `checkers/__pycache__/x.pyc` (and a top-level `*.pyc`, optionally a leading-dot `.hidden.sh`) is NOT in `loader_visible` — proves non-recursion and pattern scope.
- (b) a listed module missing from disk -> lists differ (catches missing module).
- (c) REWRITTEN as a helper-determinism control (spec-pre F2 / testing-pre (2)): create scratch files in NON-sorted creation order (write `b.sh`, then `a.sh`, plus `checkers/x.cjs`) and assert `loader_visible(scratch) == ["a.sh", "b.sh", "checkers/x.cjs"]` regardless of creation order. This genuinely fails if the helper's `sorted()` is dropped. Optionally ALSO mirror the line-41 comparison against a permuted synthetic `listed` and assert it fails, commented as intent-documentation (a bare "permuted listed != sorted output" only re-tests `assertEqual` and is otherwise tautological).
- (d) an unlisted `*.sh` at `verify/` top level OR an unlisted file under `verify/checkers/` -> lists differ (catches unlisted module); complementary to `Loader.test_an_unlisted_module_file_is_refused` (line 126).
- No digest-mismatch control: the unchanged digest loop + `Loader.test_a_tampered_module_is_refused` + `Tool.test_check_passes...` already cover it; a temp-dir digest control only re-tests `hashlib` (testing-pre (4)).

## Non-goals / hard constraints
- No change to `verify-workflow.sh`, `verify/**` (except the transient probe), `scripts/verifier_manifest.py`, the plugin pin (`global-config/plugins/workflow-health-check.ts`), or any config.
- Exact-order equality and digest assertions UNCHANGED; no weakening.
- No repo mutation by controls; temp dirs only.
- RED/GREEN sequence (testing-pre F3 baseline): FIRST run the focused test GREEN at baseline WITHOUT the probe; if it is already RED, STOP and return NEEDS_INPUT (do not misattribute it to the probe). THEN create the transient sandbox-only probe `verify/checkers/__pycache__/red-probe.pyc` -> focused test REDs -> implement the fix -> DELETE the probe -> focused test GREEN -> manifest check -> full discover. Report RED and GREEN verbatim.
- Probe deletion mechanism (testing-pre F4): delete it through the sandbox worker's deletion-capable surface (e.g. `sandbox_apply_patch` with a deletion diff against the exact probe bytes); an empty `verify/checkers/__pycache__/` dir may linger (invisible to git, harmless to all three runners). Verify with `sandbox_diff` before `sandbox_finish` that the probe is absent from the exported result. The probe MUST NOT appear in the exported result.
- Any real defect found -> stop and return NEEDS_INPUT; do NOT edit the test to match.
- Do NOT commit/stage/push; leave working tree uncommitted (DELIVERY OVERRIDE).

## Acceptance / runner (in order)
1. `python3 -m unittest discover -s tests -p "test_verifier_split.py" -v` -> fully green.
2. `python3 scripts/verifier_manifest.py check` -> exit 0, output unchanged.
3. `python3 -m unittest discover -s tests` -> no new failure.
Exact-order and digest assertions unchanged. Report RED and GREEN verbatim.
Writer (PM's later phase, NOT dispatched by this Planner): `odd-apply` or `gentle-ai-worker` (DeepSeek family), never `general`.

## Tasks
- `- [ ] verifier-split-determinism` (T1, unit 1/2): implement Steps 1-2 in `tests/test_verifier_split.py`. Pending. Gate 1 follows Planner plan finalisation. The Planner dispatches no writer and no review lens.
- T2 (unit 2/2, OUT OF SCOPE for this Gate-1-only handoff): post-code check (compulsory `advisor-spec-post`) and Gate 2 pre-commit; no writer output exists yet. No commit under the DELIVERY OVERRIDE.

## Advisor selection (recorded) and dispositions
Selected (ONE pre-advice phase; both RAW outputs read in full by the Planner):
- `advisor-spec-pre` — COMPULSORY for every code unit (test code, not docs/metadata/comment-only), in addition to surface advisors, before Gate 1. Session `ses_e249a6b76ffevyI4C52xEOwPNO`. RAW verdict: "READY, no blockers"; F1 (dotfile filter), F2 (control (c) reframe), F3-F6 notes (controls implementable; probe handling correct; no real defect; symlinks/pycache/pyc consistent). No weakening, no scope expansion, no NEEDS_INPUT.
- `advisor-testing-pre` — the single TESTING-surface advisor for a medium code unit. Session `ses_e249a6b77ffelTWBZWpFh3iZGt`. RAW verdict: "Gate 1 PASS with advisories, no blockers"; F1 (set-vs-byte equivalence, broader flakiness, dotfiles), F2 (honest narrowing), (c) tautological -> helper-determinism rewrite, F3 (baseline-green control before RED), F4 (probe deletion mechanism), (3) strictness-increase note, (4) digest control vacuous + probe leak paths.
Skipped: `advisor-design-pre` / `advisor-security-pre` (no design/UX or security surface; not high-risk, no normative contract, permissions, config or secret change); `advisor-integration-pre` / `advisor-maintainability-pre` (no materially independent second surface); all `*-post` advisors and `advisor-spec-post` (post-code phase / Gate 2; no writer output yet); `planner-evidence` (all facts established through the Planner's own reads: test file, loader block, manifest tool); independent verifier (no named exception); writer and review lens (Planner dispatches neither). Both selected seats are present in the fixed OpenCode Go inventory; neither was unavailable.
All advisories from both RAW outputs are folded into Steps 1-2 (F1 dotfile filter, F2 honest narrowing, (c) rewrite, F3 baseline, F4 deletion). No blocker remains; only the explicitly recorded later-work note (latent manifest/loader divergence) is deferred.

## Log
- 2026-11-14 planning: orchestrator draft + PM suggestions received as messages (never plan writes); defect, loader and manifest tool read directly by the Planner; two pre-code advisors dispatched in one phase and their RAW outputs read in full; all advisories folded into the finalised plan; plan document created via `host_plan_write`; Gate 1 issued via `host_gate_verdict`. No writer, review lens, task tick or commit by the Planner; implementation checks and Gate 2 remain pending.
- Initial `host_plan_write` content was refused for including broker-owned `## Revisions` / `## Gates` headings; no successful write was claimed from that refusal. The retry omits all broker-owned log sections (cf. pm-only-writer-dispatch r1: "omit broker-owned log sections").


## Revisions
- r1 2026-11-14T19:01:55Z planner: r1: Planner finalisation of orchestrator draft with PM suggestions and both pre-code advisor RAW findings; create Gate-1 plan binding (unit 1/2).

## Gates
- verifier-split-determinism PASS 2026-11-14T19:02:36Z planner ref=odd/tasks/verifier-split-determinism.md rev1; RAW spec-pre ses_e249a6b76ffevyI4C52xEOwPNO + testing-pre ses_e249a6b77ffelTWBZWpFh3iZGt; no blockers
