# Q90-D1 — Orchestrator prompt reduction: Tier 2 initial plan (2026-11-22)

Status: DRAFT for the Opus plan check (advisor ladder trigger 3), then a Codex D1 spec.
Owner direction (2026-11-21/22): "significant cut down of this prompt"; start Q90-D1 now.

## Problem

- `agent["gentle-orchestrator"].prompt` in `global-config/opencode.json` is one JSON string of
  67,524 characters (sha `13c73b09…`), assembled from `base.md` (34.8K) + `overlay.md` (45.6K)
  by `assemble-orchestrator-prompt.py`, pinned by `tests/test_orchestrator_prompt_source.py`
  and cited by `normative-ledger.md`.
- Any change to it rewrites one ~67K-character line, so native review refuses every candidate
  that touches it with `lens_context_budget_exceeded` (Q154 16/11, Q108 W1 21/11). Each needs an
  owner exception today.
- The full prompt is paid on every orchestrator turn.
- Precondition met: Q90-D1 was deferred until the PM layer was active; the PM/Planner layer is
  installed and live since 2026-10-25 (`odd/tasks/q90-activate-pm-planner-u1.md`).

## Goal and acceptance

1. Assembled orchestrator prompt at most ~30,000 characters (target −55%), with every rule in
   `normative-ledger.md` still accounted for (kept, externalized-to-<skill>, superseded, or
   removed-by-design with a reason). Zero unclassified rows.
2. A future edit to one orchestrator rule produces a native-review candidate under the lens
   budget (proved by running `gentle-ai review assess` on a trivial one-rule follow-up edit).
3. No behaviour regression: the routing guard tests, orchestrator prompt-source tests, PM
   prompt tests and verifier plugin-load check pass; a live OpenCode 2 probe shows the
   orchestrator still loads `workflow-route` and delegates as before.

## Size by section (assembled, characters)

Largest: Provider Defect Handoff 7,764; Advisory Lifecycle 7,448; Native Review Boundary 5,493;
ODD protocol 3,244; Lossless Blocking Prompts 2,861; Route Loading 2,828; Delegated
Verification Gate 2,690; Fixed Host Tools 2,628; Magic Context 2,166; PM unit brief 2,053.

## Approach (two complementary levers)

**Lever A — externalize rarely-used procedure into on-demand skills.** Keep in the prompt only
always-on invariants (boundary, delegation, routing entry, consent-is-the-owner's, safety) plus
a one-line trigger per externalized skill ("Load `<skill>` before <event>"). Move procedure:

| Section | Destination | Rationale |
|---|---|---|
| Provider Defect Handoff | new skill `orchestrator-defect-handoff` | rare event; trigger is a Gentle AI typed failure |
| Native Review Boundary + Review relay detail | new skill `orchestrator-native-review` | only needed at review time |
| Advisory Lifecycle | reduce: Q90 decision 2/4 moved advice to PM/Planner; keep only what the orchestrator still does | partly obsolete since Q90 T3 |
| Lossless Blocking Prompts detail | keep the rule, move answer-validation detail to the review skill | detail used only when relaying envelopes |
| Daily Review Pre-Approval (Q108 W1) | review skill | used only at review start |

Open for the Opus check: whether OpenCode reliably loads a skill on a prompt trigger in the
orchestrator (evidence: the guard already requires `workflow-route` load on every task; the
guard's skill markers can enforce load before review relay if needed).

**Lever B — split the prompt out of the one-line JSON string.** Emit the assembled prompt as a
generated multi-line file (e.g. `global-config/prompts/gentle-orchestrator/assembled.md`) and
reference it from `opencode.json` with the `{file:./prompts/...}` include already used live by
five frontend/vision agents. Diffs then become line-granular, so review size tracks the edit.
Risks: (1) V2 support for `{file:}` is recorded UNVERIFIED (Q41); must be probed on the V2
derived root before adoption; (2) verifier content assertions read the JSON string today and
must read the file instead; (3) `derive-v2-config.py` must copy the file. If the V2 probe fails,
Lever B is dropped and Lever A alone must bring candidates under budget.

## Units (each ≤ ~400 authored lines, one PM, native review per commit)

- **U0 probe (no source):** V2 `{file:}` include probe on a throwaway derived root; result
  decides Lever B. Also measure the lens budget in characters from a refused assessment.
- **U1 Lever B (if U0 passes):** generated `assembled.md`, `opencode.json` include, pins and
  verifier assertions re-pointed, derive copies the file. Behaviour-neutral (same bytes).
  Native review: this one unit still carries the big line removal; needs one final owner
  exception (last one).
- **U2 externalize review procedure:** new `orchestrator-native-review` skill (Native Review
  Boundary, relay detail, envelope validation, Daily Review Pre-Approval), prompt triggers,
  ledger rows re-classified, guard skill marker if the Opus check says enforcement is needed.
- **U3 externalize defect handoff + reduce advisory lifecycle** to the orchestrator's post-Q90
  duties; ledger updated.
- **U4 trim pass:** de-duplicate base/overlay restatements (Cost and Context Balance, Work
  Routing Ladder, Delegation rules) to reach the target; ledger final recount.
- **T trial:** one live OpenCode 2 task through route → PM → review on the trimmed prompt.

Order: U0 → U1 → U2 → U3 → U4 → T. U2/U3 touch disjoint sections but share `overlay.md`,
the ledger and the pins, so they run serially.

## Risk

High-risk item: the orchestrator prompt is a contract every OpenCode session consumes, and it
carries the consent and read-only boundaries. Tier 4 Codex review per unit with a SECURITY
section; the consent line and read-only boundary must stay in the always-on prompt, never in a
skill.

## Constraints

Forward-compatible (no new SDD/V1-only dependency); dual-mode; verifier anchors on stable
markers; deployment is derive `--apply` + owner restart; YAGNI (no new tooling beyond the
skill files and the include).
