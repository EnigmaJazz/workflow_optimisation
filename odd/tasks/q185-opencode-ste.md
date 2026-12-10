# Q185 — OpenCode part: STE and quiet reporting

**Unit:** Q185-U1 (build) + Q185-U1-F1 (fix cycle 1)
**Branch:** `feat/q185-opencode-ste`, base `3c794145b9e25cd25b734d8cc4976bc6789cd1b7`
**Task class:** global tooling change
**Route:** lean ODD under the owner decision of 2026-11-27 (project memory #196), with the Tier 2 advice mandate for the fix cycle.
**Owner rule (29/11/26):** "Across all tiers I only need to know when I'm needed and final output."

## Threat model (D41)

In scope: drift of the rule after `gentle-ai sync`, verifier anchor breakage, accidental breakage of the live V2 stack.
Out of scope: hostile actors, compromised account, multi-user attackers.

## Objective

Every OpenCode agent writes owner text and agent-to-agent text in ASD-STE100 Simplified Technical English, and reports only when the owner must decide or act, or when work is complete or blocked.

## State: INSTALLED, UNCOMMITTED

Build installed from result `5fb4c48ee3307f5e9116117943837f58c7e33b6c` (session `ses_dc2a1d873ffeYLc8XFRk33FW8Z`).
Fix cycle installed from result `b816fdbfe1d935b4169ab582a9bedc93029d4ba2` (session `ses_dc27b61deffekF2B6t6sku7zwh`).
No commit, no push, no deploy.

## Change inventory

Build cycle (10 paths, 241 authored lines, generated excluded):

| Path | +/- |
|---|---|
| `global-config/AGENTS.md` | +17 |
| `global-config/prompts/gentle-orchestrator/overlay.md` | +16 |
| `global-config/prompts/gentle-orchestrator/normative-ledger.md` | +10/−4 |
| `global-config/opencode.json` | 6/6 generated |
| `global-config/plugins/workflow-health-check.ts` | 1/1 generated |
| `tests/test_ste_quiet_rule.py` | +184 |
| `tests/test_orchestrator_prompt_source.py` | 4/2 |
| `verify/58-section-7-recipe.sh` | 2/1 |
| `verify-workflow.sh` | 1/1 generated manifest |
| `ROUTER-LOG.md` | +1 |

Fix cycle (6 paths, 170 authored lines): `overlay.md` +1, `opencode.json` 1/1 generated, `normative-ledger.md` 1/1, `tests/test_ste_quiet_rule.py` +150/−11, `tests/test_orchestrator_prompt_source.py` 1/1, `ROUTER-LOG.md` 1/1.

Combined authored total: **411 lines**. This exceeds the 400-line per-commit budget by 11 lines. No content was trimmed. Owner decision needed before the commit: accept a size exception, or split into two commits.

## Advice records (Codex fix-cycle finding 3)

Both phases ran through the PM-to-Planner path. There is no owner waiver.

### Pre-code advice

Owning Planner session `ses_dc288d885ffeoTaBz8QXbyUjq6`. Gate 1 verdict REFINE, `sha256:36906e17…`, commit `9047a833…`, `gates: 1`.

| Seat | Model | Raw answer summary |
|---|---|---|
| `advisor-spec-pre` | `opencode-go/qwen3.7-plus` | REFINE. Claimed the cue touched more than one config line; the PM rejected the overreach on observed `opencode.json:974` against the cue-only lines. |
| `advisor-testing-pre` | `opencode-go/glm-5.3-flash` | REFINE. Required a proven RED→GREEN pair; flagged that F3 and F4 cannot be verified without the `gentle-ai` binary. |
| `advisor-integration-pre` | `opencode-go/longcat-2.5` | REFINE. Raised `verifier_source` outside the authorized surfaces, heredoc counting, the derive control, and the F5 pin order. |

### Post-code advice

Same owning Planner, `ses_dc288d885ffeoTaBz8QXbyUjq6`. Gate 2 PASS, `sha256:8b2882d4…`, commit `4642d4e5…`, `gates: 2`.

| Seat | Model | Raw answer summary |
|---|---|---|
| `advisor-spec-post` | `opencode-go/longcat-2.5` | REFINE on a `NONPROMPT_CONFIG_SHA256` conflict. Dropped as a paraphrase error: the full-config digest `669bf8c6…` moves, the NONPROMPT digest `9f1a14b9…` does not. |
| `advisor-testing-post` | `opencode-go/qwen3.8-flash` | REFINE. Confirmed F1/F1b are non-vacuous (12 lines against 13) and the return-code table is correct; F3 left unexecuted. |
| `advisor-integration-post` | `opencode-go/glm-5.3-flash` | PASS-conditional. No defect; the F4 non-writing pin is consistent. |

### Discarded, not adjudicated (process note)

The PM minted a stray Planner `ses_dc27341e1ffe449Ddx1ZZJRU6m` by mistake. It spawned a second full post-code set: `advisor-spec-post` `ses_dc2715296ffeqBafsavqyRKLhN`, `advisor-testing-post` `ses_dc2715298ffeItXWVvBzA3ESdd`, `advisor-integration-post` `ses_dc2715297ffeM59VvHg2r7GKDf`, plus `advisor-evidence` `ses_dc26f586cffevRVynANLjdWrIA`. All were discarded and unadjudicated; single Planner ownership was retained, and only the owning Gate 2 was accepted. The stray set also issued a REFINE Gate 2, which was rejected on ownership, not on merit.

## Codex fix-cycle findings and dispositions

| ID | Finding | Disposition |
|---|---|---|
| F1 | `overlay.md:94-95` paragraph spacing | Fixed: one blank line added; verified at `overlay.md:94-96`. |
| F1b | `test_ste_quiet_rule.py` guard was vacuous | Fixed: exact `splitlines()[2:-1]` comparison plus an in-memory blank-removed control at `:186-201`. The test now sees 12 lines against 13. |
| F2 | Run the real `PY_COMPARE_BOUNDED`, not copied logic | Fixed: `bounded_compare_program()` extracts the program from `verifier_text()` and asserts exactly one open and one close delimiter. Observed return codes `identical=0 missing_owner=1 duplicate_begin=1 changed_body=1 identity=0`. |
| F3 | Sync test must isolate HOME/XDG, seed the deployed file, require exit 0 | Fixed: scratch root, `HOME` plus four `XDG_*` roots, assertions that none resolves under the live home, reviewed seed and blank-line drift seed, `returncode == 0` required. SKIPPED at run time with the exact reason `gentle-ai is not installed`; no fake pass. |
| F4 | ROUTER-LOG evidence gap | Fixed: the row now names the exact command, the three fixture inputs, the staging path and the observed return code. |
| F5 | Regenerate the embedded prompt and pins | Fixed: assembler `38b11b42…`, 68157 bytes, 442 newlines; ledger and both test constants updated; manifest update was a no-op and check is ok. |

## Honest limitations (recorded, not hidden)

1. **The F4 control is copy fidelity, not a refusal control.** Derive copies `AGENTS.md` verbatim, so a pair-removed fixture stages at rc 0 with the owner pair absent (0/0). It proves derive copies bytes faithfully; it does not prove derive rejects a missing marker. The static `COPY_FILES` assertion is the only structural guard.
2. **The sync test did not execute.** `gentle-ai` is absent in the sandbox, so F3's isolation and repair logic is unverified by execution. It skips, which is correct, but the evidence is absent, not passed.
3. **`test_verifier_split` has one pre-existing environmental error** (`PermissionError: node`). It fails on the base tree too.
4. **`discover -s tests` is not green**: 18 failures, 17 errors, 59 skips on 1286 tests, all environmental and matching the base pattern.

## Post-deploy

Tier 2 checks one master report as STE after deploy.

## Open items

- Owner decision on the 411-line size against the 400-line budget.
- `outputStyle` preservation across `gentle-ai sync` stays open for Tier 2.
- `scripts/claude-overlay-check.py` is deliberately unchanged.


## Revisions
- r1 2026-12-03T19:00:15Z gentle-orchestrator: Q185 tracker created by the orchestrator: the broker refuses worker writes to the plan root, so the tracker is written through host_plan_write
- r2 2026-12-03T19:24:13Z gentle-orchestrator: Q185: record attempts A-D, the recovered-but-uninstalled artifacts, the digest set, and the sandbox empty-object blocker
- r3 2026-12-03T19:41:18Z gentle-orchestrator: Q185 installed at result 5fb4c48e; record orchestrator verification and finding Q185-F1 (overlay paragraph spacing plus a vacuous guard test)
- r4 2026-12-03T20:33:40Z gentle-orchestrator: Q185 fix cycle 1: record both advice records with planner and seat session ids, the discarded stray Planner set, the six Codex dispositions, four honest limitations and the 411-line size finding

## Gates
- Q185-U1 REFINE 2026-12-03T20:06:50Z planner ref=spec-pre ses_dc286c6bbffePftmKYI2Nj8V5a; testing-pre ses_dc286c6baffeEQyoXk8Wh8ulQV; integration-pre ses_dc286c6bcffe5g4fOunOVIj4gQ; opencode.json:974 :: F1+F1b core sound (2 advisors RED→GREEN). Refine: F1b blank-removed control + try/except import. F2 inline heredoc via verifier_text() (verifier_source.py uneditable); count open/close delimiters (bare token 3x); identity=repo AGENTS vs byte-copy. F3 minimal env, drift-seeded variant, rc0+post==reviewed+post!=seed, live canary; isolation inferred (gentle-ai absent), host check owed. F4 pair-removed=copy-fidelity not refusal (derive --out checks no pairs); full config copy; log rc. F5 drop 6+/6-, log observed sha/stat/442 lines, surgical write, keep NONPROMPT pin, manifest no-op.
- Q185-U1 PASS 2026-12-03T20:26:16Z planner ref=spec-post ses_dc271b3fdffdq1xIbnEmcA6xh5; testing-post ses_dc271b3fdffeA6C5KlNjqP4bmr; integration-post ses_dc271b3fcffem7R3lT9z2Btxfl; b816fdb
- Q185-U1 REFINE 2026-12-03T20:28:22Z planner ref=spec-post ses_dc2715296ffeqBafsavqyRKLhN; testing-post ses_dc2715298ffeItXWVvBzA3ESdd; integration-post ses_dc2715297ffeM59VvHg2r7GKDf :: 1. Make b816fdb inspectable (commit object, raw diff/parent) and re-run all checks on its bytes; current numbers are PM-reported only. 2. Land F1b: blank-sensitive body comparison + mutation control that goes red when the blank line is removed, plus try/except verifier_text import; show the red seed run. 3. Reconcile NONPROMPT digest 669bf8c6 vs pinned 9f1a14b9, the rcs counts, and test method counts 6/7/8. 4. Prove discover failures environmental by per-id diff vs base; run node-working verifier_split and gentle-ai-present sync survival (host check still owed).
