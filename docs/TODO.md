# TODO

Ordered open work, one row per work unit. Maintained by the orchestrator alongside the in-agent
todo list and the per-feature tracker (`odd/tasks/<feature>.md`). The feature tracker holds the
detail for one body of work; this file holds the cross-cutting queue and the order.

**Contract:** updating this file gates STARTING a new work unit. A unit paused awaiting user
input is a valid recorded state and does not block. Unfinished work must be finished or
explicitly parked before another unit starts.

**Completeness rule (user requirement, 2026-10-01):** every planned work unit is listed here,
once, with its prerequisites. Work that exists only in a plan, tracker or handoff is a defect in
this file. Dated reasoning and the old item bodies live in `docs/TODO-HISTORY.md`.

**Former BLOCKER (sandbox worker lifecycle): RESOLVED / narrowed.** Evidence in
`docs/TODO-HISTORY.md`: worker creation and mutation work (item 1 landed through
`sandbox_apply_patch` and was verified by execution, commit `71a2eb3`); `sandbox_edit` landed a
change on a small file. Residual faults, tracked below: the `sandbox_read` timeouts were re-probed
on 2026-10-01 and are fixed (`docs/TODO-HISTORY.md` "2026-10-01 — sandbox_read confirmed fixed");
the rule revision is Q12; the install-vs-commit gap is a cross-project item (Q13).

Status vocabulary: DONE (with commit) / IN PROGRESS / READY (prerequisites met) / BLOCKED
(a prerequisite is unmet) / PLANNED (not started, not yet scheduled) / PARKED. "status
unverified" means the evidence is ambiguous; the line says what would confirm it.

## Queue (in order)

**Upcoming work (reconciled against git 28/11/26; supersedes the Phases block below).** Every
open item carries a "Reconciled 28/11/26" line; 89 finished or overtaken items moved to "Done".
Default route is lean (`roles/tier-2.md`).

- **Q178 done 12/12/26:** Gate 14 ticked by the owner (sandbox master `8042469`); S2w on workflow main;
  relay-owner read denies merged (`b4cb8bd`). Native review is open: Q176 merge, Q90-D1 U1b, Q108, Q73, Q179, Q182 evidence.
- **Ready in the sandbox repo:** Q174 (Q108 S0), then Q175 (Q108 S1); then Q108 W1 merges.
- **Q120 done 04/12/26:** U4b merged (`9d90666`): Antigravity quota source and quota-percentage thresholds.
- **Workflow repo, open and small:** Q118 (sandbox repo). Q12, Q68, Q70 done; Q62, Q10.2-.4 closed 08/12/26.
- **Partial, finish or park:** Q139 (D38 edits), Q101 with Q120-Q125 (Track A), Q73 (after Q178), Q102, Q103, Q110, Q111, Q121-Q123, Q134.
- **Parked until the paused projects resume:** Q119 (Paperclip), Q112 (cross-project prioritisation).
- **Q155 (D39) done 28/11/26:** open points settled, roles and spec updated.
- **Queued behind Q178:** Q179 (version pinning), Q182 (lean as deployed default, needs evidence).
- **V1 removal:** Q184 DONE 04/12/26 (S0-S4).
- **Communication:** Q185 (STE and quiet reporting, after Q184 S1a U2 dispatch).
- **Tracking:** Q191 (Todoist project per development project, owner 18/12/26).
- **Planning:** Q186 (Antigravity through Orca as Tier 3 planner; U0 probe after 10:00 UTC 04/12/26).
- **Q183 DONE 04/12/26** (`c64bf2c`). Q42 and Q126 closed 08/12/26.
- **Triaged 28/11/26 (owner approved):** 29 items merged into Q182, 20 closed (advisor lane, finished
  upgrades, V1-only, adopted or deployed); bodies in `docs/TODO-DONE.md`. Q132 (Gemini lens) runs on
  until native review returns; Q14b answered.

**Phases (2026-10-02, historical).** Q-numbers are stable IDs; the phases gave the execution order, and
`docs/PLAN.md` Sequence follows them.
- **Phase 1, guard and handoff fixes:** Q01 close-out, then Q03 (absorbs the overlapping Q20 and
  Q21 findings), then Q25. Q35 can run at any time.
- **Phase 2, verifier and gating foundations:** Q26, then Q28, then Q04, plus Q48 (rule now; lint
  after Q26) and Q99 (guard the verifier seat against Grok).
- **Phase 3, recipe and policy:** Q05, Q09, the Q10 items, Q12, Q14, Q24, Q50, then the remaining
  READY and PLANNED items in listed order (Q11, Q13, Q15-Q23).
- **Phase 4, gentle-ai v4 upgrade (owner-triggered):** Q29, then Q30-Q33 and Q35-Q39 delivered as
  the Q36 change set, then Q34, plus Q65 and Q66. Q49 runs throughout.
- **Phase 5, OpenCode V2 upgrade (owner-triggered, after Phase 4):** Q40-Q47, plus Q93 (V1-safe
  auto-update prep).
- **Project-manager layer (owner, 2026-10-04; runs alongside Phases 2 and 3):** Q53 and Q54 are
  complete as reports. Removal check (c) PASSED by a failed `pm-probe` Task dispatch. Checks (a)
  and (b) are PARTIALLY PASSED: permitted-operation broker authorization and the installed
  sandbox-refusal list were observed, while the broker deny path and broker-side identity list
  remain unobservable/unverifiable from this workspace. Q55's post-code advisory review is done;
  its other acceptance work remains open. Q56/Q58 must carry these evidence limits forward rather
  than describe all three removal checks as outstanding or passed. See Q54, Q56 and Q58 below.
  Then Q57-Q60 and Q61. Q62 (retired-model list and seat-assignment reconciliation) is independently
  planned.
- **Multi-tier orchestration (owner, 2026-11-04; spec `docs/specs/multi-tier-orchestration.md`):** two
  independent tracks that can run at the same time. Track A (above OpenCode, Tiers 1-4): Q101 (umbrella), split into Q119-Q125 (Paperclip spike, usage ledger, Tier 3 flow, Jev gates, minimality wording, Codex spec role, tracker-drift check); Track A runs in parallel with all OpenCode 2 work.
  Track B (OpenCode side): Q102, then Q103. Order inside Track B follows spec section 13. Q104 (role
  contracts wired into the deployed prompts, and the daily rhythm) follows Q102 and spans both tracks.
  Q105 (Planner and advisors callable) is a prerequisite of any Gate 2 and goes first; Q106 (sandbox tools bring their permissions) goes with the D33 rules.
- **Advisor capacity (owner, 2026-10-17; independent of the phases):** Q76.
- **Multi-agent v2 (owner-authorized, 2026-10-23):** Q89 phase 1 only — permissions first, inert.
  Phases 2-4 (tool implementation with dormant protection, the workflow/tracker change, and
  verification) belong to agent-sandbox-integration and are explicitly excluded here until
  separately authorized.

Every source change needs the deploy step: verifier mirror, then restart (V1). On V2 the deploy step
is `derive --apply`, then restart — see `docs/upgrades/opencode-v2-operations.md`. Q27 waits on an
owner decision.

**Previous working order (owner, 2026-10-01; superseded by the phases above):** Q35 (Claude Code side, once scope is confirmed) can run any time; Q03 (R2-001 + cross-route stage resolution) → Q25
(handoff corrections) → Q26 (verifier prose coupling) → Q28 (deployment gating matrix) → the rest
in listed order; then, when the owner decides to upgrade: Q29 → Q30–Q33 delivered as the Q36 change set, built late on stacked branches (Q48, Q49) (one feature branch,
gated) → Q34. OpenCode V2 (Q40-Q47) follows the v4 upgrade. Every source change then needs the deploy step: verifier mirror, then restart (V1; on V2 the sequence is `derive --apply` then restart, see `docs/upgrades/opencode-v2-operations.md`). Q27
waits on an owner decision.

### Q10. Recipe drift and gaps (old item 7), one unit per bullet

- **Reconciled 28/11/26 (git-checked):** Q10.1 DONE; Q10.2-.4 NOT STARTED. Recheck their relevance to V2 before scheduling.
- **Source:** `docs/TODO-HISTORY.md` item 7.
- **Q10.1 Systematic version drift.** Status: DONE (2026-10-01). Both `global-config/opencode.json`
  and `~/.config/opencode/opencode.json` pin `@fro.bot/systematic@3.21.0`; the 3.21.0 package still
  ships the `screen`/`prepare`/`merge`/`finalize` pipeline (`skills/ce-review/references/
  pipeline-invocation.md`) and the four guard reason codes. `WORKFLOW.md` wording updated to
  "3.18.4+ (verified in the installed 3.21.0)".
- **Q10.2 Documentation class review option.** Status: CLOSED 08/12/26 (superseded): `WORKFLOW.md:537` now sets the documentation review (readback; Tier 2 + Codex for non-simple docs). Was: Prerequisites: Q05. The
  documentation class has no mandated review option; `document-review` is the candidate.
- **Q10.3 Global tooling adapter and stage coverage.** Status: CLOSED 08/12/26 (superseded): the class has its own route and checks (`WORKFLOW.md:141`, `:388`, `:538`); the guard is warning-only. Was: Prerequisites: Q03.
  Global tooling has no adapter skill and no stage coverage, so the guard cannot see it.
- **Q10.4 `ce:review` helper pipeline needs a sandbox worker.** Status: CLOSED 08/12/26 (folded into Q86): Q12 is done; the open helper requirements (reviewer delivery, helper custody) live in `odd/tasks/q86-ce-review-parameters.md`. Was: Prerequisites:
  Q12. The read path re-probe passed on 2026-10-01; re-assess whether the helper pipeline now
  runs once Q12 records the revised worker rules.

### Q12. Worker contract — sandbox tool rules (old item 10, amended per B0 fix 1)

- **08/12/26:** rules added to `global-config/AGENTS.md` sandbox contract on `docs/q12-sandbox-tool-rules` (direct route); suite 1247 OK. DONE: merged a68a4ee, derived, V2 restarted 22:10; live AGENTS.md has the rule.

- **Reconciled 28/11/26 (git-checked):** READY, NOT STARTED (no commit). Confirm it still applies to V2 workers.
- **Status:** READY. The re-probe passed on 2026-10-01: `sandbox_read` succeeds at all sizes,
  and a very large file only hits the harness's limit on one tool response
  (`docs/TODO-HISTORY.md` "2026-10-01 — sandbox_read confirmed fixed").
- **Prerequisites:** none (the re-probe was met on 2026-10-01).
- **Source:** `docs/TODO-HISTORY.md` item 10 and "sandbox tooling fault fully characterised";
  `docs/PLAN.md` "Coding standard: prefer small files".
- **Description:** record the revised worker rules (`docs/TODO-HISTORY.md` "2026-10-01 — CORRECTION: sandbox_edit is targeted"):
  `sandbox_read` is fine to use (very large files may hit the harness's per-response limit; use
  a targeted read); `sandbox_edit` for targeted `oldString`/`newString` changes at any size up to
  the 512 KB cap; `sandbox_write` only for files the caller can produce whole; patches when a
  change spans many separate places. Verify with `sandbox_bash git diff` and treat a success
  return as unverified until readback. The file-mode defect is fixed (`docs/TODO-HISTORY.md` "2026-10-01 — mode-preservation defect fixed and verified"). The earlier "whole-body" rule is retracted. The original silent
  no-op is still UNEXPLAINED (open question). File-size discipline stays a coding standard.

### Q13. Cross-project items (old item 8) — agent-sandbox-integration
- **Status:** BLOCKED (external project).
- **Prerequisites:** delivery of these entries in agent-sandbox-integration's TODO, by name:
  Tier 2 items 7–8 (ledger appends); the allowlisted append operation; the ledger move out of
  git; the project-scoped signal channel; the install-vs-commit gap. Confirm each is delivered
  and installed here.
- **Source:** B0 fix 5 in `docs/advisor/handoff-workflow-optimisation.md`; `docs/TODO-HISTORY.md`
  item 8 and "Review state" (ledgers are shared git-tracked files).
- **File-mode defect: FIXED and verified (2026-10-01).** `sandbox_edit` now preserves the
  executable bit; `git diff` shows no mode change (`docs/TODO-HISTORY.md` "2026-10-01 — mode-preservation defect fixed and verified"). Drop it from the handoff's request list.
- **Note:** the host commit tool also rejects multi-line messages (`routing-guard-keys.md` Debt);
  the `ROUTED:` trailer sits on the subject line until that is fixed in the host tooling.

### Q14. Engram as the inter-agent communication channel (Magic Context stays main memory)

- **Owner 28/11/26:** Q14b answered: Engram is shared memory between the agents, for saving key information so it need not always be asked for. It is not the main communication route between agents (that stays Orca dispatch and reply).

- **Reconciled 28/11/26 (git-checked):** NOT STARTED. Q14a not run; Q14b waits on an owner adoption decision.
Owner direction (2026-10-01): Engram is a candidate channel for information that agents pass to
each other. Magic Context stays the main memory, including the ODD tracker mirror. Recorded in
`docs/PLAN.md` "Memory and inter-agent communication".

- **Q14a. Evaluation (B6, report only).** Status: PLANNED. Prerequisites: none.
  - Assess scoped, per-request access to handoff summaries and evidence references:
    - project labels are not access control;
    - unrelated memories must not be exposed;
    - independent first-pass reviewers and advisors must not see each other's conclusions
      before they submit.
  - Also define the channel semantics: what a message is (sender, recipient or topic, task
    binding, evidence refs), its lifetime, and how it is read.
  - Source: `docs/advisor/handoff-workflow-optimisation.md` B6.
- **Q14b. Adoption.** Status: PLANNED. Prerequisites: Q14a; the owner's adoption decision on
  Q14a's report; Q04 preferred (it adds verifier checks).
  - Add the `engram` MCP to the canonical `global-config/opencode.json`. Today the verifier strips
    it, because gentle-ai sync adds `engram mcp --tools=agent` and the canonical config lacks it
    (observed 2026-10-01).
  - Teach the verifier the entry.
  - Grant the `engram` tools per agent, with first-pass isolation kept.
  - Write the `WORKFLOW.md` policy with clear direction:
    - Engram carries only inter-agent communication (handoffs, evidence references, requests and
      answers between agents);
    - Magic Context stays the main memory and the ODD mirror;
    - nothing is duplicated between them;
    - an Engram message is evidence, never approval.
  - Replace the current "do not invoke `mem_*`" rule with this scoped rule.

### Q23. Magic Context mirror flattens tracker newlines
- **Status:** PLANNED.
- **Prerequisites:** none.
- **Source:** `odd/tasks/routing-guard-keys.md` Debt.
- **Description:** the mirror stores the tracker body newline-flattened, so a verbatim write-back
  collapses markdown structure; restore from git and re-apply sections as real multi-line text.

## Project-manager layer (owner decision 2026-10-04)

Source for the whole group: `docs/handoffs/2026-10-04-pm-layer-workflow-optimisation.md`
(Handover B: design, verified facts, acceptance per item). Tracker: `odd/tasks/pm-layer.md`.
One PM subagent session per work unit; the orchestrator dispatches only `explore` and `pm-*`.

### Q62. Keep retired models aligned with seat assignments
- **Status:** CLOSED 08/12/26 (owner): out of date. No separate retired-model list exists on V2; the only check (`verify/50-section-0-recover.sh:28-35`) reads the same config as the seats. Live V2 config has no retired model.
- **Prerequisites:** none.
- **Description:** resolve the maintenance gap between the retired-model list and seat
  assignments. Three seats in a row were blocked by the retired-model list; the list and
  assignments are maintained in different places, with no mechanism keeping them in sync.
  Define one authoritative relationship or a check that detects drift, then reconcile both
  records without blocking valid assignments accidentally.

## gentle-ai v4 upgrade (EXECUTED 2026-10-13; this group is history)

Source for the whole group: `gh release view v4.0.0 -R Gentleman-Programming/gentle-ai` (released
2026-10-01; repo docs at tag v4.0.0). Installed at the time of writing: 3.7.0 via Homebrew
(`/home/linuxbrew/.linuxbrew/bin/gentle-ai`); OpenCode 1.18.33 (V1). The upgrade itself ran
2026-10-12/13 (3.7.0 -> 4.1.1, `ROUTER-LOG.md` "Q34 upgrade runbook EXECUTED"); the owner later
reported 4.3.1, and OpenCode V2 2.2.5 is now live (see `docs/upgrades/opencode-v2-operations.md`).
Route proposal: `docs/PLAN.md` "Route for former-SDD work".

Release facts that drive the group:
- SDD and OpenSpec are removed: no `/sdd-*`, profiles or phases. Removed subcommands:
  `sdd-status`, `sdd-continue`, `sdd-attempt`, `sdd-archive-compose`, `sdd-task-result`,
  `sdd-preflight-hook`. Removed flags: `install --sdd-mode`, `sync --sdd-mode`,
  `sync --sdd-profile-strategy`. `sync --strict-tdd` is rejected and a saved `strict_tdd` is
  ignored (test-first guidance is installed by default).
- One managed orchestrator prompt per runtime. OpenCode generic agents: `gentle-ai-explore`
  (read-only mapper), `gentle-ai-worker` (implementation writer), `gentle-ai-verify` (read-only
  verifier). `review-risk|resilience|readability|reliability`, `jd-fix-agent`, `jd-judge-a`,
  `jd-judge-b` are re-provisioned. The legacy `__managed_by` marker is removed by a JSONC-aware
  cleanup.
- Delegation uses an evidence budget instead of file counts: inline only within one parallel batch
  (at most 3 calls, about 10k tokens); more than about 5 sequential lookups or long-session mapping
  goes to one read-only explorer returning at most about 2k tokens with `path:line`. The writer
  rule for 2+ non-trivial files is unchanged.
- v4 ODD mirrors the feature document to Engram under `odd/<feature>/tasks`; our recipe mirrors to
  Magic Context.
- `sync` exits non-zero when it cannot detect the OpenCode version. The OpenCode review plugin
  refuses on PATH `gentle-ai` binary skew. V2-only managed plugins (`@opencode/plugin`) do not
  apply on V1; note them for a later OpenCode V2 move.
- `review assess` judges added lines; STATUS returns a runnable `review recover` command;
  Engram, Context7 and Persona writers target the effective settings file. Go module path is `/v4`:
  a v3 self-upgrade cannot cross to v4 on Go installs; `brew upgrade gentle-ai` is fine.

### Q68. Sandbox lifecycle ordering in the worker prompts
- **DONE (checked 08/12/26):** `general` and `gentle-ai-worker` prompts carry the finish-before-apply rule; test `tests/test_sandbox_lifecycle_prompts.py`. `odd-apply` retired (Q182).
- **Status:** PLANNED (source not yet written).
- **Prerequisites:** none.
- **Source:** observed incident 2026-10-14 in this repo: a worker called `sandbox_apply` before
  `sandbox_finish`, which reverted the worker to a fresh baseline and discarded all edits; tracker
  `odd/tasks/q68-sandbox-lifecycle-prompts.md`.
- **Description:** make the sandbox lifecycle order (`sandbox_finish` before `sandbox_apply`)
  explicit in the three worker agent prompts (`general`, `gentle-ai-worker`, `odd-apply`) in
  `global-config/opencode.json`, with a committed test and a non-vacuous positive control.
  Tracker: `odd/tasks/q68-sandbox-lifecycle-prompts.md`.

### Q70. Dangling prompt include for the frontend writers
- **DONE (checked 08/12/26):** `global-config/prompts/frontend/frontend-apply.md` exists (`072805d`).
- **Status:** PLANNED (not yet investigated).
- **Description:** `frontend-apply` (`global-config/opencode.json:56`) and
  `frontend-apply-local` (`:108`) both set their `prompt` to
  `{file:./prompts/frontend/frontend-apply.md}` plus the search contract, and that include target
  does NOT exist anywhere in the repository (`global-config/prompts/` contains only
  `gentle-orchestrator/`, and a repo-wide search for `frontend-apply.md` matches only the two
  prompt fields). Consequence: those two writers resolve with no frontend-specific prompt body.
  This is OBSERVED (found 2026-10-14 by the Q69 worker); the correct fix (restore the include
  target, inline the intended prompt, or remove the include) is undecided and needs
  investigation.

### Q73. Native-review slice cadence
- **Status:** DONE 13/12/26. T1 is on main as `698a5ee`; native review lineage `review-9e95d99a36fed30c`
  APPROVED and acknowledged (first workflow review on the Q178 relay; 4 lenses). Follow-up, not filed: resilience
  WARNING R4-closure-no-degradation (WORKFLOW.md slice-closure rule states no behaviour for a failed assessment)
  and SUGGESTIONS R4-control-unguarded, R4-control-single-surface (tests/test_review_cadence.py). Tracker:
  `odd/tasks/q73-review-slice-cadence.md`.
- **Prerequisites:** none. Part of the PM-layer completion work on `chore/pm-layer-completion`.
- **Source:** observed 2026-10-16 in this repo: medium-risk commits assess `under_budget` with
  `review_due: false`, so the slice accumulates; a later high-risk commit makes the accumulation due
  and `review start` refuses it with `lens_context_budget_exceeded` (`mutation_outcome: not_started`).
  Tracker: `odd/tasks/q73-review-slice-cadence.md`.
- **Description:** add a review-cadence rule (NOT a routing rule) to `WORKFLOW.md`,
  `global-config/skills/workflow-odd-secure/references/odd-and-review.md` and
  `global-config/skills/workflow-route/references/session-decisions.md`: close the accumulated
  medium-risk slice BEFORE a high-risk commit lands, using `--base-ref <last reviewed boundary>`
  scoped to the accumulated slice; forbid `baseRef=<previous commit>`; reject the upstream inline
  path because the read-only orchestrator has no write capability. Pin the rule with `ANCHOR_TOKENS`
  rows and a committed `tests/test_review_cadence.py` with a planted-wrong-prose positive control.
  Full scope, constraints and acceptance criteria are in the tracker.

### Q87. Finite verification budget by task type

- **Reconciled 28/11/26 (git-checked):** Source complete on main (`30f7665`, `5a8a8ab`, `8437aa3`); live activation not performed.
- **Status 10/12/26: CLOSED (deployed).** The Q87 rule is in the live V2 config (`~/.local/share/opencode-v2/config/opencode/opencode.json`, `correction_rounds_used`), deployed by each V2 derive since 20/11/26. Owner approved closure 10/12/26. Not yet observed in a real run.
- **Old status:** IN PROGRESS — SOURCE COMPLETE (U2a + U2b); deployment/live activation not performed.
  Planning unit `q87-verification-budget-plan-u1` is complete. U2a
  `q87-verification-budget-src-u1` is source-committed as
  `30f76652d6fcdfe97999ffd87bff643cb8e964df` (7 paths, 389 authored lines, 67564 patch bytes);
  owner decision 2026-10-21 advanced the source reviewed boundary to `30f7665` without native
  review. U2b `q87-verification-budget-src-u2` is source-committed as
  `5a8a8ab191bb5fcfcccdf810f1d46e003fc52ac5` (11 paths, +149/-7 = 156 changed lines; 154 authored
  lines excluding the generated embedded-prompt hunk, 37667 authored patch bytes). Source
  assessment: medium, under_budget, consumed=false, review_due=false at base `415009c...`; this is
  not native review or approval and remains historical. Owner decision 2026-10-21 advanced the
  reviewed boundary from `415009c` to `8437aa3`, the prior metadata/final HEAD at disposition,
  closing the U2b medium slice without native review; `8437aa3` is not this metadata unit's
  commit. Deployment and live activation are separate and were not performed. Tracker
  `odd/tasks/verification-budget.md`; advice `odd/advice/verification-budget.md`.
- **Prerequisites:** U2a source commit and its metadata closure; both are done. U2b records the
  post-code static-diagnostic-order rule and the prompt/overlay scope. Folds Q88
  (overlay/prompt generation) — Q88 is not a separate queue item and no new queue ID is created.
- **Source:** owner directive 2026-10-21 (finite advice/verification by task type; static
  diagnostics in the first post-code pass); Q59 cycle evidence; the Q84 post-code-sequencing drift.
- **Description:** define 0/one/one pre-and-post phases plus an optional verifier by task type over
  the existing six route classes; a per-unit maximum of one initial writer plus one correction
  writer; a docs allowlist by actual diff that fails closed; and a `correction_rounds_used` recorder.
  The local-tier writer takes exactly ONE changed file per writer Task while cloud writers may batch
  a coherent multi-file unit. Subunits: `q87-verification-budget-plan-u1` (complete);
  `q87-verification-budget-src-u1` (U2a, source committed `30f7665`); U2b
  `q87-verification-budget-src-u2` (SOURCE COMPLETE `5a8a8ab`: `overlay.md`, assembled
  `global-config/opencode.json`, prompt regeneration, `CURRENT_PROMPT_SHA256`, normative ledger,
  `advisor-gemini-post` sequencing drift, and the post-code static-diagnostic-order clause in
  `WORKFLOW.md`/`docs/specs/pm-handoff.md` plus overlay wording), folding Q88 and the Q84
  sequencing fold with no new queue ID. Deployment/live activation remain separate.
- **Planning overlay (2026-10-23, Q90 decision 2):** on planned/gated routes the post-code
  advisory actor is the PLANNER, replacing the PM `advisor-*-post` closure; the finite matrix is
  unchanged and the docs exemption stays intact. No advice is added for true docs units. This
  overlay is planning-only: not implemented, deployed or live.

### Q90. Multi-agent v2 workflow config (handover 2026-10-19)

- **Reconciled 28/11/26 (git-checked):** IN FLIGHT: D1 on `feat/q90-d1` (U1a `3d77ff5`), unmerged. U1b blocked on native review (Q178).
- **Q90-D1 prompt reduction (STARTED 2026-11-22, owner):** spec `docs/specs/q90-d1-prompt-reduction.md` (Codex msg_8f148bbbc6a4 on plan + Opus check `c064aa4`, LOCK WITH AMENDMENTS A1-A14; Tier 2 accepts the Codex A3 correction: the nonprompt digest deletes the prompt field (`tests/test_orchestrator_prompt_source.py:1058`), so U1b keeps that pin). Units in order: U0 V2 `{file:}` probe (no source) → U1a readers accept inline or include → U1b generated `assembled.md` + fail-closed include (last owner native-review exception) → U2 review procedure to skill → U3 defect handoff to skill → U4 trim pass (hard target ≤45K chars) → T live trial. Prerequisite: PM layer live (2026-10-25). Worktree `~/ai-workspace/worktrees/workflow_optimisation/q90-d1`. Owner, verbatim "Yes" (2026-11-22): U0 probe authorized on a throwaway V2 derived root (no live config mutation, no credential reuse); V1 retired for the orchestrator prompt (V2-only; no V1 mirror branch). **U0 PASS (2026-11-22)** with findings (`specs-staging/q90-d1-u0-evidence.md`): V2 resolves `{file:}` exactly except a trimmed final newline (U1b pins the resolved sha or compares to `assembler.rstrip()`); a missing target silently gives an EMPTY prompt, exit 0, no warning (A4/A5 fail-closed checks required); budget: inline 2.94× over the per-file cap, multi-line ≈1 KB per rule. Master sandbox could not run the runtime half (msg_d4fcf8b8ef21); Tier 2 ran it on host under the owner's one-off `--standalone` authorization.  **U1a size exception (2026-11-22):** frozen result `901bc2ec` realizes 804 authored lines (PM: 815); owner, verbatim "Option 1": review-size exception for U1a only, ceiling 850; then post-code advice and Gate 2, uncommitted. **U1a cumulative exception raised (2026-11-22):** Codex Tier 4 FLAWS_FOUND (F1-F4) fix cycle 1 (frozen `f1ff2dcec`, +414) brings U1a to 1218; owner approved option 1 (msg_e0d1708d66a7): ceiling 1250 for U1a; PM re-runs Gate 2, uncommitted. **U1a DONE (2026-11-22):** Gate 2 re-run PASS 1218/1250; Codex re-review APPROVE (msg_0c68619a36f8); owner commit `3d77ff5` on feat/q90-d1; native review APPROVED, zero findings (msg_63554b4947d3). Next: U1b.
- **Status:** IN PROGRESS — T1 COMPLETE: source
  `114366b35651316e00c972f71f723b7804fcae4c`; metadata
  `dfbeb296af708f02151d7444d8d76431606abff6`. Final PM assessment completed at retained boundary
  `22132adc686629cceaa7b32e469c5ec10d009e2a`: medium/`under_budget`. T2 COMPLETE for
  decisions/evidence (2026-10-23), metadata closed at `2f196b6`. T3a1 COMPLETE: source
  `b89f5a00d0bc1412f672954aaa7c1810c7a34092`; native review `review-1ca5500bc130a1cf` approved
  and acknowledged, authority burned. T3a2 COMPLETE: four commits from `2173738` to source
  `77ef08af7c376386b24a62e26efc6809b9753bdf`; approved lineage `review-bff8f73a89ebffa5`;
  four deferred WARNINGs. T3.0 model/role PLAN COMPLETE in the tracker (planning only; no source);
  the owner-authorized 2026-10-24 one-commit docs review-size exception is recorded there only
  and changes no source decision; T3.0.3a PM reassignment `q90-pm-reassign-u1` COMPLETE: source
  `455a769219795e57769488210ee89ba8d67ac63f`, 15 paths / 400 authored lines, owner-supplied review
  `review-f6f31e924064dec0` approved/acknowledged, deployment PENDING; the remaining
  T3.0.1-T3.0.9 slices are PLANNED; T3b (`q90-t3b-planner-u1`) is SOURCE STAGED, not committed or
  deployed; owner decision 2026-10-24 closes `455a769..416f289` metadata by OWNER DECISION, NOT
  native review, with reviewed boundary `416f289`; then T3c (permission-only), T3d (residual), T4-T6. Current
  native-reviewed source boundary `77ef08a`; PM-observed host branch HEAD `36d461f` on
  `chore/multi-agent-v2-phase1`. Tracker `odd/tasks/multi-agent-v2-queue.md`; handover
  `docs/handoffs/2026-10-19-multi-agent-v2-workflow-config.md`. No deployment is claimed.
- **Prerequisites:** T1: none (owner authorization 2026-10-23). Q89 phase 1 is a completed, inert
  prerequisite; its tools are not live. Phases 2-4 remain external to this repository. T3.0 has NO
  `agent-sandbox-integration` dependency and precedes T3b; the external host tools, session and
  seat-independence checks remain gates for the slices that need them. The pending medium metadata
  slice from `77ef08a` must be closed by native review or an explicit owner boundary before the
  first high-risk T3.0 source unit; `under_budget` alone does not close it. `minimax-m3.1-flash`
  hang, session and Go-allowance acceptance remain future gates for its promotion to a live seat.
- **Owner decisions (2026-10-23, corrected; planning direction, not live deployment and not a
  change to current policy):**
  1. Review returns to the orchestrator: it dispatches FOUR lenses and the provider-selected
     refuter/validator, and keeps assessment, consent and acknowledgement. The PM dispatches no
     review lanes. The earlier 2026-10-23 "PM runs the lenses" decision is SUPERSEDED the same
     day; Q58's restriction is restored. The same-day Q57/Q58 forward statements that the PM runs
     the lanes are superseded; their historical sections are untouched.
  2. The orchestrator first drafts the plan; the PM reads the draft and hands it to the Planner
     with its own suggestions, passing NO advice; the Planner finalises it, calls ALL pre-code
     advisors itself plus its own read-only Luna evidence agent, runs post-code advisory, and
     issues BOTH gate verdicts. No additional advice for true docs; Q87's forward post-code actor
     is the Planner.
  3. PM `glm-5.3-flash` high, fallback `qwen3.8-flash` high; Planner `openai/gpt-6.1-sol` high,
     xhigh for Gate 1 on multi-step/high-risk. Independence across orchestrator, PM, Planner,
     apply and review models. The new planner-evidence agent uses `openai/gpt-6-luna`; sharing
     Luna with the Tiny writer `general` and `jd-fix-agent` is an explicit agreed exception,
     accepted because Tiny is passive/ungated.
  4. The orchestrator does plan drafting + review dispatch, plus assessment/consent/acknowledgement.
     `host_plan_write` is ask-gated for BOTH the orchestrator and the Planner, with NO no-ask
     exception (T2 decision (b), RESOLVED); PM suggestions are messages, never plan writes. The PM
     loses relay AND advisor dispatch.
  5. Q89 phase 1 is a completed prerequisite; phases 2-4 remain external to this repository,
     unchanged.
  6. Item 8 is RESOLVED: advice is evidence; the gate verdict is the approval act. On gated
     routes the Planner issues PASS/REFINE/ESCALATE after reading the plan revision, the pre-code
     advice it called, the post-code advice it ran, the raw lens findings, and the evidence
     commit assessment tier, phase-appropriate (Gate 1 does not imply post-code evidence exists).
     PASS technically approves the change and authorises the PM tick, NOT delivery, deployment or
     acceptance. Non-gated routes take advice as evidence only, with no verdict.
  7. T3.0 model and role assignment comes FIRST, before T3b, with no `agent-sandbox-integration`
     dependency. Former `minimax-m3` seats move to `opencode-go/minimax-m3.1-flash` (reliability
     `xhigh`; advisors `high`); this supersedes the earlier no-seat/open R3 planning text but is
     NOT a hang/session clearance. Owner ruling on planning basis: "Planning basis: canonical
     `global-config/`; the deployed file is stale because T3a1/T3a2 are not deployed. The
     implementation unit must re-read the deployed file after the mirror and record any source-vs-live
     difference; it must not edit the live file directly." Source-to-mirror remains authority. The
     full source-vs-target table, 12-lens mapping, variant mechanics, fallback fix graph and atomic
     slices live in the tracker; the still-pending owner mappings there are not settled policy.
- **Pipeline (exact):** orchestrator drafts plan -> PM reads/suggests -> Planner finalises, calls
  pre-code advisors and Luna evidence agent -> Gate 1 -> writer implements -> PM closes unit ->
  orchestrator dispatches four post-commit lenses, Planner runs post-code advice -> Gate 2 -> PM
  ticks -> orchestrator assesses/acknowledges -> owner approves delivery.
- **Review terminology:** FOUR lenses — R1 risk `qwen3.8-flash` `high`, R2 readability
  `kimi-k2.7-code` forced thinking, R3 reliability target `minimax-m3.1-flash` `xhigh` with output
  ≥ 32768 (owner direction 2026-10-23; `minimax-m3` remains excluded; the M3.1 hang/session/Go-allowance
  acceptance gate was cleared by the owner on 2026-10-28), R4 resilience `glm-5.3-flash` `high` — PLUS the
  provider-selected refuter `mimo-v2.6-flash` default thinking (output ≥ 32768) and validator
  `claude-haiku-5-5` `high`. Targets are planned, not live. **Superseded 2026-10-28 for the
  reliability lens, validators and advisors** by the model-assignment update under Q60.
- **Units:**
  - **T1 — queue revision (COMPLETE):** Q90, the Q57-Q60 forward lines, the Q87 planning overlay,
    Q91 and the router row. Source `114366b`; metadata `dfbeb29`; final assessment
    medium/`under_budget` at retained boundary `22132ad`.
  - **T2 — readiness (COMPLETE for decisions/evidence, 2026-10-23):** decisions (b), (d), (e) and
    (f) closed. (b) `host_plan_write` ask-gated for BOTH orchestrator and Planner, no no-ask
    exception; PM suggestions are messages, never plan writes. (d) all named model IDs resolve,
    evidenced by THREE owner-reported host `opencode models` runs: Go pool plus
    `openai/gpt-6.1-sol` (+ -fast, -ultrafast), `openai/gpt-6-luna` (+ -fast), and the Google
    models `google/gemini-flash-latest`, `google/gemini-4-argon`, `google/gemini-3.8-flash`;
    shared-pool variants exist but are not the named providers. (e) `minimax-m3` is excluded
    fail-closed from EVERY native review seat until the hang is proven absent; R3 has no
    confirmed seat, `minimax-m3.1-flash` is not promoted without session/hang checks, and T3d
    chooses from `claude-sonnet-5-5`, `minimax-m3.1-flash`, `muse-spark-1.3-contributor` or
    `step-5-preview`. (f) actor slices T3a-d, each atomic across `opencode.json` task
    permissions, guard `ROUTE_STAGES`/helper lists, route skills and its own `WORKFLOW.md` lines,
    with no owner size exception and no intermediate guard-denies/skill-allows state. Host-tool
    built/tested, session and independence checks remain future implementation gates, NOT
    completed by T2.
  - **T3a — orchestrator slice (T3a1 and T3a2 COMPLETE, high risk):** T3a1 bounded the
    plan/test tools and ask-gated `host_plan_write` across the three policy surfaces plus
    orchestrator `WORKFLOW.md`; source `b89f5a0`, 11 paths, 400 authored changed lines / 48,326
    bytes; 77 focused tests plus Bun controls; native review `review-1ca5500bc130a1cf` (target
    sha256:3bb686d938a115b6330bb81f9da519f06bab7c2562e74642e79ab4c5a6e6f271) approved, four
    lenses acknowledged, authority burned; three informational/non-blocking reviewer claims
    recorded below, no correction opened. T3a2 added review-dispatch ENFORCEMENT, not actor
    migration, at source `77ef08a` with approved lineage `review-bff8f73a89ebffa5`; four
    WARNINGs are deferred (below).
  - **T3a1 reviewer claims (informational/non-blocking; deferred follow-up, not endorsed or
    implemented):** R4-1 resilience WARNING `verify-workflow.sh:2809-2817` (proof `:2836`) —
    `host_test_run` has a grant sweep excluding only orchestrator but `host_plan_write` has no
    equivalent verifier/Python/Bun sweep, so future non-orchestrator not-deny plan grants would
    pass gates; existing PM plan-write asks are intentionally preserved by source scope. R4-2
    resilience SUGGESTION `tests/test_review_pipeline_permissions.py:709-715` — `run_controls`
    skips only `PermissionError`, and missing Bun falls back to `'bun'` and raises unhandled
    `FileNotFoundError` instead of skipping. R2-001 readability SUGGESTION
    `global-config/prompts/gentle-orchestrator/overlay.md:57` — "narrowly defined, pre-registered"
    `host_test_run` qualifier names no registry, authority or allowed-test list, so maintainers
    cannot determine the permitted set from the contract alone. `host_test_run` remains inert
    until the host tool ships. No `minimax-m3.1-flash` promotion is attached to T3a1; that
    substitution belongs to T3.0, not T3d.
  - **T3.0 — model and role assignment (PLAN COMPLETE; source PLANNED, high risk):** the tracker
    holds the complete current-source-vs-target seat table, variant mechanics, fallback fix graph,
    12-lens advisor mapping and per-slice AUTHORED ESTIMATES (not measured). Atomic subunits, each
    carrying config, matching verifier edits, digest pin and exact tests in one commit, in this
    order: T3.0.1 `q90-t30-variants-u1`; T3.0.2 `q90-t30-core-seats-u1`; T3.0.3a
    `q90-t30-pm-u1`; T3.0.3b `q90-t30-judges-u1`; T3.0.4a `q90-t30-fallback-writer-u1`;
    T3.0.4b `q90-t30-fallback-closure-u1`; T3.0.5a `q90-t30-review-risk-resilience-u1`; T3.0.5b
    `q90-t30-review-readability-reliability-u1`; T3.0.5c `q90-t30-review-refuter-validator-u1`;
    T3.0.6a `q90-t30-advisor-design-map-u1`; T3.0.6b `q90-t30-advisor-deps-map-u1`; T3.0.6c
    `q90-t30-advisor-testing-map-u1`; T3.0.6d `q90-t30-advisor-security-map-u1`; T3.0.6e
    `q90-t30-advisor-integration-map-u1`; T3.0.7a `q90-t30-advisor-scope-ux-u1`; T3.0.7b
    `q90-t30-advisor-data-u1`; T3.0.7c `q90-t30-advisor-performance-u1`; T3.0.7d
    `q90-t30-advisor-concurrency-u1`; T3.0.7e `q90-t30-advisor-resilience-u1`; T3.0.7f
    `q90-t30-advisor-bug-hunt-u1`; T3.0.8 `q90-t30-escalations-u1`; T3.0.9
    `q90-t30-integration-audit-u1`. Each ID appears once here; each depends on its predecessor and
    the tracker holds the exact prerequisites. First prerequisite: close the pending `77ef08a`
    metadata slice by review or owner boundary. No `agent-sandbox-integration` dependency; the
    existing current actor owns advice until T3b and NO Planner permission is preinstalled. The
    owner mappings still listed as pending in the tracker must be settled before the affected
    source slice.
  - **T3.0 Kimi removal (`q90-t30-kimi-removal-u1`, owner-directed 2026-10-24):** five Kimi
    primaries and the DeepSeek maintainability-post remapped to MiniMax/Qwen/Ling with the exact
    variants; readability unchanged; inactive Kimi exact policy removed and three dormant
    completeness policies added. Prerequisite: T3.0.1 staged boundary and pre-advice; consumer
    variant support, model availability, M3.1 hang/session/Go allowance and runtime remain
    UNVERIFIED gates. Correction round 1/1: the initial fallback detector did not prove target
    values (source/target control vacuous), so it is corrected and now also scans
    `systematic.jsonc` read-only; the corrected live scan finds zero executable Kimi references.
    Initial RED 7 / GREEN 84 remains HISTORICAL INITIAL, not strengthened-detector evidence.
    SOURCE COMPLETE at implementation commit
    `ee2dab0f2c24f3daaf34bf50ba4633557fbf1b19` (8 paths; independently counted 587 authored
    lines = 555 additions + 32 deletions; host commit confirmed 555/32; verifier session
    `ses_e913c44faffeUx5Yfi8UYWMLav`, verifier-reported latest snapshot
    `6661e88c45c9f8f3be1b07e718a3c2bd66cc6286` (parent `decd167`; not present in this checkout);
    writer raw patch 51,008 bytes,
    NOT independently verified after the exact refusal `argv item contains shell metacharacters`
    was not retried). Exact implementation assessment: status 0,
    `gentle-ai.review-assessment/v1`, risk medium, reason `configuration_change`
    (`global-config/opencode.json`), `under_budget`, 8 paths / 587
    lines, `consumed=false`, `review_due=false`, candidate base
    `decd167b8b01e0d4fcd41653840f817d607c7859` retained as the last reviewed boundary; it
    approves, advances and closes nothing and starts no lineage. V1-V4 are CLEARED. Latest
    independent execution:
    22 tests (14+8), 0 failures/errors/skips; the earlier 88-check result is historical.
    `aft_inspect` is PARTIAL; `tests/test_model_independence.py:72:58` optional
    `specialist.group` is recorded/inferred pre-existing, with no overall clean claim.
    `review-642f4745d7f6d6fe` is owner-designated SUPERSEDED, not approved or closed. Owner
    decision 2026-10-24: native review runs AFTER owner deploy, so reliability uses
    `opencode-go/minimax-m3.1-flash`; deploy/restart were NOT performed, all
    runtime/consumer/model-availability/M3.1 gates remain UNVERIFIED, and `WORKFLOW.md` policy is
    unchanged. Source assignments only: reliability + `asi-review-reliability` MiniMax `xhigh`;
    integration-pre MiniMax `high`; integration-post/testing-post Qwen default with `variant`
    OMITTED; maintainability-post Ling default with `variant` OMITTED; readability Muse `high`
    unchanged; future `advisor-ux-pre` MiniMax `high` only when created at T3.0.7a; inactive
    Kimi exact fallback removed and evaluator exclusions preserved. The five seats the owner
    called `live` are source assignments only because deployment was not performed. RDD is
    enabled/global; correction counter remains 1/1. This metadata closure is class
    `documentation` under the simple-docs allowlist (route `workflow-odd-secure`) and changes
    exactly this tracker, `docs/TODO.md` and `ROUTER-LOG.md`; the PM owns the commit. Q90 remains
    IN PROGRESS.
  - **T3.0 normal-row drift + validator migration (`q90-t30-advisor-drift-u1`, owner-directed
    2026-10-24; CLOSED):** six normal WORKFLOW advisor rows aligned to canonical config; both
    validators `opencode-go/claude-haiku-5-5` `high`; verifier `ling`/`claude` families and Ling
    absent-only target. One writer, targeted tests, no advisor and no independent verifier under
    an explicit THIS-unit owner cost override (not simple docs, not a standing waiver). RED is
    corrected to FIVE q90 + one model-independence + one variants = 7 failures of 75, 0
    skips/errors (the earlier "four q90" was wrong); GREEN 75/75, 103 Bun controls; JSON validity
    and `bash -n` exit 0; full pin
    `41100b1b1896d808ca5b49f0db2edf5470db5f402dfe2d0314724a9a80e07b61`. Implementation commit
    `6ff16915407c39f2ca980339d30ed6907e2ee536`: 11 paths, 229 authored lines (213 additions / 16
    deletions), full range 41,948 bytes; the frozen writer receipt is distinct at 225 lines /
    41,473 bytes, and the committed diff carries the owner-explained Magic Context 0.49.20 / AFT
    0.62.0 pin substitutions that the frozen delta excludes (owner-attributed auto-update
    behaviour, not unit scope; not independently proved). Original assessment: base
    `d14e83f90a4f044e5b42b268fd47eec8c4ee96d8`, `committedOnly=true`, risk `high`, 229 lines / 11
    paths, `consumed=false`, `review_due=true`. Acknowledged lineage `review-ef3ab1c9aad86044`:
    four lenses APPROVED, authority burned, target sha256 `7e9e7564…`; lens evidence is
    owner-supplied 2026-10-24 and the PM observed the stopped `v9` status with
    `target_already_acknowledged` (the PM did not dispatch lanes, consent or acknowledgement).
    Deferred nonblocking findings `R3-UNSCOPED-PLUGIN-UPGRADES` WARNING and `R4-001` SUGGESTION;
    no correction opened. Static PASS PARTIAL (existing optional `specialist.group` diagnostic at
    `tests/test_model_independence.py:75:58`, Bash 0, six paths without LSP, no TS root; inferred
    pre-existing, no all-clean claim). Deploy/restart NOT performed: owner-reported live config
    still uses `minimax-m3` on `review-validator`, `asi-review-validator` and
    `advisor-testing-pre` until deploy (not PM-observed); runtime, full verifier, plugin load and
    M3.1 acceptance remain UNVERIFIED. Unit source+review CLOSED; Q90 remains IN PROGRESS.
  - **T3.0 fallback exact-policy repair (`q90-t30-fallback-repair-u1`, owner-directed
    2026-10-24; implementation committed and assessed):** mechanical verifier repair inside T3.0,
    not a new planned unit. Deleted the inactive exact source keys
    `opencode-go/mimo-v2.6-flash` and `opencode-go/minimax-m3` (their catalog entries, target refs
    and evaluator exclusions remain) and added `opencode-go/claude-haiku-5-5` with the same
    two-target deepseek-max / openrouter-default chain and capabilities as
    `opencode-go/minimax-m3.1-flash`. The two validators are the only agent assignments for
    Haiku; the removed identities had zero agent assignments. One implementation writer, no
    pre/post advisor and no independent verifier under an explicit THIS-unit owner ceremony
    override (a recorded deviation, not simple docs and not a standing waiver). New focused test
    `tests/test_q90_t30_fallback_repair.py`: delegated RED `Ran 8 tests` with `failures=4` on the
    old policy (the three owner diagnostics plus the accepted-control failure); final combined
    exact command `python3 -m unittest tests.test_q90_t30_fallback_repair
    tests.test_q90_t30_kimi_removal tests.test_model_independence tests.test_model_variants`
    reported `Ran 60 tests in 0.583s`, `OK`, 0 skips — focused 8 plus related 52, so the focused
    module is NOT part of that 52 (the earlier wording that read 52 as including it is corrected).
    `python3 -m json.tool` printed full normalized valid JSON without error; `git diff --check`
    and `py_compile` reported success. Numeric exit-0 statuses were NOT exposed and are delegated
    success inferences, not independently observed by the PM; no exit code is invented. The full
    verifier was NOT run; no deploy, restart or runtime claim. Implementation commit
    `5697f72b671c05dc94fac955bb9450a75aa37995` on `chore/multi-agent-v2-phase1`: 6 paths, 334
    additions + 26 deletions = 360 authored changed lines, 26,793 raw patch bytes (immutable
    readback `run54d52f7cb8af387f1cbb44f16c3bfbf7`, base `81c5ef5...`, head `5697f72...`,
    SHA-256 `e9d57ecb7383f050ebdb8d04261a9a889b887207cff35349ace43f691177d297`). Implementation
    assessment: status 0, `gentle-ai.review-assessment/v1`, `baseRef=81c5ef5...`,
    `committedOnly=true`, risk medium, reason `configuration_change`
    (`global-config/rate-limit-fallback.json`), 6 paths / 360 lines, `consumed=false`,
    `review_due=false`, `under_budget`; it approves, advances and closes nothing, and the last
    reviewed boundary is RETAINED at `6ff1691...`. PM first host `aft_inspect` over the 6 paths
    was PARTIAL: Python 0 errors / 0 warnings; JSON and four Markdown paths have no producer — no
    all-static-clean claim. Metadata closure: exactly one owner-authorized metadata-only writer
    for this same unit, class `documentation` under the simple-docs allowlist, confined to the
    tracker, this file and `ROUTER-LOG.md`; it is separate from the implementation's THIS-unit
    cost override and is not a correction (`correction_rounds_used=0`, unchanged). The PM owns the
    metadata commit and the post-commit metadata assessment (owner-requested at
    `baseRef=5697f72...`, `committedOnly=true`; the result is not predicted here). Owner verifier
    must be RE-RUN; deployment and native review remain PENDING/UNVERIFIED. Q90 remains IN
    PROGRESS; no new planned unit is added.
  - **T3.0 PM reassignment (`q90-pm-reassign-u1`, owner-directed 2026-10-24; COMPLETE, source
    `455a769219795e57769488210ee89ba8d67ac63f`):** both PMs `opencode-go/glm-5.3-flash` `high`;
    identical Qwen-high then cross-provider Gemini Flash agent chains (variant absent, no DeepSeek);
    shared GLM policy unchanged; exact verifier seat gate plus focused tests. 15 paths, 382 additions
    + 18 deletions = 400 authored lines, 73,737 raw patch bytes broker-measured. Prior executed
    evidence, not rerun by the metadata unit: independent verifier `ses_e9016b1f1ffeuBzEZnVD4LZq1V`
    ran 149 tests with 0 failures/errors/skips; correction writer `ses_e901223deffeqiZY7yeVugLvri`
    ran 48 targeted tests with 0; both JSON files valid, `bash -n` passed, verifier/pin `89ec3b2b…`.
    Owner-supplied lineage `review-f6f31e924064dec0` four lenses APPROVED, acknowledged, authority
    burned; the PM observed terminal `v9` status action `stop`, `not_replayable`,
    `target_already_acknowledged` and dispatched no lanes/consent/ack. Deferred informational
    findings exactly `R2-001`, `R2-002`, `R3-PM-SEAT-MISSING-TEST`, `R4-1` WARNING, `R4-2` WARNING,
    `R4-3`; no correction reopened. First-pass `aft_inspect` PARTIAL (no all-clean claim).
    Deployment/restart PENDING: owner reports live PMs still Sol; not independently
    runtime-verified. Metadata commit and post-commit assessment belong to the PM envelope.
    Q90 IN PROGRESS; no new planned unit.
  - **T3b — Planner slice (`q90-t3b-planner-u1`, owner-authorized 2026-10-24; SOURCE STAGED, NOT
    COMMITTED):** adds `planner` (`openai/gpt-6.1-sol` `high`) and `planner-evidence`
    (`openai/gpt-6-luna` `medium`), and `planner` only to the orchestrator, `pm-odd` and
    `pm-systematic` task maps. The Planner has the two ask-gated fixed acts `host_plan_write` /
    `host_gate_verdict`, `host_task_mark` denied, no writer/lens dispatch, and a deny-default task
    map limited to the defined pre/post advisors (including Gemini), `planner-evidence` and
    `explore`. `planner-evidence` is facts-only, read-only, task-denied and memory-write-denied.
    Verifier uses narrow `planWriterAgents`/`advisorDispatchAgents` sets, not `coordinatorAgents`;
    no guard, `ROUTE_STAGES`, overlay, embedded prompt, ledger, assembler or prompt-SHA change.
    Docs add the planned Planner handoff and Gate 1/Gate 2 ownership; the pipeline is SOURCE-ONLY
    and NOT installed, deployed or live, and current PM runtime ownership remains until deferred
    integration. Gate 2 is after post-code advice and the orchestrator's raw lens evidence and
    BEFORE the PM completes or ticks the unit. Both verdicts are technical only, never delivery.
    Deferred Q90-D1 prompt reduction/externalization is AFTER the PM layer becomes active, not an
    immediate prerequisite, and was not performed. Owner decision 2026-10-24 closes
    `455a769..416f289` metadata by OWNER DECISION, NOT native review; reviewed boundary `416f289`.
    Luna/Tiny (`general`, `jd-fix-agent`) sharing is an owner-accepted exception. Prior frozen
    results `30f00ac7...` and `ac28216d...` were rejected, uninstalled and not reused; the prior
    writer's TDD ordering deviation (tests executed after source, not pre-source RED) is recorded.
    This unit ran RED before source (missing agents and verifier block), then 7 focused Planner
    tests and the 204-test required regression all passed with no skips. ONE writer, one later
    independent `gentle-ai-verify`, NO pre/post advisors and ONE correction remain the owner's
    ceremony; THIS-CANDIDATE review-size exception is up to 700 authored lines / 102,400 raw
    patch bytes / 46,080 per file. Tracker backfill is delegated to the orchestrator later because
    `odd/tasks/**` is protected; the owner-supplied 1,015-line whole-file `host_plan_write`
    replacement (revision 0) was NOT invoked or written. Mirror write/readback is UNIMPLEMENTED
    and was not read; commit, independent verifier, correction decision and assessment are PENDING.
    Recovery (2026-10-25, NOT a correction; counter 1/1): verifier `ses_e8f8163b2ffeZzejGDd7pN25jQ`
    ran 204 tests OK / zero skips with V1/V2 FAIL; formatting-only rewrap accepted; `85f84ca`
    transitional OWNER-CLOSED; tracker backfill/Q90-D1 deferred; deployment NOT performed; mirror not read.
    Advisor-selection revision (2026-10-25, owner directive; PM unit `q90-t3b-advisor-selection-u1`):
    the planner prompt first bullet is replaced with task-class/impact selection — docs/metadata and
    tiny/passive units take no advisor; medium code takes the single surface advisor; high/normative
    takes one per affected surface, at most three, from different model families where consequential;
    Gemini advisors only when the external lane is active (currently PLANNED, so none);
    `planner-evidence` only when the planner cannot establish needed facts through its own reads; the
    plan records why each advisor was selected or skipped; a missing required advisor stops with
    `BLOCKED`. The RAW-output/no-summary clause is repealed everywhere by owner ruling and the
    `RAW output` test needle is removed with it. Implementation commit `1a22a93` on
    `chore/multi-agent-v2-phase1`; assessment medium/`under_budget` at boundary `707ee925`,
    `review_due=false`, boundary retained. Residual for a later normative follow-up: `WORKFLOW.md:179`
    and `docs/specs/pm-handoff.md:25-27` still describe the every-advisors + RAW-output planner
    behavior.
    Q90 remains IN PROGRESS.
  - **T3c — PM slice (PLANNED, high risk):** permission-only drop of relay/advisor dispatch after
    the T3.0 model migration; no model/fallback work deferred to T3c; same three surfaces plus PM
    `WORKFLOW.md` lines.
  - **T3d — residual audit (PLANNED, high risk):** remaining nonduplicated fallback/routing audit
    only; no model or fallback seat work already delivered in T3.0. M3.1 session/hang/Go-allowance
    acceptance is still required before its promotion goes live. `minimax-m3` stays excluded from
    EVERY native seat. Same three surfaces.
  - **T4 — verifier (PLANNED):** new-agent/model/tool checks and digest re-pin, after ALL T3a-d
    slices.
  - **T5 — mirror and owner restart (PLANNED):** after T4.
  - **T6 — release (PLANNED):** behavioral probes and trial metrics, after T5 and the owner
    restart.
- **T1 evidence (2026-10-23):** source `114366b35651316e00c972f71f723b7804fcae4c`; metadata
  `dfbeb296af708f02151d7444d8d76431606abff6`; source receipt 206 authored lines / 25,263 bytes /
  generated-binary [], PM factual readback accepted, correction 1/1. The SOURCE assessment at
  boundary `22132adc686629cceaa7b32e469c5ec10d009e2a` was medium/`under_budget`,
  `consumed=false`, `review_due=false`, 6 cumulative paths / 563 lines — cumulative source slice,
  NOT this unit's 206 lines and NOT the final metadata statistics. Final PM assessment completed
  medium/`under_budget`; boundary `22132ad` retained. This is not native review or approval.
- **T3a1 evidence (2026-10-23):** source writer `ses_e9572b051ffexBxZRVrDekeEtA`; pre advisors
  security `ses_e957e891bffeVQZBnoMD7HKtyq` (Sol) and integration
  `ses_e957e890effeymwKzrfR3yBr7m` (Kimi); independent verifier
  `ses_e9562bcafffeOQNeIGCxxCnel4` (Sol) executed 77 tests plus Bun controls and prompt/digest
  checks; post advisors `ses_e9562bccdffeexMrjlOz20JrPa` (security) and
  `ses_e9562bcc4ffeZ3GFFnyZBf71BD` (integration) before source commit; correction rounds 0.
  Assembled orchestrator prompt 419 lines / 61,050 bytes SHA-256
  `0cf8da259010ca402320756ef19aaa148b9706d8c93f31a535cd97684b767838`; verifier SHA-256
  `9b10a8bee1873fd7adc2e23ecd68fb9f0bd2edf5a41eb2cffdbe6dd9cc865c29`. First-pass static
  `aft_inspect` PARTIAL: seven diagnostics at unchanged Python sites (pre-existing, inferred), no
  static-clean claim. Full verifier, runtime load, live consumer and tool enforcement are
  host-only NOT run; no deploy. Readability attempt 1 was an incomplete-JSON transport refusal,
  attempt 2 admitted; the rejected artifact
  `.git/gentle-ai/rejected-results/review-1ca5500bc130a1cf/review-readability-1-42837fe6b897.json`
  is transport evidence, not a finding.
- **T3a2 evidence (2026-10-24):** four commits from `2173738`: `3b96708` enforcement source,
  `3069e33` owner advice, `cdf9056` two omitted-control expected-string corrections plus digest,
  and `77ef08a`
  post-escalation R4-1/R4-2 fix plus digest; final range four paths / 484 lines. Approved
  lineage `review-bff8f73a89ebffa5`, target
  `36776914a529bd3645a44d7532f8518cb3a9c7ec50fff49f8570d0cd10b259c2`, approved and
  acknowledged, authority burned; prior lineage `review-83d13326ee0004a8` escalated and is
  superseded, NOT approved. This was ENFORCEMENT only: `opencode.json` already granted the six
  `asi-review-*` lanes to the orchestrator and none to the PMs; no config/guard/skill/
  `WORKFLOW.md` change, and Q89 coordinator `host_plan_write` asks are preserved. Deferred
  WARNINGs (informational/non-blocking; no correction opened; owner-confirmed admitted results):
  `R3-MISSING_BUN_SKIP` reliability `tests/test_review_pipeline_permissions.py:908` — `run_script`
  lacks the Bun-absence skip present in `run_controls`; `R4-1` resilience same file `:920-930` —
  same Bun-absence class; `R4-2` resilience `verify-workflow.sh:2819-2828` — boolean false
  inconsistency (`hostPlanWriteGrantSweepFailures` reads false as grant, `reviewDispatchFailures`
  as deny); `R4-3` resilience `verify-workflow.sh:3460` — control/producer alignment for
  `<inherit/none>` is inferential. Source normal `correction_rounds_used=1` plus owner-authorized
  sentinel+pin fix (2026-10-23) and post-escalation R4-1/R4-2 fix (2026-10-23), neither opening
  a new advisor/verifier round. Final verifier digest `e76baed…`; full verifier, live plugin
  hooks and deployment remain UNVERIFIED.
- **Resolved decisions and standing gates (2026-10-23):**
  (a) RESOLVED: handover item 8 — advice is evidence, the gate verdict is the approval act
      (decision 6);
  (b) RESOLVED: `host_plan_write` is ask-gated for BOTH the orchestrator and the Planner, with NO
      no-ask exception; PM suggestions are messages, never plan writes. The companion design ask
      for no `ctx.ask` is rejected; the repository safety model stands;
  (c) RESOLVED: the PM dispatches no review lanes, so the `review-resilience` GLM and
      `review-risk` `qwen3.8-flash` seat collision is gone;
  (d) RESOLVED: all named model IDs resolve, per THREE owner-reported host `opencode models` runs
      on 2026-10-23. Go pool, OpenAI `openai/gpt-6.1-sol` and `openai/gpt-6-luna`, and Google
      `google/gemini-flash-latest`, `google/gemini-4-argon`, `google/gemini-3.8-flash`; the
      shared-pool `opencode-go/*` variants are not the named providers. Model-ID resolution does
      NOT prove seat independence;
  (e) FAIL CLOSED: `minimax-m3` is excluded from EVERY native review seat until the hang is
      proven absent. The owner states the repo holds no hang record (owner-attributed absence,
      no independent search claimed). R3 has NO confirmed seat; `minimax-m3.1-flash` is not
      promoted without session and hang checks. T3d chooses the replacement from
      `claude-sonnet-5-5`, `minimax-m3.1-flash` (after checks), `muse-spark-1.3-contributor` or
      `step-5-preview`. No seat is chosen here; SUPERSEDED 2026-10-23 by the owner model
      direction (item 7): `minimax-m3.1-flash` is the planned reliability/advisor target, subject
      to session/hang/allowance acceptance. The no-seat text is retained as history;
  (f) RESOLVED: actor slices T3a orchestrator, T3.0 model/role, T3b Planner, T3c PM, T3d
      residual. EACH actor commit changes the same three policy surfaces consistently —
      `global-config/opencode.json` task permissions; guard `ROUTE_STAGES`/helper lists; route
      skills — PLUS that actor's `WORKFLOW.md` lines. T3.0 atomic subunits also carry their
      verifier edits and digest pin. No owner size exception; no intermediate
      guard-denies/skill-allows state; any slice unable to remain consistent STOPS AND ASKS.
- **Genuine open choices:** the owner mappings still marked pending in the tracker (design pair,
  maintainability scope, optional v4-pro profile, qwen-max escalation shape, local Kinver opt-in)
  and M3.1 session/hang/Go-allowance acceptance. SETTLED RECOMMENDATIONS (a contrary policy needs
  separate owner authorization): judges stay fixed/no-fallback with verifier controls; PM keeps
  qwen for same-provider model-scope failure and fails closed on provider outage.
  `frontend-dev-premium` stays the unchanged read-only Sol design coordinator. The R3 replacement
  itself is no longer open: the owner names `minimax-m3.1-flash` for planning, with no clearance
  claim. Host-tool, session and seat-independence checks remain prerequisites, not owner decisions.
- **Order:** T3.0 model/role work FIRST (no `agent-sandbox-integration` dependency), then T3b
  Planner, T3c PM (permission-only), T3d residual audit, T4 verifier/digest, T5 mirror/owner
  restart, T6 behavioral probes/trial metrics. Host tools built/tested remain gates for slices
  that need them; T3a1/T3a2 already landed. The queue revision was the owner-authorized planning
  exception and enabled no tool.
- **Scope boundary (historical):** T2 was planning/evidence only; T3a1 and T3a2 have since
  landed; T3.0 planning is complete with no source. Phases 2-4 are external; the unmerged planner
  tier is only the Q91 placeholder. T3.0.1 is next, high risk; T3b follows T3.0 and owes
  pre-advice, post-advice, one independent verifier, ONE correction round and native review
  after commit.
- **Slice closure and boundary:** prior medium slice `22132ad`..`2f196b6` is CLOSED by explicit
  owner decision 2026-10-23; the boundary advanced to `2f196b6` BEFORE T3a1 source. That closure
  is not native review of the prior slice. The current native-reviewed source boundary is
  `77ef08af7c376386b24a62e26efc6809b9753bdf` (T3a2 lineage `review-bff8f73a89ebffa5`
  approved); T3.0.1 is next, then T3b; both remain untouched.

## OpenCode V2 upgrade (LIVE since 2026-10-31; V1 kept as rollback)
Trigger: OpenChamber 2.x requires OpenCode 2.0.15 or newer (OpenChamber v2.0.0 release notes).
Installed: OpenCode V2 2.2.5 is live on port 4097 (`secure-opencode-v2.service`), with V1 1.18.33
kept as rollback. Operating guide: `docs/upgrades/opencode-v2-operations.md`; one-time cutover
record: `docs/upgrades/opencode-v2-cutover.md`.

Verified facts (sources: https://opencode.ai/v2/docs/migrate-v1/,
https://opencode.ai/v2/docs/build/plugins/migrate-v1, npm):
- **V1 plugins do not run on V2.** Entry becomes `export default Plugin.define({id, setup(ctx)})`
  from `@opencode/plugin`, and hooks move to domains (`ctx.tool.hook("execute.before")`,
  `ctx.session.hook("prompt"|"context")`, `ctx.agent.transform`, `ctx.event.subscribe`). Dual-mode
  entries (`{...Plugin.define(...), server(){V1 hooks}}`) run on both V1 (1.18.29+) and V2.
- **Config:** V2 reads V1 config and normalises it in memory without rewriting files (`agent` →
  `agents`, `plugin` → `plugins`, `prompt` → `system`, permission arrays, `task` → `subagent`).
  `subagent_depth` and `compaction.prune` are dropped. `CLAUDE.md` is no longer read, only
  `AGENTS.md`.
- **TUI:** `tui.json` is auto-migrated to `~/.config/opencode/cli.json` on first V2 start. V1 TUI
  plugins need `@opencode/plugin/tui` entrypoints.
- **Native review on V2 needs gentle-ai v4.** v3.7.0 refuses it. v4 admits it only with the
  `gentle-ai.opencode-relay/v2-staged` relay, proven only on OpenCode 2.0.19 on macOS. When a
  review plugin refuses a call, later plugins' hooks are skipped for it.
- **Third-party readiness** (detail in `~/ai-workspace/OPENCODE-V2-PLUGIN-TASKS.md`):
  - **Systematic 3.21.0 is V1-only** (peer `@opencode-ai/plugin ^1.1.30`). This is a hard blocker,
    because the `ce:*` skills and agents depend on it.
  - `opencode-subagent-statusline` (issue #97), `opencode-sdd-engram-manage` (#52) and
    `opencode-plugin-auto-update` (#7) are not ready.
  - `opencode-usage-total`: not yet, inferred.
  - `@cortexkit/opencode-magic-context` needs upgrading to 0.44.4 and `@cortexkit/aft-opencode`
    to 0.58.2; both have V2 support.

### Q42. Port this repo's plugins to dual-mode (V1 + V2)

- **CLOSED 08/12/26 (Tier 2, superseded):** V1 is retired (Q184 S2 made the plugins V2-only). The rate-limit fork runs on V2 from the derived root (`vendor/opencode-rate-limit-fallback-mapped/src/v2.ts`, loaded by the live `opencode.json`; fallback proven live 07/12/26).

- **Reconciled 28/11/26 (git-checked):** PARTIAL: health-check, astra-sol, routing-guard, use-grep-tool dual-mode on main; fork V2 adapter (`8bc84e9`) unmerged.
- **Status:** PARTIAL. Done at source and deployed: `workflow-health-check.ts`, `astra-sol-upgrade.ts`,
  `systematic-routing-guard.ts`. Rate-limit fork: thin V2 adapter written and verified on isolated V2 2.2.0
  (forced 429 recovers on the fallback model; next turn restores the original) on branch `feat/v2-adapter`
  (`8bc84e9`) of `~/.config/opencode/plugins/opencode-rate-limit-fallback-mapped`; NOT merged or live (the live
  checkout is on `feat/fallback-resilience`). Gaps vs V1: no replay, stall/loop/empty-stop detection, subagent
  result hold or per-turn capability inference. The verifier reads only the fork's `src/config.ts` (`FALLBACK_EXCLUSION_SOURCE`) and the `plugin` entry path, and the branch leaves `config.ts` unchanged, so no verifier change is expected; re-run it after merging. The merge drops the named `RateLimitFallbackPlugin` export from `index.ts` (default `{id,setup,server}` only). `use-grep-tool.ts` (user-owned, outside the repo) is dual-mode as of 2026-10-29 (checks in `plugins/lib/use-grep-check.ts`, backup `use-grep-tool.ts.bak-20261029`, tests `tests/use-grep-tool`, verified on isolated V1 and V2).
- **Prerequisites:** Q41.
- **Description.** Each file exports `Plugin.define({id, setup})` plus `server()` with the
  current V1 hooks, so one file works before and after the switch:
  - `astra-sol-upgrade.ts` (`config` hook mutating `config.agent` and `permission.task`): becomes
    `ctx.agent.transform`, or define the `-astra` aliases statically in config.
  - `systematic-routing-guard.ts`: `chat.message` → `session.hook("prompt")`,
    `tool.execute.before/after` → `tool.hook(...)` (`event.input` replaces `output.args`;
    re-verify `output.output` parsing of child `ses_` ids), `command.execute.before` → command
    transform. Account for hooks being skipped after another plugin refuses a call (plugin
    order).
  - `workflow-health-check.ts`: `experimental.chat.system.transform` → `session.hook("context")`.
    Keep the `WORKFLOW_HEALTH_CHECK_PROBE` recursion guard.
  - Tests: stage-table assertions (Q03) run against both entrypoints.

### Q47. Cross-project and out-of-repo plugin work for V2

- **Reconciled 28/11/26 (git-checked):** Sandbox adapters merged to master (`refactor/p0-shared-tool-table`). Remaining local plugins: `~/ai-workspace/OPENCODE-V2-PLUGIN-TASKS.md`.
- **Status:** IN PROGRESS at source (2026-10-29), not installed. agent-sandbox-integration (branch
  `refactor/p0-shared-tool-table`, unpushed) now has V2 adapters for `sandbox-tools`, the routing guard,
  the reviewer relay, V2 config fragments, a nono profile, launcher, installer/rollback and a gated host
  fixture, all verified on isolated V2 2.2.0 (details: its `docs/upgrades/opencode-v2.md`). Delivery is
  manual (S17). Local plugins: `use-grep-tool` and the rate-limit fork are done (Q42); nono, codecast,
  herdr, auto-update, gentle-logo and `sdd-task-result-artifacts` remain in
  `~/ai-workspace/OPENCODE-V2-PLUGIN-TASKS.md`.
- **Prerequisites:** none to file.
- **Description:**
  - **agent-sandbox-integration owns** `sandbox-tools.ts` (about 40 `tool({...})` definitions →
    `ctx.tool.transform` with JSON Schema; `chat.params`), `reviewer-relay-transport.ts` and
    `lib/reviewer-relay-core.ts` (`event`, system/messages transforms, `tool.execute.*`) and
    `routing-guard.ts`. Add these to its TODO by name.
  - **Other local plugins** (nono, codecast, herdr, `use-grep-tool`, rate-limit-fallback fork,
    auto-update local build, gentle-logo, `sdd-task-result-artifacts`) are tracked in `~/ai-workspace/OPENCODE-V2-PLUGIN-TASKS.md`, with
    per-plugin tasks, verification and rollback.

### Q101. Multi-tier orchestration, Track A: tiers above OpenCode (Tiers 1-4)

- **Reconciled 28/11/26 (git-checked):** PARTIAL umbrella: closes with Q119-Q125.
- **Status:** PARTIAL (2026-11-08). Done: role definitions in `roles/` (OPEN-13), the `CLAUDE.md` role rewrite (OPEN-7), the Claude rules for advisor, delegation, watcher and session lifecycle (changesets applied). Open work is split into Q119-Q125 below; Q101 stays as the umbrella and closes when they do.
- **Prerequisites:** none. Independent of the sandbox and of OpenCode workflow changes (spec D16).
- **Source:** owner, 2026-11-04.
- **Description:** Build the tiers above OpenCode, per `docs/specs/multi-tier-orchestration.md`:
  - written role definitions for Tiers 1, 2, 2s and 4 in a versioned home (spec OPEN-13);
  - the `CLAUDE.md` rewrite replacing the advisory-only rule for Claude Code (spec OPEN-7);
  - the Paperclip spike, testing OPEN-10 first, then the Orca transport (spec section 12, item 1);
  - the Tier 3 prompt flow: Tier 2 drafts, the owner reviews and pastes (spec D12);
  - the usage ledger and a one-week baseline per subscription (spec section 10, OPEN-14);
  - the Jev input-size check (spec section 9);
  - the Jev plan-comparison gate and the advisor step before delegation (spec D17, D18, section 9);
  - the per-role wording of the minimality principles (spec D19, section 14).

### Q119. Paperclip spike through REST API and UI only (Track A; spec section 12 item 1)

- **Owner 28/11/26:** KEEP, PARKED until the paused unrelated projects resume. The two workflow repos are only the directly linked pair; other projects are paused while the workflow is set up, and Paperclip adds value (one board, budgets and cost across projects) once several run at once.
- **Owner decision (2026-11-10):** Paperclip should ultimately run as a user service (item 10). Owner answers 2026-11-10, verbatim: "1. No 2. Before apply 3. Yes approve both 4. Yes 5. Yes after review and when all sessions are idle 6. Discard  7. Yes 8. Yes allow, does not need to ask, 9. Keep them 10. Ultimately should be a user service 11. Yes"
- **Status:** PLANNED. **Prerequisites:** none. Runs in parallel with all OpenCode 2 work. **Source:** owner, 2026-11-08.
- **README review DONE (2026-11-11, D13; read-only clone of github.com/paperclipai/paperclip at `d9d5958`, nothing run; Tier 2 spot-checked telemetry, adapter restriction and the HTTP allowlist):** built-in systemd user unit (`paperclipai service install`), Node >= 24.11, embedded Postgres (port 54329), UI/API port 3100, data under `~/.paperclip`, `PAPERCLIP_BIND=loopback` by default. D21 fit: restrict to `PAPERCLIP_ADAPTERS=[{"adapterType":"http"}]` (other types rejected at agent creation; heartbeat-time enforcement for existing agents UNKNOWN); the `http` adapter POSTs each heartbeat to a bridge, which would ask Orca to launch; agents report back over REST with agent keys (issues, comments, cost-events with `billingType` and `costStatus: unpriced`). Budgets and approvals are enforced in code, but only for runs Paperclip dispatches. Surprises: telemetry and the announcements feed are on by default; `local_trusted` mode has no API auth on loopback; the HTTP adapter refuses loopback targets unless `PAPERCLIP_HTTP_ADAPTER_PRIVATE_ENDPOINT_ALLOWLIST` is set; `*_local` adapters default `dangerouslySkipPermissions`/bypass to true (moot when disabled); quota reading needs subscription credentials stored in Paperclip; onboarding seed defaults to `claude_local`; fast release cadence, pin a version. Next: owner decision on install shape and auth mode; spec the bridge (Paperclip http adapter -> Orca launch).
- **Bridge spec DRAFTED (2026-11-11):** `docs/specs/paperclip-orca-bridge.md` (bridge between Paperclip's http adapter and Orca `worker-start --run`; agent map for opencode2, codex, claude, with antigravity owner-driven only). An Antigravity parallel plan (owner-pasted, read-only) was checked against the files and folded in (spec section 9): the bridge is the only Paperclip REST client, so agents hold no Paperclip key and this supersedes the README-review note that agents report over REST; no raw `orca terminal send` dispatches; a watch cursor kept on disk; the completion signal is an open decision because sandboxed masters cannot send `worker_done`. Phases, in order: (1) owner install, alongside (2) the Orca gap fixes (the `dispatch-worker.sh` retain fix and dispatch-id check, a watch cursor, the completion-signal decision); then (3) bridge inbound, once the `dispatch-worker.sh` fix is in; (4) bridge outbound, once 2 and 3 are done; (5) one real task across two repositories, once 1 and 4 are done. Every `scripts/**` unit gets a Codex review with a SECURITY section, then the owner commits it. Codex review (2026-11-11): FLAWS_FOUND on ab17ee7 (33 claim verdicts; HIGH: existing non-http agents still run when their adapter is disabled, so an audit and quarantine is needed before start; the bridge needs a dedicated company board identity, because the cost API refuses another agent's costs; forged or replayed wakes need assignment binding and dedup; a dead handle must not start a duplicate master). The first Codex session's patch was lost in delivery; a recovery Codex rewrote the spec (410 lines, S1-S16 across the five phases, a SECURITY section), and Tier 2 spot-checked the three source-backed HIGH claims in Paperclip d9d5958 (agents.ts:1883-1885, http/execute.ts:11,40-50, costs.ts:195-198). **Owner decision (2026-11-12, verbatim):** "I approve the spec and the advised options for the 3 questions" (bridge in `scripts/`, Python stdlib; assignment and comment wakes only; sync split by direction). Spec APPROVED. Next: phase 1 (owner install and hardening) and phase 2 (Orca gaps) can start in parallel.
- **Description:** Download Paperclip, review its README (D13), disable its local CLI adapters (D21, OPEN-10) and record tickets and cost-events for one real task across two repos with Orca launching every agent. Define the Paperclip issue fields and who keeps them in step with the repo trackers (D14, OPEN-5). Confirms or kills spec sections 7 and 10. Read-only on the repos; the install location and the Paperclip attach path need an owner decision before any nono change.
- **Owner decisions (2026-11-08):** (1) OPEN-6 provider terms: an agent prepares a cited per-provider summary and the owner decides and signs; owner's working belief, to be checked against the quotes, is that only Google prohibits direction by another agent; a silent clause is not permission. (2) Attach path: host-side only (Orca launches Tier 5; Paperclip reads published state or a host-side bridge calls its REST API; Paperclip never launches or attaches to a CLI); no nono profile change and no sandbox-to-Paperclip access; the OPEN-11 Engram probe runs separately, read-only, and any profile change is a later owner decision. (3) Install location is deferred until the README review says which options are real; the README review (download, S36/S44) starts now and is read-only.

### Q120. Usage ledger and one-week baseline per subscription (Track A; D6, D25, OPEN-14)

- **Status 04/12/26: DONE.** U4b merged to `main` at `9d90666` (owner): `agy /usage` quota source, `quota_thresholds` in `check`, `scripts/usage-ledger.thresholds.json` (70/90; month 80/95). Codex D43 two rounds, APPROVE `msg_2fc4dde9487a`. Carried non-blocking: `.15g` display for a float just under a threshold; symlink test uses an absolute path.
- **Reconciled 28/11/26 (git-checked):** Code merged (`d57becb`). Baseline week ends 29/11/26; then set thresholds. `docs/q120-u4b` pending.
- **Status:** CODE MERGED (2026-11-20, U1-U4a at `d57becb`); live baseline week 2026-11-23..29 pending, thresholds wait for it. Worktree `~/ai-workspace/worktrees/workflow_optimisation/q120-usage-ledger`, branch `feat/q120-usage-ledger` from workflow `main` `cd0f84d`. Steps: Tier 2 initial plan with Opus review (advisor ladder trigger 3), Codex spec (D1), then a workflow master. Was: IN PROGRESS (2026-11-20, owner: "progressing with q120"); was: PLANNED. **Prerequisites:** none. **Source:** owner, 2026-11-08.
- **Description:** Metering first (D6 makes feasibility a gate). Build the ledger in `workflow_optimisation`, capture a one-week baseline (7 consecutive local dates) per subscription, and feed the numbers to Q103 and Q112.
- **Owner decisions (2026-11-08):** (1) baseline runs one week, not one day, because usage differs by weekday; thresholds wait for it. (2) Ingest `opencode.db` for what it covers; Sol is moving out of OpenCode (external review) and Luna's use is low, so the OAuth blind spot is accepted for the rest; the planner and `gentle-ai-verify` seats are on Sol today and need a new model when it moves (queue separately; Q99 assumes Sol on the verifier). (3) Threshold authority: an agent prepares the usage review with evidence and the owner approves any limit in the daily review of the work; no limit changes without it.

### Q121. Tier 3 prompt flow (Track A; D12)
- **Status 10/12/26: CLOSED (superseded by Q186).** Tier 3 now runs through Orca (`roles/tier-3.md`, Tier 2 sends the brief to the agy terminal); Q189 routes advice to it.
- **Status:** PLANNED. **Prerequisites:** Q120 (baseline) for sizing; the role files in `roles/` already exist. **Source:** owner, 2026-11-08.
- **Description:** Tier 2 drafts, the owner reviews and pastes. Define the draft format, where drafts are stored, and how the result returns to Tier 2.

### Q122. Jev input-size check, plan-comparison gate and advisor step before delegation (Track A; D17, D18, section 9)
- **Status 10/12/26: DONE (plan comparison).** `scripts/plan_compare.py` (`0a650a9`), input-size check included. Calibration (owner consent 10/12/26; `docs/calibration/q122-*`): 6/6 agree at 0.3 (4 real pairs all `read`, max noul 0.96-0.99; identity control 0.03). Any threshold 0.04-0.96 fits, so 0.3 stays; recalibrate when a real pair is judged `same`. Section 9 stage gates dropped: the lean route (Q182) has no Gates 1-2. Advisor step: `~/.claude/rules/advisor.md`.
- **Status:** PLANNED (partly delivered: the advisor triggers in `~/.claude/rules/advisor.md`). **Prerequisites:** none for the input-size check; the calibration run (spec section 12 item 5) sets thresholds. **Source:** owner, 2026-11-08.
- **Description:** Add the Jev input-size check and the plan-comparison gate to Tier 2; verify the advisor step is in the delegation path; run the calibration on past stages.

### Q123. Per-role wording of the minimality principles (Track A; D19, section 14)
- **Status 10/12/26: DONE.** Owner approved the existing wording in tier-1, tier-2, tier-2s, tier-4; "Pending owner review" removed.
- **Old status:** PLANNED. **Prerequisites:** none. **Source:** owner, 2026-11-08.
- **Description:** Apply the minimality principles to `roles/tier-1.md`, `tier-2.md`, `tier-2s.md`, `tier-4.md`. The OpenCode seats' wording is covered in Q102 and Q113.

### Q126. CodeGraph is read-only in worktree sessions (nono profile grants per-project `.codegraph` only)

- **CLOSED 08/12/26 (Tier 2):** the grant `$HOME/ai-workspace/worktrees/*/*/.codegraph` is in the sandbox source profile (`nono/profile/opencode-v2-secure.json:83`) and the live profile. V1 profile part obsolete (V1 retired). Workflow verifier check dropped: the workflow verifier reads no nono profile today, and the profile belongs to the sandbox repo. Optional follow-up for the sandbox repo: a broker test that pins this grant.

- **Reconciled 28/11/26 (git-checked):** Grant `68dfe8a` merged and proven. Verifier check missing. V1 profile part obsolete.
- **Status:** PROVEN, VERIFIER CHECK AND V1 PROFILE OPEN (2026-11-08). Grant committed in the sandbox repo (`68dfe8a`, on `master` at b2d904e), installed, and `secure-opencode-v2.service` restarted. Proof (dispatch `ctx_ae836ccfa892`, Q114 session in `q107-relay-roots`): one `codegraph_codegraph_explore` call with `projectPath` set to the worktree answered with no read-only error (157 symbols across 22 files; `releaseReservation` at `broker/src/service.ts:4992`, `LifecycleClaim` at `:2494`). The earlier "CodeGraph is unavailable (read-only DB)" did not reproduce. Note: the call needs `projectPath` set to the worktree. Open: a verifier check that the V2 profile carries the `.codegraph` grant, the same grant in the V1 profile if V1 stays as rollback, and worktrees outside `~/ai-workspace/worktrees` stay uncovered.
- **Evidence:** every worktree has a `.codegraph/` (made by `scripts/codegraph-ensure.sh`) and the MCP shows Connected, but `~/.config/nono/profiles/opencode-v2-secure.json` lists write grants per project `.codegraph` (lines 34-58) and none under `~/ai-workspace/worktrees/`. The tool exists (`codegraph_codegraph_explore`); the sandbox makes its SQLite DB read-only.
- **Description:** grant write on `.codegraph` under the worktree root in both nono profiles (check whether nono accepts a glob or needs `register-project` worktree-root mode, D36), then prove with a worktree session that `codegraph_codegraph_explore` answers. Add a verifier check that fails when the worktree root has no `.codegraph` grant.

### Q102. Multi-tier orchestration, Track B: OpenCode workflow narrowing and sandbox changes
- **P1e (2026-11-16):** sandbox master `term_e4833801…`, worktree `reaper-churn`, branch `feat/q102-p1e-advance-consent` from `cea9a19e`. Plan rev2 Gate 1 PASS (on `refs/odd/feat/q102-p1e-advance-consent`): gentle-ai cannot take consent in advance, so the broker keeps an owner-only record keyed (project, owner-declared change label, end-of-day expiry), label bound at `chainCreate`, consumed in `buildReviewStartOp`. Units: t2 consent store (dispatched `ctx_b1f99c78f5f7`), t3 consume/void/expiry, t4 native review on the stage clone (own plan). Accepted residual: a same-label Gate-1 escalation voids consent only via an explicit `reviewConsentRevoke`; end-of-day expiry bounds a missed call.
- **P1b (2026-11-13):** dispatched to a fresh master (`term_594b1b21`, `ctx_c54109262e22`) through `pm-odd` with its own writer. Planner Gate 1 = ESCALATE (msg_7f0f28b21cb8, plan r2 `3499cae`, gate `5a5d99b`): ratified D3 option B is guard-incompatible, because `clone` is an execution-bearing subcommand, so `hardenGitArgv` calls `assertRepositoryLocalConfigSafe(cwd)`, which fails closed when the cwd (the clone parent) has no `.git` (`broker/src/gitguard.ts:207,255-264,562-583`), and a caller `-C` is refused (`:230-233`); verified by Tier 2. **Tier 2 decision (D3 revision):** clone cwd = the canonical source repository root (the guard then checks the source repository's local config), target an absolute argv path, checkout and post-checks with cwd = the clone, no `gitguard.ts` edit, no `git -C`. The Planner re-issues Gate 1 on r3.
- **P1b Gate 1 PASS and size exception (2026-11-13):** plan r3 passed Gate 1; frozen writer result `6ab3bea2` (six allowed paths) is 861 authored lines / 44,862 bytes, over the 400-line cap. Master asked split (Option 1) or exception (Option 2) in msg_fdf84391cfad. Owner, verbatim: "Single slice". Option 2 sent to `term_594b1b21`: owner review-size-exception for the one coherent security slice, install approved, then Gate 2; commit stays with the owner. Risk carried: native review may refuse the candidate as `lens_context_budget_exceeded`. **Superseded (2026-11-13):** Gate 2 fixes grew the change to 1,243 authored lines (tracker commit `85b4fcc`; broker paths uncommitted); asked whether the exception still stood, owner, verbatim: "We should split". Master asked for a slice plan (about 400 lines each, own tests, sequential), Codex and owner commit per slice. **Split plan approved (2026-11-13):** five slices P (git adapter, contracts), A (clone materialisation), B (clone-aware runtime resolution), C (service composition and authority; carries the missing `ChainRecord`/`StageStatus` import at `service.ts:7180`), D (real-Git composition proof). Each proven in a standalone clone; staged with `git apply --cached` so the working tree keeps the rest; backups in the tracker `backups/` (ignored). Typecheck gap: `tsc --noEmit` fails TS2688 (no bun types). **Slice P COMMITTED** by owner as `76d3654` (+194/-3): Codex FLAWS_FOUND msg_6d830600543a (linked-worktree `.git` test, MEDIUM), fixed with a fixture repo, PASS msg_a00aa0d14f09. Note: `pm-odd` returned ROUTE_DISPUTED on the fix round, so a sandbox writer made it (routing follow-up). **Slice A COMMITTED** by owner as `4b08323` (+365): rebuilt on host, sha256 `6fe42dd3…` matched, 64/0; Codex PASS msg_99885ae8ac69 with one LOW advisory (`broker/src/review-clone.ts:373,380`, lstat/realpath errors escape without a `ReviewCloneError` phase; carry into slice B); Codex caveat: mock tests do not prove real-Git mode preservation or failure cleanup, so slice D stays required. **Native review consent (2026-11-13):** Tier 2 asked "Do you consent to two native reviews, slice P (`7758f0f..76d3654`) first and then slice A (`76d3654..4b08323`)?"; owner, verbatim: "Yes". Dispatched to the P1b master as `ctx_9a12b4a8dc32`. First attempt blocked (`managed_assets_outdated`; P range not addressable because assess evaluates base-ref..HEAD). Owner ran `gentle-ai sync --agent opencode`. **Slice A native review APPROVED** (`ctx_f8a29d4a5ff4`, lineage `review-0a278083658d5609`, medium, lens review-reliability, authority consumed). Informational warnings for slice B, all `broker/src/review-clone.ts`: R3-001 line 284, the reserved leaf is built from the raw `stateDir` while the postcondition (336, 380-382) needs `realpath(clonePath) == clonePath`, so a symlinked `stateDir` component refuses every time and leaves a reserved leaf; R3-002 lines 403-404, untested `GitGuardError` guard-phase, generic spawn-failure, `stderrTruncated` and null-exit branches; R3-003 line 399, `timeoutMs` (default 120000) forwarding unasserted. Plus the Codex LOW at 373,380. **Slice P native review not obtained:** a P-only candidate needs a registered project root with HEAD `76d3654` (separate clone + `host_register_project` + broker restart); consent for P remains unused. **Slice P CLOSED by explicit owner decision (2026-11-13)**, owner, verbatim: "Close p by decision". This closure is not native review of P; P is Codex PASS only, and its adapter is exercised by the native reviews of later slices (C composes it). Native-reviewed boundary for P1b: `4b08323`. **Slice B:** proof sha `4f100fb7` (197 lines); Codex FLAWS msg_f69c2e4717fd (F1 MEDIUM clone-prefixed `..` escaping to an approved root, `sdd-runtime.ts:616-620`; F2 LOW masked fixtures). Fix delivery through the sandbox failed three times (inline delta corrupt, pool 4/4, Q145); discard also refused by the same clean-proof check. **Owner override (2026-11-13):** Tier 2 asked "Do you grant that override for the slice B fix?"; owner, verbatim: "yes". Tier 2 wrote the fix in a host scratch clone: 55/0, 213 assertions, build OK, controls bite (no F1 guard 54/1; old fixture 52/3). Fixed slice B `cd67b16f` (+226/-7, `backups/q102-p1b-slice-b-fixed.patch`) staged by the owner with `git apply --index`; Codex re-review `ctx_78db21c7670a`. **Re-review FLAWS** msg_cdab2b826ba4: F2 closed, original F1 blocked, residual MEDIUM at `sdd-runtime.ts:620-631`, the alias `/srv/./state/review-clones/../../live` keeps its `.` segment past the raw-prefix check and resolves to the live checkout. Fixed (same override) with a segment walk before normalisation that refuses `..` once the path is at or inside the clone root; new regression test for the `.` alias on assess and status; ordinary `/broker/..` alias still accepted. Results 56/0, 219 assertions, build OK; mutation control (guard limited to raw prefix) fails only the new test (55/1); full broker suite 17 failures, the identical set at base `4b08323`. Fixed slice B `866aa618` (+242/-7, `backups/q102-p1b-slice-b-fixed2.patch`) awaits owner restage, then Codex re-review round 3. **Round 3 FLAWS** msg_d43b8f7a4bed (`ctx_5dd04e15f12e`): MEDIUM at `sdd-runtime.ts:628-633`, the walk compared lexical prefixes, so a symlinked prefix (`/srv/state-alias/review-clones/../../live`) never entered the root. Advisor (stuck rule, third round on one class): stop patching spellings and classify physically. Fixed (same override): `physicalStep`/`physicalPath` follow each existing component through `realpath` (ENOENT/ENOTDIR continue lexically, any other error fails closed); the configured root is matched in both lexical and physical form; the fallback uses the final physical position, so an aliased leaf with no `..` takes the clone branch and is refused as non-canonical. Table tests: symlinked prefix, symlink into the root then `..`, aliased leaf, symlinked configured root (with ordinary-alias control). Results 60/0, build OK; mutation control (lexical `join` in place of `realpath`) fails exactly the 4 symlink rows (56/4); full broker suite has the same 17 base failures plus one flaky gitguard test (`host-git-guard-u2.test.ts` https positive control, 3/3 pass alone, does not import sdd-runtime). Fixed slice B `fc0cfa8c` (+340/-7, `backups/q102-p1b-slice-b-fixed3.patch`) awaits owner restage, then Codex round 4 with the invariant stated. Retraction recorded in `CLAIM-RETRACTIONS.md`. **Round 4 FLAWS** msg_2979db96bf90 (`ctx_e32e1e375a26`): F3 MEDIUM `sdd-runtime.ts:656-669` (symlink inside a leaf, e.g. `<leaf>/out -> <live root>`, leaves the clone with no `..`); F4 MEDIUM `sdd-runtime.ts:571-575` (an outside link to that link crosses the clone inside one realpath). Residual limits (not findings): pathname races between classification, realpath and spawn; bind-mount and casefold aliases. Advisor (stuck, fourth round): drop the walker; gate ordinary resolution for assess/status on an exact allow-list and send everything else to the canonical clone branch. **Blocked on an owner decision:** ordinary resolution also accepts D36 worktrees under an approved root (`resolveProjectID`, worktree-aware IDs), and callers pass agent-supplied `projectDir`, so an exact-string gate on configured paths would refuse worktree reviews. Second retraction recorded. **Owner decision (2026-11-13):** Tier 2 asked "Do you accept assess and status refusing non-canonical paths to real projects (symlinks, trailing slashes) so that this rule can hold?"; owner, verbatim: "Yes, accept that narrowing". Round 5 fix (same override): walker and `physicalStep`/`physicalPath` deleted; assess/status reach ordinary resolution only for a string equal to a configured project path or a canonical path (realpath === input) outside the lexical and physical clone root; everything else takes the canonical clone branch. Stated assumptions (doc comment): broker-owned unswappable ancestors, no bind-mount aliases, case-sensitive namespace. New rows F3, F4, and narrowing (trailing slash, `/.`, `//` refused by assess/status, still accepted by `reviewModeStatus`; configured and canonical controls resolve). Results 63/0, build OK; mutation control (endpoint classification) fails all 8 escape rows from rounds 1-4 (55/8); full broker suite: the identical 17 base failures. Fixed slice B `5d8316c0` (+355/-7, `backups/q102-p1b-slice-b-fixed4.patch`) staged by the owner (hash verified). **Codex round 5 PASS** msg_73ee9295b1e2 (`ctx_381853fb3474`): no violating input class; F1-F4 and the round 2-3 aliases closed; canonical D36 worktree roots, configured `/broker/..`, other methods and the no-clone-root path unchanged. Assumptions (not findings, no worsening versus base): stable broker-owned ancestors between check and spawn, no bind-mount aliases, case-sensitive namespace. **Slice B COMMITTED** by owner as `7af946ce` (+355/-7, committed diff sha256 `5d8316c0…` matches the reviewed candidate). **Native review consent:** Tier 2 asked "Do you consent to a native review of slice B (`4b08323..7af946ce`)?"; owner, verbatim: "yes". First dispatch `ctx_856781c0518a` never reached the master (abandoned); re-dispatched `ctx_179cd41934a5`. **Slice B native review APPROVED** msg_51320304091e, lineage `review-2dcb2511d5d104a9`, medium, lens review-reliability, 362 changed lines, no BLOCKER/CRITICAL. Advisories (non-blocking): R3-001 WARNING `sdd-runtime.ts:654`, the clone branch checks containment against the lexical root and `rootReal` (:628) is unused there, so a symlinked state-dir ancestor refuses legitimate clones (same policy question as slice A R3-001); R3-002 WARNING `sdd-runtime.test.ts:1383`, the sibling-of-root case refuses at realpath, never reaching containment; R3-003 WARNING `sdd-runtime.test.ts:1565`, other-methods test asserts only the error class; R3-004 WARNING `sdd-runtime.ts:613`, the root-basename refusal is untested; R3-005 WARNING `sdd-runtime.ts:637`, the owner narrowing makes assess/status stricter than `reviewModeStatus` (accepted by owner decision); R3-006 SUGGESTION `sdd-runtime.ts:995-998`, comment claims a service.ts output bound this slice cannot show. Carry R3-002/R3-003/R3-004 as test-only follow-ups and R3-001 with slice A R3-001 (state-dir symlink policy) into slice C. Native-reviewed boundary for P1b: `7af946ce`. Next: slice C. **Owner override for slice C (2026-11-13):** Tier 2 asked "Do you grant the same override for slice C, so I build and test it on the host as I did for slice B, with Codex review before you commit?"; owner, verbatim: "yes". **Slice C built on host:** the uncommitted master composition (`reviewStageAtClone` in `service.ts`, D1 tests; saved as `backups/q102-p1b-slice-c-pre-override.patch`, slice D as `...-slice-d-pre-override.patch`) plus the missing `ChainRecord`/`StageStatus` type import and four guard tests: ineligible stage records (states, zero/short commits, null/zero attempt, n and chain mismatch, unapproved project) refused with no spawn and no clone root; truncated stdout/stderr refused on the flag; non-zero assess surfaced; APPROVED attempt 2 reviewed at `stage-1.2`. Results: service-host-tools 86 pass, 5 fail (all pre-existing `/tmp` registration refusals); mutation controls bite (no truncation guard, no state guard: 1 fail each); full broker 2097 pass, the identical 17 base failures; build OK. Slice C `7e7c0712` (+278/-3, `backups/q102-p1b-slice-c.patch`) staged by the owner (hash verified). **Codex PASS** msg_e22150b0775c (`ctx_8a4eec58d391`), SECURITY none, two LOW test advisories for C2: R4-001 `service-host-tools.test.ts:1676-1682` the omitted-attempt case never asserts `stage-1.1` independently; R4-002 `service-host-tools.test.ts:1627-1644` `stageFixture` leaves temp repos and clones on disk (no teardown). **Slice C COMMITTED** by owner as `53b999ce` (committed diff sha256 `7e7c0712…` matches the reviewed candidate). **Native review consent:** Tier 2 asked "Do you consent to a native review of slice C (`7af946ce..53b999ce`)?"; owner, verbatim: "yes". Dispatched `ctx_907d983229a2`. **Slice C native review APPROVED** msg_c19809935e16, lineage `review-f6f2e816e1b4a1c9`, medium, lens review-reliability, 281 changed lines; trees `e8cc620`..`4d24ead` verified as `7af946ce`..`53b999ce`. Advisories (non-blocking, for C2): R3-001 WARNING `service.ts:7235-7241` the review-spawn seam does not read `timedOut` (Tier 2 check: `SddRuntimeExecutor.run`/`runRaw` already refuse `timedOut` at `sdd-runtime.ts:991,1024`, so this is a missing test, not a gap; reviewer could not see sdd-runtime.ts); R3-002 WARNING `service-host-tools.test.ts:1714-1740` no failing `gitSpawn` test for the Git leg; R3-003 WARNING `service-host-tools.test.ts:1611-1625` `gitRun` inherits `GIT_*` and lacks `GIT_CONFIG_NOSYSTEM`; R3-004 SUGGESTION `service-host-tools.test.ts:1627-1645` fixture teardown (same as Codex R4-002). Native-reviewed boundary for P1b: `53b999ce`. Next: slice D, then C2 hardening. **Owner override for slice D (2026-11-13):** Tier 2 asked "Do you grant the same host-side override for slice D, with Codex review before you commit?"; owner, verbatim: "yes". **Slice D built on host:** the master's real-Git composition proof (`review-clone.test.ts`, pre-override sha `16a15b77…`) with each helper-refusal row tightened from a bare `toThrow()` to its specific message. It proves helper → materialiser → real `reviewAssess` through the production Git adapter (clone HEAD, alternates, 0700 mode, source branches and worktrees untouched), a guard-phase refusal for a repository-local `core.editor`, a distinct clone-phase generic spawn failure, and no `reviewAssess` after a materialisation failure (covers slice C native R3-002). Results 78/0; mutation controls bite (no chain-id guard, no pre-clone allowlist check: 1 fail each); full broker suite: the identical 17 base failures. Slice D `971b2705` (+232) staged by the owner. **Codex FLAWS** msg_3ea6e18a1f1b (`ctx_d751b2f0cd29`), test strength only: MEDIUM `review-clone.test.ts:594-596` review argv/cwd recorded but HEAD and completed Git legs never observed at review time; MEDIUM `:625-626` source checked by branch names and worktree count only; LOW `:622` raw `rev-parse <sha>` echoes absent objects. Fixed (same override): `reviewSpawn` records the clone HEAD (`rev-parse --verify HEAD^{commit}`) and the Git-leg count at invocation (asserted `stageCommit`, 4); a before/after source snapshot (refs with OIDs, HEAD, `worktree list --porcelain`, `status --porcelain`); baseline proven with `rev-parse --verify <sha>^{commit}` and `cat-file -t`. Controls bite: moving source main during review fails; a review observed before the last Git leg fails; raw `rev-parse` of an absent SHA echoes it while `--verify` exits 1. Results 78/0; full broker suite: the identical 17 base failures. Fixed slice D `9b174408` (+248, `backups/q102-p1b-slice-d-fixed.patch`) staged by the owner. **Codex round 2 FLAWS** msg_df2b30d99dcb (`ctx_28aa0ea3decd`): rounds-1 items CLOSED; one MEDIUM `review-clone.test.ts:617-619`, the Git-leg counter increments before the adapter promise resolves, so it proves initiated, not completed, legs. Fixed: the recorder awaits each leg, delays the fourth by 25 ms, and counts only on resolution; the at-review assertion uses the completed count. Mutation control (production `review-clone.ts:349` fires the baseline leg without `await`) fails exactly on `gitLegs` 3 vs 4. Results 78/0; full broker suite: the identical 17 base failures. Fixed slice D `95a05a87` (+254, `backups/q102-p1b-slice-d-fixed2.patch`) staged by the owner (hash verified). **Codex round 3 PASS** msg_ded56b95d44b (`ctx_af0cc4dd77a6`), no remaining in-scope findings. **Slice D COMMITTED** by owner as `d1d44b88` (committed diff sha256 `95a05a87…` matches the reviewed candidate). **Native review consent:** Tier 2 asked "Do you consent to a native review of slice D (`53b999ce..d1d44b88`)?"; owner, verbatim: "Yes". Dispatched `ctx_845f665643b1`. **Slice D native review APPROVED** msg_0e7077433b34, lineage `review-45f663a31a179108`, medium, lens review-reliability, 254 changed lines; trees `4d24ead`..`3c789ab` verified as `53b999ce`..`d1d44b88`. One advisory for C2: R3-001 WARNING `review-clone.test.ts:512` the truncation assertion matches only the substring "bound"; pin the full message. Cosmetic: the guard test title says "inert core.editor" while its comment says "repository-local exec key". **P1b status:** slices A, B, C, D committed and native-reviewed (boundary `d1d44b88`); slice P is Codex PASS only, closed by owner decision. Remaining: C2 hardening (slice A R3-001..R3-003 + Codex LOW 373/380; slice B R3-001..R3-004, R3-006; slice C R3-001..R3-004 + Codex R4-001/R4-002; slice D R3-001), with slice A/B R3-001 needing the state-dir symlink policy decision. Not merged. **Owner override for C2 (2026-11-13):** Tier 2 asked "Do you grant the same host-side override for C2, covering everything except the state-folder symlink question, with Codex review before you commit?"; owner, verbatim: "Yes". Advisories from slice A (R3-001..R3-003, Codex LOW) and slice B (R3-001..R3-004) are NOT in C; proposed as a separate hardening slice C2 (R3-001 needs the state-dir symlink policy decision). **C2 built on host (2026-11-13, same override):** typed `cannot be inspected` refusals for lstat/realpath in `assertPrivateDirectory` (slice A Codex LOW 373/380); exact-message tests for guard, spawn-failure, truncation, null-exit and timeout phases plus `timeoutMs` forwarding (slice A R3-002/R3-003); sibling-of-root case created on disk with its real message, other-methods message pinned with an approved-root control, root-basename refusal tested, comment points at `reviewStageAtClone` (slice B R3-002/R3-003/R3-004/R3-006); D1 fixtures torn down, `gitRun` drops inherited `GIT_*` and sets `GIT_CONFIG_NOSYSTEM`, `stage-1.1` asserted for an omitted attempt, timed-out assess refused (slice C R3-001/R3-003/R3-004, Codex R4-001/R4-002; slice C R3-002 was covered by slice D); full truncation message pinned and guard test retitled (slice D R3-001, cosmetic). Not in C2: slice A/B R3-001 (state-dir symlink policy, owner decision pending); slice B R3-005 accepted by owner decision. Results: review-clone 86/0, sdd-runtime 64/0, service-host-tools 87 pass with the 5 pre-existing `/tmp` registration failures; full broker suite 2121 pass, the identical 17 base failures; `bun build src/main.ts` OK. Mutation controls bite: no basename guard (1 fail), text-prefix containment (sibling row fails), no lstat catch (vanished-leaf test fails), no `timedOut` check (timeout test fails), unscrubbed env under `GIT_DIR` (7 fail), no teardown (18 dirs leak). C2 `aca7ad88` (+134/-10, `backups/q102-p1b-c2.patch`, applies cleanly at `d1d44b88`) staged by the owner (hash verified). **Codex PASS** msg_43fd1b85abd8 (`ctx_a262d016adf6`), no findings, no weakened or vacuous assertions; SECURITY: no in-scope flaw, no production behaviour change beyond output-free typed filesystem refusals; state-dir symlink policy excluded and owner-pending. **C2 COMMITTED** by owner as `218af1fa` (committed diff sha256 `aca7ad88…` matches the reviewed candidate). **Native review consent:** Tier 2 asked "Do you consent to a native review of C2 (`d1d44b88..218af1fa`)?"; owner, verbatim: "Yes". Dispatched `ctx_fd45659c92c9`. **C2 native review APPROVED** msg_a4484c639e78, lineage `review-850b4eb928ffd6ed`, medium, lens review-reliability, 5 files, 144 changed lines, zero findings; trees `3c789ab`..`541e938` verified as `d1d44b88`..`218af1fa`. Reviewer scope note: imports for `basename`, `rmSync`, `GitGuardError` sit outside the visible hunks, so it asserted nothing about them (the full suite and build pass). Native-reviewed boundary for P1b: `218af1fa`. **P1b status:** slices A-D and C2 committed and native-reviewed; P is Codex PASS only, closed by owner decision. **Owner decision (2026-11-14):** Tier 2 asked "Should a symlinked broker state folder be unsupported (refuse it with a clear error) or supported?"; owner, verbatim: "Yes unsupported". Follow-up slice C3: keep the refusal, remove the reserved leaf on that refusal, name the cause in the error, document the limit; Codex review, owner commit, native review as before. **Owner override for C3 (2026-11-14):** Tier 2 asked "Do you grant the same host-side override for C3?"; owner, verbatim: "Yes but why is the pool still full". Open by design: slice B R3-005 accepted by owner narrowing. Not merged.
- **Owner decision OPEN-1 (2026-11-10):** native review runs **before apply**, on a host-side `git clone --shared` with the stage commit checked out and `--base-ref` at the stage baseline; the owner approves both the real state directory and the `opencode-v2-secure` profile read grant it needs, and consents to one trial start/capture/acknowledge run (D37). The after-apply fallback is not used. Owner answers 2026-11-10, verbatim: "1. No 2. Before apply 3. Yes approve both 4. Yes 5. Yes after review and when all sessions are idle 6. Discard  7. Yes 8. Yes allow, does not need to ask, 9. Keep them 10. Ultimately should be a user service 11. Yes" (items 2-3).
- **P1c dispatched (2026-11-14):** owner, verbatim: "the focus currently is to get the process set up for staging of OpenCode work. We do not need to repeatedly pause waiting for user input" (and YAGNI: "not hunt down rare edge cases"). Q137 is deployed and P1b merged (`a016134`), so P1c is unblocked. Branch `feat/q102-p1c-review-trigger` at sandbox `master` `3ee473c` in worktree `~/ai-workspace/worktrees/agent-sandbox-integration/sandboxctl-exit`, retained master `term_741ef9a6…`, dispatch `ctx_78d076d60c8a`, via pm-odd, units uncommitted for the owner. Parallel: `main` baseline tests (3 failures) on `fix/main-baseline-tests` at `612c42e`, master `term_ad459e91…`, `ctx_a42b77d892be`. Deferred under YAGNI: Q118 plugin route (host-created worktrees suffice), Q120 ledger, Q146 advisories.
- **P1c-A delivered and Codex round 1 (2026-11-14):** master worker_done msg_fb07f1830571: 7 files +371/-67 uncommitted on `feat/q102-p1c-review-trigger` at `a11b4ae` (two proposed commits), Gate 1 PASS r3, Gate 2 PASS; host broker suite 2206 / 2 fail (the `v2-launch` baseline). Tier 2 answered the master's allowlist question with option 1 (test-only seam in `staging-stage-rework.test.ts`). Codex FLAWS_FOUND msg_3c04bb54b613, both confirmed by Tier 2 in source: F1 HIGH `staging-chain.ts:644-656` approves on `{}`/`[]` or non-boolean `review_due`; F2 MEDIUM `service.ts:7657-7665` leaves the created clone after a status-0 envelope is rejected, so retries fail create-only. Fix round dispatched `ctx_8ffab3dd558f` (timeout late-completion cleanup only if small, else P1c-B). Codex worker released.
- **Parallel: broker baseline (2026-11-14):** owner approved a second sandbox master (exception to one-master-per-repo, disjoint files): `term_0eed64c3…`, worktree `~/ai-workspace/worktrees/agent-sandbox-integration/v2-launch-baseline`, branch `fix/v2-launch-baseline` from `master` `3ee473c`, dispatch `ctx_9b4d6052d384`: make `broker/tests/v2-launch.test.ts:64`/`:94` pass, stale-vs-defect per test, off the P1c files. Codex review follows.
- **Status 06/12/26: RE-PLANNED for the lean route (owner approved the re-plan).** Audit against git (both repos): the staging build is done in the sandbox repo: P0 spike `88bc5dc`, P1 `8c88d44`, P2 `9b39247`/`7a9976f`/`4d84c9e`, reduced P4 `2a608ca`/`cefe260`, hardening H1-H5, P6 suite `ae73fbc`; P1b merge `a016134`, P1c merge `b7581770`, P1e t2/t3 merge `44825b18`; D32 `8446da5`, D33 `host_git_branch` `7caeba6e`, D36 worktree root `bc2716a7`, `host_git_head` `4d32ff7f`, orchestrator `grep: allow` `2a1dc36`, D31 disjoint parallel writers `d2679df` (the assembled prompt has no "single writer thread" line). P3 deferred, P5 not needed.
- **Obsolete after Q182:** the Planner contract and plan-per-stage; gate routing to the Planner and the spec-check seat (D22, D27; T6 `6acd9a9`/`d8a0780`/`aa9c9ef` shipped, no live consumer; `host_gate_verdict*` stay globally denied); `host_git_head` C4-C6 (PM anchor, PM grants, pm-handoff skill); the PM `unit_start_anchor` re-base (D31); the seat-by-seat minimality pass (D19). Lean equivalents: Tier 2 and Codex check the plan; the orchestrator owns git and dispatches the writer, then `gentle-ai-verify-lean` per budget.
- **Staging critical path (sandbox Tier 2 owns):** Q178 relay slices (S3a in flight) → Q174 (Q108 S0, also covers P1e t4: native review on the stage clone) → Q175 (Q108 S1) → workflow S2w (`a1376d3`) after S2a activation, and Q108 W1 (`40e832f`) after Q174/Q175 install. Q176 waits for Q178.
- **Remaining Q102 work:**
  - **R1 (IN PROGRESS 06/12/26, owner decisions O1-O4):** install the `stage-review` agent (`opencode-go/muse-spark-1.3-contributor`), the Tier 1 review flow, and orchestrator read-only stage access. Plan `docs/briefs/q102-r1-plan.md` (units R1a-R1d; R1b is sandbox broker work). Plan r3 (Codex r1, r2; D43). R1a built (Tier 3 eaeed8e, Tier 2 fix 0fde14e), Codex R1a r2 APPROVE (msg 1395); R1a merged (main 0fde14e) and deployed 06/12 08:05 UTC; R1b deployed (sandbox 353de09, broker 19:42 06/12); R1c `828946f` Codex APPROVE r1 (high), deployed 06/12 20:14 UTC; R1d tracker `9ed7a23`+`8242c03` Codex APPROVE r2. R1 build complete; open: live Tier 1 done-means check on a real staged chain (owner with Tier 1). NB carried: derive-output assert for orchestrator policy; stale sandbox read descriptions (sandbox tool-specs-host-ops.ts:426,440) (Tier 2 checked derived config, noFallbackAgents, :4097 200). R1b with sandbox Tier 2 orca-7f.
  - **R2 DONE 06/12/26:** owner confirmed the P6 acceptance run sign-off.
  - **R3 (DONE 07/12/26: deployed, live check passed — `gentle-orchestrator` read via `engram_mem_search`, no write tool in surface; workflow `main` 275a54f, sandbox `master` f6ddd743):** OpenCode agents must read the memories that the other agents (Claude Code, Codex, Antigravity) store in Engram. Steps: OPEN-11 probe of Engram read reachability from `opencode-v2-secure` (sandbox repo `nono/profile`), then OPEN-4 read-only Engram for OpenCode (workflow repo; `WORKFLOW.md` Engram line, `check-runtime-agents.cjs` Engram check). Writes stay with Tier 2 (D23). The Paperclip attach probe stays with Q119 (parked). **OPEN-11 probe (06/12/26, Tier 2):** current `opencode-v2-secure` gives no Engram read path. `nono why --path ~/.engram/engram.db` = DENIED `path_not_granted`; Engram HTTP `127.0.0.1:7437` is not in `network.open_port` (4097, 13000, 8788). A `nono run` connect probe is inconclusive: the positive control (8788) also failed outside the live unit. Read access needs a profile change (owner decision): (a) `open_port` 7437 exposes the full HTTP API, writes included; (b) `engram mcp` stdio with a read-only tool set plus a `~/.engram` grant (SQLite WAL needs write to `-shm`); (c) host-side read-only bridge (broker, S17 path).
- **Threat model (D41):** in scope: the orchestrator installs or reports a staged result in the wrong state, or treats a missing verdict as approval. Out of scope: a hostile same-user process, compromised credentials.

### Q103. Full OpenCode model assignment review
- **Status:** PLANNED.
- **Prerequisites:** the usage baseline from Q101 for the final numbers. The review can start from
  `docs/brainstorms/model-allocation-review-2026-10-28.md`.
- **Source:** owner, 2026-11-04 (spec D15, OPEN-8).
- **Description:** Review every OpenCode model assignment (`global-config/opencode.json`,
  `systematic.jsonc`, `rate-limit-fallback.json`) to keep frontier models for native review only
  (spec D7). Moving the Planner off Sol is one outcome. Keep vendor-independence rules and the
  digest pin in mind when the config changes.
### Q104. Role contracts in the deployed prompts, so briefs say what and never how
- **Status:** DONE 21/12/26 (deployed at `main` `f8c8c074`, probe test merged at `5ac6896c`; the Codex part merged on 10/12/26, tracker 6eadcdc). The short-brief probe passed (`65b153c9` on `test/q104-short-brief-probe`): one result report with all contract fields. The broker refused `host_orca_report` `worker_done`; the sandbox correction (`worker-show --full`, sandbox `6e0e471b`) is live, and the next master report is its test.
- **Prerequisites:** Q102 (the narrowed orchestrator contract), `roles/tier-5.md` and the
  spec-review section of `roles/tier-4.md` reviewed by the owner (both are marked pending owner review).
- **Source:** owner, 2026-11-07.
- **Description:** Each role carries its own contract and system prompt, so a dispatch needs only a
  short brief (the task, the spec, the `S#`, the worktree) and never the procedure. Today the procedure
  is retold in dispatch text, and it drifts: the OpenCode orchestrator ran reviewer subagents itself
  instead of delegating to the PM, and Codex was asked for security review but never for a spec review.
  Work:
  - load `roles/tier-5.md` into the deployed OpenCode orchestrator prompt (through
    `scripts/derive-v2-config.py` on V2, the verifier mirror on V1). This changes a contract others
    consume, so it needs the digest re-pin (`python3 scripts/verifier_manifest.py update`) and its own
    work-unit commit with an independent verifier;
  - load `roles/tier-4.md` (including the per-`S#` MET / NOT_MET / NOT_VERIFIABLE review) into the Codex
    instructions for dispatched Codex sessions, replacing the command policy prepended by
    `scripts/dispatch-worker.sh` where the two overlap;
  - Tier 4 does not run tests, so the contract says where the implementer's results come from: the
    Tier 5 terminal report carries the test counts, the known failures, the RED evidence and the build
    exit code, and the Tier 2 handoff to Tier 4 includes that report. A reviewer should not have to ask
    for it (a Codex session did on 2026-11-07);
  - Tier 5 owns a phase end to end: route, change, Gate 2 where the task class requires it, assess
    once staging has started, native review only when due (consent envelopes are relayed to Tier 2 and
    answered there), fix blockers, then hand back one completed candidate. Tier 2 and Tier 4 examine it
    and the next phase starts only after they confirm. Add a test that a dispatch brief needs no
    procedure text (a probe dispatch with a short brief reaches the same terminal report);
  - the daily rhythm (the same item, so the contracts serve it): one interactive session a day with
    Tier 1: a brief summary of the day's work, a deeper review with a second agent (not yet chosen),
    approval and confirmation that the work is applied, then planning the next session; otherwise only
    "yes" to start the next session. The other interaction is planning future changes and the
    copy-and-paste into Antigravity for spec phase 3. Planning runs several days ahead per project; the
    final specification is refined on the day by Tier 2 and Tier 4, and OpenCode 2 then owns the
    code-level planning and implementation of each phase. Record the rhythm in the spec (section 5) and
    list the second review agent as an open decision.

- **Q107 outcome and accepted limit (owner, 2026-11-07).** Implemented in the sandbox repo on
  `feat/q107-relay-roots` and corrected after the Tier 4 review (F1 FIFO hang, F2 canonical root in
  `register-project`, vacuous backlink fixture); Codex rechecked all three: PASS. Accepted as a documented limit:
  the relay trusts worktree back-link and `commondir` metadata that lives in a `.git` the sandbox can write, and
  whether `gentle-ai` binds the review to the target tree bytes independently of the session root could not be
  proven from this repository (Codex: NOT_VERIFIABLE). Compensating controls the owner counted: the Planner and
  advisors, the verifier, the Tier 4 Codex review (twice) and, in the daily review, native review with the owner's
  per-candidate consent. Protected-path commits are the owner's.

### Q108. Daily pre-approved review flow for staged work (D37 as amended 2026-11-21)

- **Port reviewed (21/12/26, git-checked):** branch `feat/q108-w1-port` at `890e0f3e` (4 commits on `45d4d545`; fast-forward to `main` is possible). Native reviews approved and acknowledged; Codex r2 APPROVE (seq 2176) closed all four r1 findings; 73 focused tests OK. NOT merged: the live broker refuses `:` in labels (`CHAIN_LABEL_INVALID`), so the merge and deploy wait for sandbox Q196. Before the merge: full suite once. Replaces `40e832f` for `main`. Optional: `tests/test_q108_daily_review_consent.py:316-325` does not check which route holds `--committed-only`.
- **Reconciled 28/11/26 (git-checked):** W1 `40e832f` committed, not on main. Q167 and Q173 merged, so S0 (Q174) and S1 (Q175) can start. W1 stays unmerged until both install.
- **W1 (2026-11-21):** owner commit `40e832f`, tracker merge `55974e1`; `main` deferred until sandbox Q173, Q174, Q175 install. Native review refused before start (`lens_context_budget_exceeded`, dispatch `ctx_9a823ebf66f4`, no lineage): the regenerated one-line orchestrator prompt in `global-config/opencode.json` (~67K chars) exceeds the lens budget on any split, as in Q154. Owner, verbatim: "Yes" to a native-review exception with the Tier 4 Codex APPROVE (re-check 2) as review evidence, noting this is part of the reason for the intended significant cut-down of the orchestrator prompt (Q90-D1 prompt reduction).
- **Status:** DEPLOYED 21/12/26 (W1, `main` `8f1d0157`; the broker tree check is Q196). First live staged START open. Before: SPEC LOCKED (2026-11-21): `docs/specs/q108-daily-review-consent.md` (Codex D1 `ctx_dfed092c7a5e`; Opus check LOCK WITH AMENDMENTS `specs-staging/q108-opus-check.md`, all eight points carried). Design owner-approved: per-label morning consent with a per-label review budget (default 1, ceiling 20), no repository-wide blanket (`specs-staging/q108-judgement.md`). **Units:** S0 staged START consent binding (sandbox, security guard, Tier 4) and S1 per-label budget (sandbox, Tier 4), independent, both after Q167 then Q173, serialised where files collide, to the sandbox Tier 2; W1 roles + three prompts + contract test (workflow), must not activate before S0, S1 and Q173 are installed; T1 one real staged change, blocked on S0 + S1 + W1 deployed and owner restarts. Rewritten by owner direction: the 2026-11-07 version (review only with the owner present, consent relayed live) is superseded by P1e advance consent (sandbox `8cdd939b`, `df49ad68`) and Q162 day-scoped consent. **Prerequisites:** Q107 DONE, staging chain at D24 scope DONE, P1e DONE, Q162 DONE. Q173 (enforcement) is a prerequisite, not parallel work: S0/Q174 and S1/Q175 wait for Q167 then Q173, W1 stays inactive until all three are installed, and T1 stays blocked on all three plus W1 deployment and the owner restarts.
- **Source:** owner, 2026-11-07; rewritten 2026-11-21 (owner: consent "pre-approved at the start of the day", reviews "continue throughout the day on staged work", final commit and apply "with user input").
- **Description:** put the amended D37 flow into practice: the start-of-day consent step in the Tier 1 daily routine and `roles/tier-1.md`/`tier-2.md`; Tier 5 masters and PMs run native review on a staged candidate only under a matching pre-approval and otherwise stop and report, never grant; the end-of-day sign-off, apply and commit stay with the owner; drop the live-consent and owner-present wording from the deployed prompts (with Q104). Then the end-to-end trial on one real staged change.

- **Advisor triggers in every runtime (owner, 2026-11-07).** The Claude rule is
  `changesets/claude-advisor-triggers/`. Put the same triggers (fix did not clear the failure, cause or menu
  about to reach the owner, retry hook, step costing the owner an action, competing plans, critical or
  security issue without a simple fix, repeated dispatch rounds) into the OpenCode 2 role prompts
  (`tier-5.md`, PM, orchestrator) and `roles/tier-4.md`, naming the advisor lanes each runtime can
  actually call (see Q105).

### Q110. Tier 2 project state and handover record (so Tier 2 coordinates and hands over to Tier 1)
- **Status 10/12/26: DONE (Tier 2).** Evidence before state: `roles/tier-2.md` rule 7. Drift check: `scripts/tracker_drift.py` (Q125), now run at session start and before handover (rule 7, `~/orca/CLAUDE.md` resume step). Engram key `state/<project>/current` (rule 7). Handover: `~/orca/STATE.md` replaces the proposed `HANDOFF.md`. Dropped (YAGNI): the Tier 5 tracker-row requirement, because masters cannot read the tracker repo.
- **Old status:** PLANNED. **Prerequisites:** none. **Source:** owner, 2026-11-07.
- **Evidence:** on 2026-11-07 Tier 2 told the owner staging "has not started" because it read
  `odd/tasks/staging-chains.md`, whose header still said "planned, no code started". The sandbox repo's history
  shows P1, P2, reduced P4, the gate-verdict change, hardening H1-H5 and the P6 acceptance suite merged, with
  native reviews approved. A tracker that lags git is the failure to remove.
- **Description:**
  - **Evidence before state.** `roles/tier-2.md`: before stating the status of any feature, Tier 2 reads git
    (`git log`, `git branch --contains`, merged-ness against the default branch) in the owning repo, and treats a
    tracker header as a claim to check, never as a fact.
  - **A tracker-drift check.** A script (verifier advisory, not a gate) that compares each `odd/tasks/*.md`
    `Status:` and task rows with commits on the default branch that cite the feature or task id, and lists
    trackers that lag. Run it at the start of every Tier 2 session and before every handover.
  - **Engram ownership (D23).** Tier 2 writes, at each unit boundary (merge, native review outcome, owner
    decision, deploy, blocker): topic keys `state/<project>/current` (what is live, what is merged but not
    deployed, what is blocked and on whom) and `decision/<project>/<id>`. Tier 5 never writes Engram; its terminal
    report is the input.
  - **Handover to Tier 1.** One refreshed `HANDOFF.md` per session end with: merged but not deployed, open owner
    decisions, running dispatches and retained terminals, next three actions. Generated from the state record and
    git, not rewritten from memory.
  - **Session start.** Tier 2 reads `state/<project>/current`, runs the drift check, then `worker-list` for
    retained sessions, before answering any "where are we".
  - Tier 5 briefs and reports carry the tracker row they change, so the tracker is updated in the same commit as
    the work (extend `roles/tier-5.md` Hand back).

### Q111. One master OpenCode 2 orchestrator per repo; background delegation; questions go to the delegating Tier 2
- **Status:** PLANNED. **Prerequisites:** Q104 (role contracts wired). **Source:** owner, 2026-11-07.
- **Description:**
  - **Topology.** Tier 2 delegates to ONE retained OpenCode 2 master (`gentle-orchestrator`) session per
    repository, never to a fresh session per worktree. The master delegates to PMs (`pm-odd`, `pm-systematic`),
    which may run in parallel, each in its own worktree. `roles/tier-2.md` and `roles/README.md` say so, and
    Tier 2 finds the master with `worker-list` before it launches anything. (2026-11-07 Tier 2 launched Q107 and
    Q109/Q106 as separate sessions with `orca agent launch`; that was the wrong shape and is corrected by this
    item.)
  - **Background delegation.** Nothing yet tells the orchestrator to delegate in the background, so a new prompt
    waits for the running subagent. Add to the orchestrator contract (D32, OpenCode 2 allows background
    subagents): dispatch PMs and independent subagents in the background, keep the thread free for the next
    prompt, collect results on completion, and never block on a subagent whose result is not needed to decide the
    next step. Verify with a probe: a second prompt is answered while a PM runs.
  - **Questions.** A Tier 5 question goes to the Tier 2 session that delegated the work (not the owner's
    terminal): Tier 2 answers it from the spec and the queue, takes the advisor when the answer is not clear
    (advice is evidence, not approval), and holds for the owner only when it needs a product or consent decision.
    The channel must be one that works (`ask` timed out on the broker, Q104a), so choose it with Q104a. Until
    then Tier 2 reads blocked terminals itself (`orca terminal read`).
  - **Report back (found 2026-11-07).** The Q107 session finished and told nobody: no role prompt tells an
    OpenCode 2 orchestrator to report to Orca (`host_orca_report` `worker_done`, once, at the terminal state), and a
    session started with `orca agent launch` has no Run to report to. Put the report step in the orchestrator
    contract (Q104) and make every dispatch Run-bound (below); until then Tier 2 reads terminals after launch.
  - **Report binding.** Dispatches carry the Run (`--run`) so `worker_done` and questions reach the watcher; a
    session started with `orca agent launch` is not bound to the Run.

### Q112. Cost learning, estimation and cross-project prioritisation (owner, 2026-11-07)

- **Owner 28/11/26:** KEEP, PARKED with Q119: cross-project prioritisation matters once the paused projects resume. The per-dispatch cost record and headroom routing land first in Q120/Q183.
- **Status:** PLANNED. **Prerequisites:** the usage ledger (Q101, D25), Q111 (master per repo). Design item first; no code before the owner approves the shape.
- **Description:**
  - **Cost record per task.** Every dispatch records wall time, tokens and usage budget per tier and model, by task class, route and size, so the ledger holds actuals next to the estimate made at dispatch.
  - **Learning loop.** Tier 2 estimates a task from past actuals of the same class (median and spread), records the estimate, and compares it with the actual at close; the error feeds the next estimate. Report estimate error per class so it visibly improves.
  - **Priority across projects.** Each queued unit carries a priority, a deadline if any, and a cost estimate. Tier 2 allocates against the limits that actually bind: remaining usage budget per subscription for the period, wall-clock time, and the worker cap (4 concurrent workers, to be confirmed against Orca and the subscriptions). Under tight limits it runs the highest-priority work that fits and says what was deferred and why.
  - **Plan for a period.** Given a window (a day, a week), produce the allocation: what fits, what is deferred, what the estimate error range is. The owner reviews it in the daily session.
  - **Open:** confirm the worker cap; decide where the ledger and estimates live (spec D25 says `workflow_optimisation`); decide the priority scale with the owner.

### Q179. Pin tool versions and run scheduled maintenance sessions for OpenCode, plugins and gentle-ai

- **Upstream rule review (owner, 10/12/26):** Claude Code runs gentle-ai persona `custom`, so sync no longer refreshes the persona block. At each gentle-ai upgrade: (1) render the upstream `gentle-ai:persona` and `gentle-ai:orchestrator` blocks with `gentle-ai sync --agents claude-code` in a throwaway HOME (copy of `~/.claude`, `state.json` persona `gentleman`); (2) diff against the reference copies in `docs/upstream/gentle-ai-<version>-{persona,orchestrator}.md` (baseline 4.5.0); (3) Tier 2 sorts each new or changed line: Gentle AI mechanics (new command, skill, tool, review step) are proposed for adoption; style, general advice, or lines that conflict with recorded decisions (STE Quiet, D41, advisor ladder, Q134 trim) are rejected with a reason; (4) owner approves; Tier 2 adds only approved lines to `~/.claude/CLAUDE.md`; (5) store the new reference copies; (6) run `scripts/claude-overlay-check.py --refresh-upstream <sample>`, then the sync with the V2 `bin` on PATH, `--reapply`, derive and V2 restart (Q134, 10/12/26).

- **Reconciled 28/11/26 (git-checked):** NOT STARTED: after Q178 lands, when the owner decides.
- **Status:** DONE 18/12/26: U1 `c2a41a4`, U2 `53089a0`, U4a `49016f3`, docs `04c5575` (merge `eb0d873`) on workflow `main`; smoke review PASS 14/12; reminder set. Record `docs/maintenance/q179-first-session.md`.
- **Status:** QUEUED (owner, 2026-11-23). Starts when the owner decides to pin versions; not before Q178 lands.
- **Why:** OpenCode 2.4.0 auto-updates npm plugins written as a version range or `@latest` every 24 h and reloads them without a restart. The V2 config uses ranges (`@cortexkit/opencode-magic-context@~0.49.34`, `@fro.bot/systematic@~3.31.4`, `@cortexkit/aft-opencode@~0.66.0`), so code on a security host would change silently. Pinning stops that, but then updates only arrive by deliberate review.
- **Owner requirement:** once versions are pinned, hold regular maintenance sessions that review and apply updates across OpenCode V2, every plugin and gentle-ai, together with any changes our setup needs (config, relay, installer, derive-v2-config, docs), so important new features are not missed.
- **Done means:** (1) exact versions pinned in workflow `global-config/opencode.json` and carried by `derive-v2-config.py`; `"automations": false` unless the owner opts in; (2) a recurring maintenance schedule agreed with the owner (cadence, trigger, which session runs it), each session producing a short report: release notes read, binary/types diffs for the hooks and APIs we depend on (subagent report gate, session create, tool editor, permission.assert, context and model.request hooks), magic-context and gentle-ai contract checks, a proposed upgrade set with risk, owner-run commands; (3) a checklist doc in the tracker that each session follows; (4) the first session run and recorded. Coordinate with the workflow session (shared gentle-ai and OpenCode).
- **Inputs:** 2026-11-23 OpenCode 2.4.0/2.4.1 review (`~/orca/STATE-sandbox.md`); Q178 probe (`docs/specs/q178-probe/`) as the template for live host checks.

### Q186. Antigravity called through Orca as Tier 3 parallel planner (owner, 04/12/26)

- **Status 10/12/26 (reconciled):** U0-U2 delivered (`feat/q186-tier3` merged `30adfe8`, hook test fix `78c01ef`); Tier 3 in use (R3 U2 implement 06/12, Q189 advise 07/12). Open: U3 trial record (Codex rounds per change in `ROUTER-LOG.md`). Baseline recorded (`7bdcd46`). U3 trial changes (Tier 2 choice, owner delegated 10/12/26): Q126 (verifier check for the V2 `.codegraph` grant) and the Q104 part that loads `roles/tier-4.md` into the Codex dispatch instructions (owner 10/12/26: Q103 dropped, it needs owner model decisions; start authorised after peak). Both run with the Tier 3 parallel draft after 10:00 UTC. **U3 result 10/12/26:** both trials done (ROUTER-LOG). Q104 merged on the tracker branch `6eadcdc`; Q126 merged to workflow `main` by the owner (`0c26ad5`). Codex rounds: 1 plan + 1 diff each, against a baseline of 2-15 review files per change. **Owner decision 10/12/26: keep the Tier 3 draft step.** Q186 DONE.
- **Status:** INITIAL PLAN r1 (04/12/26): `docs/specs/q186-antigravity-orca-tier3-plan.md`. Owner, verbatim: "Yes, and i think we should be able to use orca to call antigravity, which will allow us to use tier3 parallel planning and hopefully reduce the multiple review and fix cycles".
- **Source:** Antigravity terms section 6 (Q139 "Terms update"); `orca agent installed` lists `antigravity`.
- **Units:** U0 Run-bound probe; U1 policy (D42; D4, D38, D39, roles, new `roles/tier-3.md`); U2 tooling (dispatch, release, peak-hours hook exemption, memory files); U3 trial on two non-routine changes, Codex rounds recorded in `ROUTER-LOG.md`.
- **Blocker for U0 now:** `~/.claude/hooks/opencode-peak.py` blocks every non-Codex dispatch in peak hours, `antigravity` included. U2 exempts it; until then U0 runs off-peak.
- **Prerequisites:** none.

### Q185. ASD-STE100 and quiet reporting across all tiers (owner, 29/11/26)
- **Status 10/12/26: IN PROGRESS** (parts 1-4 live `edf39ae`; open: one master report checked as STE).

- **Status 10/12/26:** Parts 1-4 live (`edf39ae`, live AGENTS.md and writer prompts carry `owner:ste-quiet`). `gentle-ai sync` test (throwaway HOME): persona `gentleman` resets `outputStyle` to `Gentleman`/`Neutral` and drops the Token economy line; persona `custom` keeps `STE Quiet`. Owner chose persona `custom` (10/12/26). Open: owner sets persona; one master report checked as STE (after 10:00 UTC). Separate: every sync re-expands the trimmed orchestrator block in `~/.claude/CLAUDE.md` (Q134).

- **Status:** IN PROGRESS. Claude Code part done 29/11/26: output style `STE Quiet` (`~/.claude/output-styles/ste-quiet.md`, set in `~/.claude/settings.json`), rule section `<!-- owner:ste-quiet -->` in `~/.claude/CLAUDE.md` (outside the gentle-ai blocks), `roles/tier-2.md` "Communication". Codex: same section at the top of `~/.codex/AGENTS.md`, outside the gentle-ai blocks. Antigravity: `~/.gemini/config/rules/90-owner-ste-quiet.md` (own file). Check all three after each `gentle-ai sync`.
- **Owner 29/11/26:** "Across all tiers i only need to know when I'm needed and final output." Use ASD-STE100 between agents and for most owner output. OpenCode must use it throughout. No update about delegation or answered agent questions until a brief end summary.
- **Done means:** (1) workflow `global-config/AGENTS.md` carries an STE and quiet-reporting section outside the gentle-ai managed persona block, so `gentle-ai sync` keeps it; (2) the `gentle-orchestrator` overlay and the PM and worker prompts state the same rule, with normative-ledger rows; (3) verifier needles anchor on a stable marker; (4) deployed by derive `--apply` and an owner restart; (5) one master report checked as STE. Also check that `gentle-ai sync` does not reset `outputStyle` in `~/.claude/settings.json` (gentle-ai owns that file); if it does, add a recovery step.
- **Threat model:** in scope: drift of the rule after `gentle-ai sync`, verifier anchor breakage. Out of scope: hostile actors. Risk: medium (prompt contract others consume). Route: lean.

### Q184. Remove V1-specific code and checks (owner, 28/11/26)

- **Inventory 28/11/26:** done, `docs/inventories/q184-v1-removal.md`. Slices S0 (V2 independence: derive still copies two gentle-ai skills from the V1 root; verifier detects V1 from plain `opencode`) → S1a/S1b verifier → S2 plugins → S3 scripts/docs → S4 owner host cleanup. Threat model proposed there.
- **Status:** DONE 04/12/26 (S0-S4 landed and deployed; STATE 04/12 01:30). Owner 28/11/26: "V1 work is not required now V2 is proven stable. We should look to remove anything specific to V1 as we have a known safe V2 rollback point."
- **S0a (28/11/26):** derive no longer treats the V1 root as an implicit source (`feat/q184-s0a-derive`, 367+/71- incl. fix cycle 1). Codex round 1 CHANGES REQUIRED (msg_137e793d2e47), fixed; recheck CHANGES REQUIRED (msg_88834bb93609) on two symlink edge cases, PARKED by Tier 2 under D41/YAGNI: (a) a symlinked skills ancestor or a V1 link below a traversed directory link in the existing V2 root, (b) selected skill or fork sources linked to overlap staging. Host evidence: no symlinks exist under the V2 root skills/vendor or the fork; nothing creates them; after S4 archives V1 such a link dangles and copytree fails loudly. Revisit at S4 (re-check for links before archiving V1). LANDED on main 8cd9a8b (owner, 28/11/26).
- **Scope:** V1-only verifier sections and modules (the V1 runtime-agent checker, V1 HTTP `/agent` and V1 config mirror and recovery into `~/.config/opencode`), V1 branches in the dual-mode plugins, `secure-opencode.service` and `ai-proxy.service` references, V1-only tests, and docs that describe V1 as the rollback. Absorbs Q143 (cancelled) and the V1 parts of Q42, Q52, Q126.
- **First step:** an inventory of every V1-only path with its consumer, so nothing V2 depends on is removed (for example shared helpers in `verify/10-env.sh`, digest pins, `derive-v2-config.py` inputs read from V1-era files).
- **Threat model:** to be set at plan time (D41). Risk: high (verifier and plugin logic, digest pins). Route: lean, sliced under ~400 lines per unit.

### Q189. Use the Antigravity Claude quota (owner, 06/12/26)

Owner 06/12/26, verbatim: "1 as long as we keep use of gemini models for independent plan where appropriate".
Antigravity Opus takes advisor-ladder step 1 (route task `advise`); Antigravity Sonnet becomes a D42 drafter pool
after Gemini and Codex; Gemini stays first for independent plans. Plan r1 `docs/briefs/q189-plan.md`
(U1 workflow ledger routing, U2 tracker dispatch gate, hook and roles). Status 06/12/26: Codex r2 APPROVE (seq 1418). U1 `cb94892`+`25e4aa0` merged to `main` by the owner 06/12; U2 `d2f5d30`+`6d095a9` on the tracker branch (live from the tracker checkout). `~/.claude/rules/advisor.md` step 1 edit applied (owner approved 06/12). Open: first live advise probe; non-blocking: no test for Codex-before-Sonnet in `plan`.

### Q187. Use quota before it resets: route repository questions and planning drafts (owner, 04/12/26)

- **Status 05/12/26:** U2 (roles) committed. U1 on `feat/q187-use-before-reset` (`e0f0aff`, `96aa429`, last fix); Codex D43 two rounds done, last findings fixed by Tier 2 with tests; merged to `main` at `ad7962b` (owner, 05/12/26). Live `route --task plan` chose `antigravity`. DONE. Plan `docs/briefs/q187-plan.md` r3.
- **Goal:** prioritise the tools that will have quota left near their long-window reset (weekly: Claude,
  Codex, Antigravity; monthly: OpenCode Go, Command Code). Owner chose option B: repository questions and
  planning drafts, not implementer or review seats.

### Q183. Repo queries go to the master with evidence, routed by subscription headroom (owner, 28/11/26)

- **Status 04/12/26:** U2 (roles) committed in the tracker. U1 `route` on `feat/q183-route` (`c9b77d0`, `cfa13fd`, `c64bf2c`); Codex D43 two rounds done, last finding (realpath) fixed by Tier 2 with a test; merged to `main` at `c64bf2c` (owner, 04/12/26). DONE. Plan `docs/briefs/q183-plan.md` r3.
- **Goal:** Tier 2 and Tier 4 stop searching code with Claude or Codex subagents by default. A repository
  question goes to that repository's retained OpenCode master. It answers from its own context, or through an
  OpenCode `explore` subagent, as claims each with `file:line` evidence; Tier 2 re-reads only the quoted
  lines before relying on them. Each question is routed to the subscription with the most headroom left in
  its current window, so every subscription is used up by the end of its window.
- **Keep Claude/Codex subagents for:** tracker-repo questions (masters cannot read it), quick lookups, and
  times when the master is busy or paused (DeepSeek peak hours 01-04 and 06-10 UTC Mon-Fri).
- **Known limits:** minutes per Orca round trip; one repository per master; `host_orca_report` refused for
  masters launched outside a dispatch until a broker restart.
- **Threat model:** to be set at plan time (D41). Route: lean.

### Q188. Pace-aware routing and Antigravity as an implementer (owner, 05/12/26)

Owner 05/12/26: consider the time since the reset and the time to the next reset before choosing a pool; Antigravity
should implement in equivalence to the Claude implementer. Owner approved before Q182 U3. Plan r1
`docs/briefs/q188-plan.md` (route task `implement`, pace term, Tier 3 implementer mode with a `bwrap` test wrapper).
Status 05/12/26: PLANNING (Opus check, Tier 3 independent draft ctx_159be7d040a9). Blocks Q182 U3.

### Q182. Make the lean route the deployed default (owner, 28/11/26)

**Native review 13/12/26 (option A, high-risk units):** 6 of 7 approved and acknowledged: U1a `review-f16b78d0998bbfd2`, U1b `review-a064d1611ac2da18`, U1b fixes `review-b7cbc14064793c2a` (2 corrections), U4 `review-69164cc15aeb6371`, U5 `review-9f8f993462f941d2`, U6 `review-95519332ec5026de` (1 correction). U3 (`97f50e2..d0249f7`, 44 paths) refused `lens_context_budget_exceeded`; needs a split (owner decision). Corrections ported to main as `01c3e76` (merge `a9e8707`; Codex APPROVE after 2 fix cycles; suite 1574 OK); derived and V2 restarted 13/12/26; live check-q182-v2 passes. Advisory findings (about 29, WARNING/SUGGESTION) open as later work, including docs that still name retired advisor seats outside the sweep.
**Native review 18/12/26, U3 (7 of 7) done:** U3 `d0249f7` split in three committed candidates, all approved and acknowledged: 1/3 `97f50e2..0f82f38` `review-d9dc8d39a643d727` (3 informational R4), 2/3 `0f82f38..bbe25a0` `review-a1927ddf18077548` (4 informational R2), 3/3 `bbe25a0..341c5e7` `review-bb595834dbc2a764` (1 R1 + 4 R4 informational WARNINGs: removed PM tests). Owner consent "I approve all of these" (18/12). Q193 review `review-8ef37bcbf8e110b1` approved (1 informational R4).

**Status 06/12/26: DONE.** Plan r4 `docs/briefs/q182-plan.md`. **Smoke test 08/12/26: PASSED.** One real lean unit on the deployed default (`fix/q182-smoke-variant-targets`, `51bba21` after rebase on `71375b0`): master dispatched `gentle-ai-worker`, installed, host suite 1250 OK, `gentle-ai-verify-lean` PASS, committed. Gap: the master ended without `worker_done` (seq 1472); dispatch abandoned by Tier 2. U1a-U7 merged (`main` `97330f4`). Deploy 2 done by the owner 06/12/26 06:55 UTC (derive --apply, retired skill folders removed, V2 restarted). Tier 2 check: derive dry-run clean, live config has no retired agent, guard loads, :4097 200. Not yet done: one real lean unit on the deployed default (smoke test).

Owner decision 28/11/26: lean becomes the default route. Cheap step DONE the same day: Tier 2 briefing
rule in `roles/tier-2.md` "Lean route (default)"; masters are briefed lean and opt in to
`gentle-ai-verify-lean`. The target flow removes the PM layer completely (owner 27/11/26: master plans, Tier 2/Tier 4 check,
master delegates to the worker, verify, Tier 2/Tier 4 check; Tier 1, Tier 3 and native review unchanged).
This item is the full change, planned for later, including removing the `pm-*` seats, the pm-handoff
contract and the guard's writing-specialist block that forces the `pm-odd` hop today: `WORKFLOW.md` default tiers,
`workflow-*` route skills, orchestrator and `pm-odd` prompts, routing-guard `ROUTE_STAGES` and the
tests that pin the current flow, so the deployed workflow selects lean without a brief. Prerequisite:
evidence from lean units run under the cheap step (Q180 was one plan round and two diff rounds).
Threat model: to be set at plan time (D41). Risk: high (guard and route contract). Status: PLANNING (05/12/26).
Owner 05/12/26: lean route judged a success (evidence `docs/briefs/q182-lean-evidence.md`); scope: the orchestrator dispatches the apply/writer agents directly; remove the PM layer, the planner and the advisor seats that the lean route no longer uses. Native review stays.
Owner 05/12/26: use the lean verifier (`gentle-ai-verify-lean`, `opencode-go/glm-5.3-flash`) and stop the Codex-quota spend of `gentle-ai-verify` (`openai/gpt-6.2-sol`). Until this item lands, Tier 2 briefs name `gentle-ai-verify-lean`; this item makes it the deployed default and retires or re-models the Sol seat (test `tests/test_spec_advisor_seats.py:108` pins Sol today).

Absorbs (triage 28/11/26; bodies in `docs/TODO-DONE.md`): Q05, Q09, Q11, Q16, Q17, Q18, Q19, Q20, Q28, Q56, Q57, Q60, Q61, Q71, Q72, Q74, Q75, Q77, Q80, Q81, Q82, Q83, Q84, Q91, Q113, Q127, Q129, Q130, Q144. Re-read each when planning; keep only what survives the lean route.

### Q178. Native review relay broken by OpenCode 2.3.2 background subagents; adapt to gentle-ai 5.0.0

- **Reconciled 28/11/26 (git-checked):** IN FLIGHT: S0 PASS; sandbox slices S2A-2/3/4a and IH-a/b1 merged; workflow S2w `a1376d3` waits for S2a activation; relay branch unmerged. Blocks Q176 and native review.
- **Status:** S0 PROBE (2026-11-24). Route A (r2/r3) REJECTED: magic-context indexes and injects into reviewer sessions, parented or parentless (probe + audit 2026-11-23). OWNER DECISION 2026-11-23: option 3, a separate owner-installed minimal OpenCode V2 reviewer server (disjoint config/data/state/cache roots, no magic-context, authenticated loopback, refuse-on-failure, relay and gentle-ai frame unchanged). Plan `docs/specs/q178-option3-plan-r1.md` + Opus changes `q178-option3-plan-r2-changes.md` (ACCEPT WITH CHANGES). S0 owner probe kit `docs/specs/q178-s0-reviewer-probe/` (throwaway server on 4198, six checks). Next: S0 results -> plan r3 -> Codex r4 spec -> ~6 slices (all S17 but the workflow `derive-v2-config.py` slice). Blocks Q176 merge (held) and every native review on the machine.
- **Was:** DISPATCHED (2026-11-22): Codex D1 spec in worktree `sandboxctl-exit`, branch `fix/q178-relay-background-capture` from sandbox `master` `eb3abc0`.
- **Evidence:** OpenCode 2.3.2 subagents always run in the background (tool returns a sessionID; result via `<subagent>` notification); the relay completes from `tool.execute.after`, which now fires with a ~477-char stub the same second the child is created (journalctl 22:43:26 vs 2.2.5 21:46:59 -> 21:47:22..21:49:04). All lenses refused `reviewer_result_not_admissible`. No 2.3.2 setting restores sync (workflow Tier 2).
- **Scope (owner):** fix the relay capture for background subagents AND make it work with gentle-ai 5.0.0 (installed 4.5.0; 5.0.0 removes legacy v1 review authority, changes capabilities/v2.6 payload). Source for reading: `~/ai-workspace/review-src/gentle-ai`.
- **Route:** S17 plugins + broker: Codex D1 spec, Opus plan check (large/high), OpenCode master, Codex Tier 4 SECURITY, owner commit, owner `brew upgrade gentle-ai` + `gentle-ai sync` + `install-user-files-v2 --apply`, broker and V2 restarts, native review. Risk high.
- **S2w B3d-1 accepted residual (D41, 27/11/26):** the staged leaf is renamed by NAME inside derive's own 0700 work dir; after the final utime/fsync only the fd is rebound, so a name-vs-fd swap in that window is knowingly unbound, as is setting the mode before the writes (setuid/setgid never occur in config files). Both need a hostile same-user process mid-run or special mode bits, which are outside the B3d-1 threat model. Not to be re-raised as blocking.
- **S2w B3d-1 close-out (owner, 27/11/26):** closed after Codex r4 (msg_5c9cc261d2a0) with a 2-line wording fix (main-mode landed-path message no longer promises the next run fails closed). Out of scope under D41: an inherited default ACL allowing mkdir but denying O_RDONLY on the scratch child (live tree has no ACLs/xattrs). Accepted as intended: reviewer-path late failures now raise a clean DeriveError (exit 2) instead of an uncaught traceback, and a failed scratch rmdir is reported. Threat-model reviewer line amended from 'reviewer mode unchanged' to 'no new refusals in reviewer mode'. B3d-2 adds: `_linked_ancestor` swallowing non-ENOENT errors; dry-run by-path read.
- **S2w B3d-2 trimmed (owner, 27/11/26, D41/YAGNI):** only `_linked_ancestor` failing closed on non-ENOENT errors (direct route D40, one Codex diff review). Dropped: interruption diagnostics, provisional directory-mode docs, empty-dir/--out/HOME/nesting controls, D4/T5c wording, and the dry-run by-path read (preview-only: the destination is already lstat-checked as a regular non-link file, so it cannot cause a write).
- **S2w B3d (DEFERRED from B3c, 2026-11-27):** legacy/main-mode publish scratch setup (`_publish_file` `mkdtemp` by path) plus main-mode publish pinning, binding both rename operands, validating parent identity/attachment, preserving copy2 metadata and modes. Codex B3c plan review msg_4fda1c9c8907 (P3 HIGH): needs a late parent-swap RED test and mode, nesting and mirror controls. Also from Codex B3c recheck 2 (msg_7bce3f154383, LOW): the no-op rerun wording after the final rename assumes scratch cleanup (`derive-v2-config.py:1632-1637`); the t5c twin uses old-generation bytes despite its identical-bytes comment (`test_derive_v2_config.py:4031,4047`). Prerequisite: B3c committed. Main-mode blast radius covers the live V2 `derive --apply`.

### Q176. Broker leaks one file descriptor per session-state write (EMFILE)

- **Reconciled 28/11/26 (git-checked):** Implemented `5a36d5e` (Gate PASS) on `fix/q176-state-fd-leak`, unmerged. Held until native review works (Q178).
- **Status:** DONE. Merged in the sandbox `cc001b79`. Before: DISPATCHED (2026-11-22): master term_b5fe7739, worktree sandboxctl-exit, branch fix/q176-state-fd-leak from 4111943c. Was: QUEUED (owner approved), before Q174.
- **Problem:** `SessionStore.persist` (`broker/src/state.ts:140-155`) opens the temp file with `openSyncForSync` to fsync it and never closes the descriptor; `renameSync` then unlinks the old inode, so every state write leaks one fd. Broker pid 2395595 (up from 2026-11-21 12:27) reached 4096/4096 fds, 4032 on deleted `sessions/ses_*.json` (up to 477 per file); every sandbox and host_review_* call failed with EMFILE until the owner restarted the broker 2026-11-22 10:58. Found by the workflow session, cause confirmed by sandbox Tier 2.
- **Done means:** the fsync descriptor is closed in a `finally` on every path (fsync failure included); same review of any other `openSync` in `broker/src` without a matching close; a regression test that performs many persists and asserts the process fd count (`/proc/self/fd`) does not grow, with a positive control. Risk medium (broker availability). Route: S17, OpenCode master, Codex Tier 4, owner commit, native review, merge, broker restart.

### Q175. Q108 S1: per-label daily consent budget (`consent-record --max-reviews N`)

- **Reconciled 28/11/26 (git-checked):** NOT STARTED. Q167 and Q173 merged; waits only on Q174.
- **Status:** DONE 14/12/26: merged to sandbox `master` (`04165b1e`). Reconciled 18/12/26 by tracker_drift.
- **Status:** QUEUED (2026-11-21, workflow Tier 2 session, spec locked `01960c0`). Prerequisites: Q167 and Q173 merged and their commits recorded (spec "Ordering and delivery" 1); Q174 (S0) merged first, because S0 and S1 collide on `broker/src/sdd-service.ts`, `broker/src/review-consent.ts`, `broker/tests/review-consent.test.ts` and `docs/config-manifest-host-tools.md`.
- **Spec:** tracker `docs/specs/q108-daily-review-consent.md` section "S1" (binding). Summary: `consent-record --max-reviews N` (1..20; absent = 1 with byte-identical proof bytes; N per label); each START takes one slot per arm, one terminal event per arm and slot, no refunds, last slot won under the synchronous reserve, day = broker local day; mid-day top-up is revoke then re-record; `consent-list` shows capacity and spends; rollback hazard documented. Budget ~390 authored lines.
- **Route:** sandbox S17, OpenCode master, Codex Tier 4 with SECURITY, owner commit and install, native review, merge, broker restart (plus `install-user-files-v2` if plugin paths change). Risk high (spec items 1-4). Consent is the owner's: no brief or dispatch carries consent.

### Q174. Q108 S0: staged START consent binding on the verified review-clone identity

- **Owner 05/12/26:** start Q174 now, in parallel with Q178 (native review and merge still wait for Q178). Request sent to sandbox Tier 2 (orca-7f) with the S0 spec path, D41 threat model line and the verbatim consent line.
- **Reconciled 28/11/26 (git-checked):** READY, NOT STARTED: Q167 and Q173 merged. Next: sandbox Tier 2.
- **Status:** DONE 10/12/26: merged to sandbox `master` (`92663651`). Reconciled 18/12/26 by tracker_drift.
- **Status:** QUEUED (2026-11-21, workflow Tier 2 session, spec locked `01960c0`). Prerequisites: Q167 and Q173 merged and their commits recorded (spec "Ordering and delivery" 1). Runs before Q175 (shared files).
- **Spec:** tracker `docs/specs/q108-daily-review-consent.md` section "S0" (binding). Summary: at `096549b`, `reserveConsentForReviewStart` accepts only canonical approved roots (`sdd-service.ts:497-520`), so a review on a review clone never reaches the morning consent. START, bound STATUS/capture and lineage use the verified `reviewClonePathFor` identity, prefix-committed, with no fallback to an ordinary root; CONSUMED records N.M, the ref and the commit; a failed binding returns no reservation and the post-Q173 caller emits its typed CONSENT_* refusal, never the interactive path. Budget ~375 authored lines.
- **Route:** sandbox S17, OpenCode master, Codex Tier 4 with SECURITY, owner commit and install, native review, merge, broker restart. Risk high (clone/root guard, review/consent contract). Consent is the owner's: no brief or dispatch carries consent.
- **Downstream (workflow side, not ours):** W1 stays inactive until Q174, Q175 and Q173 are installed; T1 waits for all of them.

### Q155. D39: Tier 1 drafts an independent plan with an Antigravity subagent in parallel with Tier 2

- **Owner 28/11/26:** D39 APPROVED; open points settled: (1) draft file at `~/orca/plan-drafts/<repo>/<change-id>.md`, path named in Tier 1's delegation; (2) Tier 2 waits up to 30 min, then proceeds, a late draft is advice; (3) routine changes skip the draft. Spec sections 3, 5 and the D17 subsection, `roles/tier-1.md` and `roles/tier-2.md` updated. DONE.

- **Reconciled 28/11/26 (git-checked):** PROPOSED, awaiting owner approval (D39).
- **Status:** PROPOSED 2026-11-16, awaiting owner approval. Spec row D39 (`docs/specs/multi-tier-orchestration.md`).
- **Source:** owner, 2026-11-16, asking whether the plan covers "the parallel plan generations being delegated directly by tier 1 to subagents at the same time as delegating to tier 2 to make that plan, followed by passing the tier 3 antigravity to tier 2 once the subagent has finished it". It did not: D38 keeps Tier 3 as a separate copy-and-paste session.
- **Done means (on approval):** D39 accepted with its three open points settled; spec section 4 phases and tier rows 1-3, `roles/tier-1.md` and `roles/tier-2.md` updated; the D17 comparison input named; no agent starts a turn in Tier 1.
- **Related:** D18 amended 2026-11-16 (advisor only at three points, not automatically on every plan; live in `~/.claude/rules/advisor.md`). The Tier 1 row and `roles/tier-1.md:8` still carry the original D18 wording; update them with the Q139 edits.

### Q143. The V1 verifier restores from a hard-coded checkout, not the one it is run from

- **Owner 28/11/26:** CANCELLED. V1 work is no longer wanted now V2 is proven stable with a known safe V2 rollback point; V2 already derives the workspace from the entry path (`verify/21-opencode-major.sh:27-36`). Master plan (lean, ~80 lines) was ready; no worker dispatched. Folded into Q184.

- **Reconciled 28/11/26 (git-checked):** OPEN, NOT STARTED: `verify/10-env.sh:33` still defaults to `ai-workspace/workflow_optimisation`.

- **Status:** OPEN (2026-11-13). **Source:** incident during the Q142/P1b `gentle-ai sync`.
- **Description:** `verify/10-env.sh:33` defaults `WORKSPACE` to `/home/james/ai-workspace/workflow_optimisation`, whatever the current directory or the path of the script run. On 2026-11-13 Tier 2 told the owner to `cd` into the tracker checkout and run `bash verify-workflow.sh --recover-config-only`; the recovery used the other checkout (branch `chore/coordinator-selection`, `dcb4f0b`, no `advisor-evidence` agent, no `pm-handoff` skill) and wrote its stale `AGENTS.md` and `rate-limit-fallback.json` (six `mimo` references) into `~/.config/opencode`. Both were restored by the owner from the recovery's own `.before` copies (`backups/workflow-recovery/20261113T180839Z.3095650/`), verified byte-identical by Tier 2. V2 was not affected. Pre-sync backup: tracker `backups/pre-gentle-sync-20261113-180713.tgz`.
- **Fix options:** default `WORKSPACE` to the entry script's own directory; or refuse when the caller's checkout differs from `WORKSPACE` and branch/HEAD is not the canonical one; at minimum print the source root and its branch before any recovery write. `scripts/**` and the verifier are protected (owner commits; manifest and pin update).
- **Prerequisites:** none.

### Q139. Tier 1 on Antigravity, owner-driven (D38 proposal)

- **Reconciled 28/11/26 (git-checked):** D38 accepted (`e827e25`). Open: the edits-on-approval list, question (e), P1e consent tooling.
- **Status:** D38 and the D37 amendment ACCEPTED (owner, 2026-11-13, verbatim: "Yes approved and hydrogen is the new model from google released today"). Next: the "Edits on approval" list below; (f) and the P1e consent tooling stay open.
- **Owner, verbatim (2026-11-13):** "Tier 1 will be run on antigravity with the 'orchestrator' model option. This is also the setup that will be used to do the daily user review of the completed work and delegate the apply from the sandbox by opencode 2. This would need to use hydrogen subagents for exploration of code. The tier 3 role would remain as a role in separate sessions." and "the agy session must not do work directed by the other agent or automated work, so the human user must drive each step. There is no issue with the other agent handing off that work is done as long as agy only acts on human instructions." and "It is also possible for user to interact directly with tier 2 and interaction with tier 3 is essential (copy and paste)."
- **Terms evidence:** Google AI Developers Forum thread 199350 (fetched 2026-11-13). One community reply, author's status not shown, not an official ruling. Conditions it names: unmodified `agy` binary with native sign-in, single-user human-in-the-loop use; no background Gemini/Antigravity worker pools, no wrapping `agy -p`, no extracting or proxying Google OAuth; `oauth-personal` never used for unattended background loops; the user supervises third-party tools. It does not directly address an agent directing others; the owner's boundary (every step owner-driven) is stricter.
- **Terms update (owner, 04/12/26):** official Google Antigravity Additional Terms of Service, section 6 (`https://antigravity.google/terms`, read 04/12/26; the page shows no effective date). Permitted: run the unmodified harness through supported interfaces: a third-party UI (for example the agent client protocol), "calling it as a tool or subagent from another harness", the Antigravity CLI in headless mode, and supported extension mechanisms (custom agents, MCP servers, skills, rules, hooks, plugins, prompt extensions). Prohibited: (a) Antigravity entitlements or credentials (for example OAuth tokens) used directly in third-party software outside the official runtime; (b) a modified or bypassed runtime, or the harness used as a raw model proxy for an external agent loop or inference backend; (c) entitlements shared, pooled or resold across users. Penalty: suspension of Antigravity access, with an appeal path; no effect on the wider Google account. Effect: this official text supersedes the forum-thread evidence above. The "owner pastes the prompt" rule and the design constraint below came from that thread; both are open for review (owner decision). Any change must keep (a) to (c).
- **Design constraint:** nothing may start a turn in the Tier 1 Antigravity session. Today a coordinator gets turns from Orca's "new orchestration message" notices, the watcher's exit, `orchestration send/reply`, `terminal send`, `dispatch-worker.sh --terminal`, `cast send` and bridge wakes. Until it is shown that Orca does not inject notices into an ACP session, Tier 2 (Claude Code) stays the Run coordinator, and Tier 1 reads results only when the owner asks.
- **Edits on approval:** D38 to accepted; tier rows 1-3, the Google usage row and the D18 advisor line in the spec; `roles/tier-1.md` (agent, inputs, daily review, apply delegation; version bump, marked pending owner review); the `roles/README.md` table; `roles/tier-2.md:15,51` (Tier 3 prompt flow unchanged; Tier 2 no longer Tier 1); `docs/PLAN.md`. Owner-applied change-set (not edited live): this repo's `CLAUDE.md` "Manager role (Tier 1/Tier 2)" and `~/.claude/rules/delegation.md`.
- **Open questions:** (a) whether 'hydrogen subagents' count as the "background worker pools" the thread excludes; (b) D18: does Tier 1 on Antigravity still use the advisor on the final plan, and which; (c) D23: Tier 1 strategic memory still goes through Tier 2's Engram writes; (d) whether "delegate the apply" changes who commits protected paths (today the owner, S17); (e) whether Orca injects orchestration notices into an ACP session (decides whether Tier 1 may own a Run); (f) bridge spec section 5 already maps Antigravity as owner-operated only; any change needs a spec amendment, re-approval and a Codex delta review.
- **Owner answer to (a) (2026-11-13), verbatim:** "Subagents inside antigravity". Reading: 'hydrogen subagents' are Antigravity's own built-in subagents, started from the owner-driven Tier 1 session, not an external background worker pool (for example Orca-launched Gemini or `agy -p` workers). (a) closed; (b) to (f) remain open.
- **Owner answers (2026-11-13), verbatim, numbered as the owner sent them:** "1. Subagents in antigravity have no issues so not ruled out. 2. Tier 1 Agy would send work claude code sessions at tier 2 which coordinate opencode and can interact with user. Tier 2 agents tell user when done and user tells agy when ready to read 3. Tier 2 uses advisor for final plan, the role of tier 1 is to work with user to select work across plans for different repos and then read through output with user and confirm work to apply as well as feedback further possible refinement to the user for follow up. It does not finalise work unit plans (which is done by tier 2). 4. Correct. It should also be able to add to it's own memory. 5. The staging plan from agent sandbox integration is for apply and commit of approved work by opencode2 from the worker session outputs with the codex refinement and native review taking place on the worker session output before apply. The codex refinement would continue to be coordinated automatically by claude, the native review, i believe cannot work this way as user authorization is required so this has to take place in the user session with tier 1, although ideally all reviews for a days work could be preauthorized so the user only needs to review final fully refined and reviewed candidates to apply"
- **Resolution mapping:** (a) closed by answer 1. (e) closed by answer 2: Tier 1 never owns a Run and gets no notices; Tier 2 (Claude Code) coordinates OpenCode 2, tells the owner when done, and the owner prompts Tier 1. (b) closed by answer 3: D18 advice on the final plan stays with Tier 2; Tier 1 selects work across repositories' plans with the owner, reads output with the owner, confirms what to apply and suggests refinements; it does not finalise work-unit plans. (c) closed by answer 4: strategic memory via Tier 2's Engram writes, plus Tier 1's own Antigravity memory. (d) answered by 5: apply and commit of approved work by OpenCode 2 under the Q102 staging plan, Codex refinement coordinated by Tier 2, native review before apply in the owner's Tier 1 session.
- **Open from answer 5 (needs evidence, Q102 P1e):** (i) native review today takes a committed candidate (`--committed-only`); reviewing worker output before apply is the P1e change, not current behaviour. (ii) A day-level pre-authorisation of native reviews must be checked against D37 and the gentle-ai consent model (consent burns per review lineage); it is a tooling question, not yet a decision. Owner, verbatim (2026-11-13): "Currently claude passes authorization to opencode so this should be mechanically possible". Verified: consent today is the owner's statement, which Tier 2 relays to the OpenCode 2 master; the master then starts the review (Q135, Q138). So batching is mechanically possible. The limit is D37 ("consent is per candidate"): one owner statement that names each candidate (range and master) keeps to D37; a blanket "all of today's reviews" does not, and would need D37 amended.
- **Owner decision (2026-11-13), verbatim:** "I would approve review of each change when it was confirmed as part of the scheduled work for the day". Consent stays per change, but it is given in advance, when the owner confirms the change for the day's schedule with Tier 1, before its candidate exists. That needs a D37 amendment (today D37 has consent granted at the daily review, with the owner present, on the staged candidate). To settle in the amendment: what binds an advance consent to the eventual candidate (work item ID, repository, master, expiry at end of day); whether a scope change or a Codex fix round voids it; and whether the gentle-ai consent prompt accepts a consent given in advance and relayed later. On approval, add the amendment to the D37 row and plan the change under Q102 P1e. (f) bridge spec section 5 amendment still open.

### Q118. Orchestrators cannot create or move to a worktree
- **MERGED (2026-11-10):** owner fast-forwarded sandbox `master` to `2f96020` (Q118 gitWorktree route plus profile 0.1.3) and pushed. TOCTOU advisory (`service.ts:4472-4486`) stays open.
- **Status:** PLANNED (owner approved 2026-11-08). **Source:** plugin-pin bump, 2026-11-07.
- **Evidence:** the retained OpenCode 2 orchestrator could not start work in a fresh worktree: the Code Mode `execute` tool is denied
  by broker admission (`UNCLASSIFIED_TOOL_DENIED`), so `opencode.worktree_create` and `session_move` are unreachable; host git tools
  are commit, push and clear-intent only; `host_git_branch` is granted to the PMs, not the orchestrator. It asked Tier 2 three
  times (two worktree questions, one stale-state question) and the branch switch had to be done on the host. Related: Q111, Q114.
- **Description:** give the delegation chain one supported route to a clean branch or worktree from a named base, without widening
  the sandbox: for example the orchestrator delegates branch creation to a PM that holds `host_git_branch`, or a broker tool creates
  a worktree under the registered `worktrees` root. Include a check that a session sees the new HEAD (it read the git HEAD file
  before the switch landed) and have Tier 2 briefs state the worktree up front.
- **Gap still open (Tier 2, 2026-11-14):** the merged route is broker-only. `gitWorktree` has no plugin tool spec (`opencode/plugins/lib/tool-specs-*.ts` has none), `host_git_branch` is PM-only (`ask` for PMs, global `deny`), and a master session stays rooted in its starting worktree. Observed: the retained workflow_optimisation master refused the claude-overlay unit, verbatim subject "Blocked: no branch/worktree authority" (msg_db7fff456753); the sandbox master routed through pm-odd but worked in its old `q102-p0-staging` worktree instead of the named one. Tier 2 created both worktrees on the host. Still needed: an agent-reachable worktree tool for the delegation chain and a way to rebind a session to a new worktree.

### Q132. Trial a no-tool Gemini model as a review lens (owner, 2026-11-08)

- **Owner 28/11/26:** The Gemini review lens is already active. Keep it for now: review has been out of action, so measure its real use once native review works again (Q178), then decide whether a month of reviews justifies it.
- **Status:** PLANNED; not part of Q131 and must not widen it.
- **Prerequisites:** Google API quota restored; AND a verified (not assumed) answer to how the `asi-review-*` lanes receive the immutable candidate tree, confirming a lens can be fed the frozen candidate context without file tools.
- **Source:** owner direction, 2026-11-08.
- **Description:** a no-tool lens would consume less quota; investigate that transport question first and do not assume the frozen candidate is reachable without tools; it must not displace the tool-bearing in-OpenCode lenses where file access is required.

### Q134. Trim the global `~/.claude/CLAUDE.md` and keep the trim across gentle-ai sync (owner, 2026-11-10)
- **Status 10/12/26:** re-apply fix on `fix/q134-trim-reapply` (`9b55bb2`): trim set drops the owner-maintained SKILL.md op (moved to one-shot `claude-orchestration-skill`), expect_before refreshed to gentle-ai 5.2.0, `--refresh-upstream <sample>` for later upgrades, one-shot conflicts report `drifted` (exit 0). Suite 1257 OK. Merged to main 10/12/26. DONE.
- **LANDED AND CONSENTED (2026-11-10):** owner rebased onto `8a38c67` (one pin conflict, resolved by `verifier_manifest.py update`), fast-forwarded and pushed `main` as `029c56b`. Owner consented to a native review of `8a38c67..029c56b`, verbatim: "Yes, although I have just done step 2 so will have to after on this occasion". Review dispatched to the Q134 master (`term_a6c17af1`). Pending: review verdict, then `derive --apply` and a V2 restart when all sessions are idle. Live `~/.claude/CLAUDE.md` trim remains a separate owner step.
- **Native review NOT OBTAINED (2026-11-10):** lineage `review-3a33a6e075371bc9`, assess `high`/`review_due`; START refused `lens_context_budget_exceeded` because `changeset.json` (87 KB) and `skill.md` (83 KB) each exceed the 46,080-byte per-file slice cap. No authority created. Master's manual findings (no native standing), Tier 2 verified the first two: HIGH the set cannot be natively reviewed while it inlines large blocks (needs a content-file indirection in `changeset.py`); MEDIUM `newest_journal_kind` (`scripts/claude-overlay-check.py:91`) skips unreadable journals and reads one journal root, so `--reapply` can re-apply a set the owner reverted; LOW `SUPERSEDED` names `claude-model-routing`, which lives only in the tracker repo; S5 uses a synthetic CLAUDE.md; `WORKFLOW.md` ties reapply only to the `--agents opencode` sync.
- **Owner decision (2026-11-10):** deploy Q134 without a native receipt. Asked: treat the Codex PASS as enough, or hold until the large files are split? Owner, verbatim: "Treat codex pass as enough". Follow-ups kept open: content-file indirection in `changeset.py`, the `newest_journal_kind` reapply finding, and the LOW findings.
- **DEPLOYED (2026-11-10):** owner ran `derive --apply` from `workflow_optimisation-main` (one file replaced: `plugins/workflow-health-check.ts`) and restarted `secure-opencode-v2.service`. Preflight: no failing check; `autoupdate checkout` PASS at `029c56b`. Live trim APPLIED by the owner the same day (journal under `backups/changesets/claude-md-trim/` in `workflow_optimisation-main`); `claude-overlay-check.py`: `claude-md-trim` applied. Pre-existing drift found by the same check: `claude-orchestration-watch` reports `conflict` (`file_exists_different`) because the live `~/.claude/rules/orchestration-watch.md` has the newer `orca-watch.py --run <run_id>` line and the set's `orchestration-watch.md` (both repos) still has the old one; FIXED by the owner (main `f1cbf3c`, tracker `56f7421`); overlay check: 4 applied, 0 conflict, 1 superseded.
- **COMMITTED (2026-11-10)** as `6edc7f8` on `feat/q134-claude-md-trim` (13 paths); Codex PASS after one correction (per-operation classification). Not merged: needs a rebase on `main` `8a38c67` and a manifest re-pin; the trim is not applied to the live `~/.claude/CLAUDE.md` yet.
- **Owner decision (2026-11-10):** option 1 (owner applied the A1 patch; 12/12 overlay tests OK, manifest current); `changesets/claude-md-trim/upstream/CLAUDE.md.snapshot` is NOT committed (item 1). Owner answers 2026-11-10, verbatim: "1. No 2. Before apply 3. Yes approve both 4. Yes 5. Yes after review and when all sessions are idle 6. Discard  7. Yes 8. Yes allow, does not need to ask, 9. Keep them 10. Ultimately should be a user service 11. Yes"
- **Status:** PLANNED.
- **Prerequisites:** none; complements Q133 (the 99 KB file is about 25k tokens loaded into every session, subagent and advisor call).
- **Source:** owner direction 2026-11-10: "we need a process of preventing revert if gentle ai is updated and synced, similar to the process for opencode workflow optimisation".
- **Description:** (1) a change set of `block_replace` ops that moves the bulk of the `gentle-ai:orchestrator` and `gentle-ai:agent-routing` blocks into an on-demand user skill and leaves a short pointer in each block; (2) a drift check run after every gentle-ai sync and by the verifier: `changeset.py status` on every `claude-*` set; when gentle-ai restored the exact upstream bytes the set was written against, re-apply (compare-and-swap, safe); when upstream text changed (new gentle-ai version), report a conflict and never overwrite, so the trim is re-derived against the new text; (3) document `gentle-ai sync --agents opencode` for routine syncs so Claude files are not rewritten at all. gentle-ai 4.3.1 offers `--agents` but no per-block opt-out.
- **Risk:** item 3 (contracts others consume: gentle-ai-managed blocks) and item 5 (delivery tooling). Codex review before merge.

### Q198. OpenCode V2 plugin cache prune (owner via Tech Support, seq 2189, 21/12/26)

- **Status:** DONE 21/12/26. Owner merged `37489ce8` into `main` and installed the units. The service ran at 22:12 GMT and removed 6 stale copies (343 MiB). Codex round 4 PASS (ctx_bd36a0c235ef).
- **Outcome:** the weekly cleanup removes old plugin copies from the V2 cache without manual work. It keeps the active copy and one rollback copy.
- **Cause:** the live service runs the V1 script with V1 paths; the `main` copy had the V2 package pass disabled; the config-bound health approval expired after each plugin update, so each weekly run skipped.
- **Decision (Tier 2):** the prune does not need the health approval. It protects the active, in-use and rollback copies directly. The verifier still writes the approval, and the path unit uses it as a start signal only.
- **Brief:** `docs/briefs/q198-v2-cache-prune-review.md`.
- **Out of scope:** sandbox worker disks that `msb` no longer lists (sandbox Tier 2).

### Q197. Claude 5.6 models in the Claude Code workflow (owner, 21/12/26)

- **Status:** INTERIM APPLIED to `~/.claude` 21/12/26 by `changesets/claude-opus-5-6-interim` (10 ops, journal under `backups/changesets/`). Final split OPEN: the owner says when the 2x usage period ends.
- **Source:** owner direction 21/12/26: Opus 5.6 for everything during the 2x usage period; the likely final workflow has Sonnet 5.6 as the main agent and Opus 5.6 as judge and adviser.
- **Interim:** `model`, `advisorModel`, `implementer` and the default subagent model (`CLAUDE_CODE_SUBAGENT_MODEL`) = `claude-opus-5-6`; the `review-*` agents use the `opus` alias. Effort stays `medium`. This ends the Q133 Fable adviser trial.
- **Sonnet implementer (owner, 21/12/26):** until 25/12/26, use the `implementer` subagent on `claude-sonnet-5-6` for well-specified units, because the Claude quota goes down too fast. Applied by `changesets/claude-implementer-sonnet-5-6`. Opus 5.6 keeps the plan, the spec, high-risk logic and the check of the diff. A session started with `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` puts all subagents on Opus; restart it.
- **Haiku (owner, 21/12/26):** the watcher and read-only agents (`coordinator`, `Explore`, `search`, `grep`, `docs`) stay on `claude-haiku-5-5`, now and in the final split.
- **Final split (likely, not locked):** revert the interim set; `model` = `claude-sonnet-5-6`; `advisorModel` = `claude-opus-5-6`; `implementer` = `claude-sonnet-5-6`; plan judge and focused advice stay on the `opus` alias (resolves to 5.6 in Claude Code 2.1.354). Decide then: the main agent effort (test `medium` and `high`).
- **Not changed:** Antigravity pins (`scripts/dispatch-worker.sh`, `scripts/antigravity-tier3-hook.py`, `roles/tier-2.md`) stay on 5.5, because `agy models` lists no 5.6 model. OpenCode and Codex seats are not in scope.

### Q196. Broker check of the candidate tree ID for daily review consent (Q108 R1-001, 21/12/26)

- **Status:** DONE 21/12/26. Live in the sandbox `c0ba12ac` (feature `e95358a8`). Before: QUEUED 21/12/26. Owner approved filing; owner decides the schedule. Sandbox Tier 2 owns it.
- **Source:** workflow Tier 2 msg_17267cba24f9 (seq 2159). Q108 W1 port U1 review, lineage `review-e501adcc905af26f`, finding R1-001 CRITICAL: daily pre-approval names labels only, and `chainCreate` is agent-authored, so an agent can put any staged content under an approved label and start a native review.
- **Workflow side:** commit `0cad9428` (branch `feat/q108-w1-port`): label = `<queue-label>:<candidate-tree-object-id>`; Tier 5 compares the staged candidate tree with that ID. Agent-side only.
- **Description:** the broker rejects review START under a daily pre-approval when the staged candidate tree object ID does not equal the tree ID in the recorded label. Refusal uses a closed `CONSENT_*` code. Touches the Q174/Q175 consent path (`broker/src/review-consent.ts`, `sdd-service.ts`); security guard, Tier 4 review, D44 plan route.
- **Threat model:** in scope: an agent that starts a native review on content the owner did not pre-approve. Out of scope: hostile local users, a compromised broker.

### Q195. Native review and fixes first in OpenCode; the master sends to Codex itself (19/12/26)

- **Status:** DEPLOYED 21/12/26 (`main` `8f1d0157`). First live call open. Before: IN PROGRESS. Sandbox side merged (`a6253747`); the tool returns a launch receipt, and Tier 2 reads the verdict from the Run. Workflow side written 21/12/26: `1d8a0bf2` on `feat/q195-codex-review-route` (based on Q108 `890e0f3e`), Codex round 1 (ctx_3567dfa418ba) FLAWS_FOUND, 5 blockers fixed in `1dfeb6a7` (full suite 1632 OK); round 2 (ctx_7ca22ac22c0f) FLAWS_FOUND, 4 blockers fixed in `e4fe5036` (full suite 1632 OK); round 3 (ctx_4375f6501f59) FLAWS_FOUND, 1 blocker fixed in `09284ab4`; round 4 (ctx_58e594c429b1) PASS on `09284ab4`. READY for the owner merge with Q108 W1, after the Q196 deploy. Until it is merged, `derive-v2-config.py` refuses for the workflow repo (`host_codex_review` has no rule), so Q108 W1 cannot deploy without it. At deploy: update `~/.claude/rules/delegation.md` step 4 and port the role text to the tracker. Brief `docs/briefs/q195-opencode-review-first-codex.md`; review spec `docs/briefs/q195-workflow-side-review.md`. Judged tool contract: `~/orca/advice/agent-sandbox-integration/q195-host-codex-review.md` (s2 contract, s2.10 permission layers, s6 owner decisions). Sandbox Tier 2 builds the tool. Workflow side after sandbox U0: `global-config/opencode.json` global `host_codex_review: deny` + `gentle-orchestrator` `ask` (inside the existing block), derive, verifier check, roles; Tier 2 chooses the wait mode after U0. Q196 is live (sandbox `c0ba12ac`). The consent label text now agrees with it: `88335330`, Codex round 5 PASS (ctx_22016ddef055), full suite 1652 OK, `main` merged in. DEPLOYED 21/12/26 with Q108 W1: `main` `8f1d0157`, derive applied 22:22 GMT, V2 restarted 22:22:45. The derive shows no drift and the live grant is global `deny`, `gentle-orchestrator` `ask`. Tracker roles agree. Open: first live `host_codex_review` call and first live staged START.
- **Source:** owner direction 19/12/26: less Claude Code and Codex usage from relays; native review and fixes run first in OpenCode; the master sends to Codex through a host tool; Tier 2 acts only on Codex findings and still answers the permission prompts.
- **Prerequisites:** the sandbox host tool (`host_codex_review` or similar); daily owner consent records (D37).
- **Description:** (1) sandbox: fixed, Run-bound, one-shot Codex review host tool, ask for the master only; (2) workflow: `roles/tier-5.md` Flow, `roles/tier-2.md` step 4, `~/.claude/rules/delegation.md` step 4, `global-config/opencode.json` permission and verifier checks.
- **Threat model:** in scope: host execution or arbitrary Codex prompts from a sandboxed agent; a Codex run without a Run binding; a review that skips native review or consent. Out of scope: hostile models and hostile Orca output. Risk: high.

### Q194. gentle-ai STATUS re-offers a stale collect input and offers no repair (18/12/26)

- **Status:** QUEUED 18/12/26. Upstream gentle-ai 5.3.0 defect; record and report; workaround is a new lineage with owner consent.
- **Facts:** Q182 U3 candidate 1 lineage `review-d9dc8d39a643d727` (state reviewing, action collect). Authority revision `sha256:8544a518…`; the readability collect input still binds revision `sha256:a63ca199…`, subject hash `sha256:24aeba42…`. Every STATUS re-offers the same input. The relay refused it at 17:56:24 UTC with `reviewer_relay_frame_refused` (masked as `reviewer_unavailable`). gentle-ai 5.3.0 contains the refusals "Task revision does not match the resolved repository context" and "Task binding does not match live compact review authority" (orca-09). The repair block is `unsupported`; STATUS names no recover, reopen, abandon or dispatch operation.
- **Probable cause (not proved):** a lens that was dispatched once and failed (readback_invalid at 14:15, deprecated model) keeps its old binding after other lenses advance the authority revision.
- **Threat model:** in scope: a review that cannot finish. Out of scope: hostile actors. Risk: medium. Route: report upstream; local workaround only.

### Q193. Replace the deprecated model muse-spark-1.3-contributor (18/12/26)

- **Status:** DONE 18/12/26. Owner chose `muse-ember-1.1` (variant high). Workflow `e7e730f1`, merged `6bac2db0`, V2 derived, restarted 15:20 GMT. Sandbox side 129cc64e (reviewer policy pin 733cabbb), reviewer up 17:54 UTC. Live model call not yet verified. Q193's own native review waits on Q194.
- **Facts:** reviewer log 18/12 13:58:24 UTC: "AI.Error: Model muse-spark-1.3-contributor has been deprecated. Use muse-ember-1.1 instead." It made the Q182 U3 `review-readability` lens fail `readback_invalid`. Workflow `main` `eb0d873` names it in `global-config/opencode.json` (lines 834, 1357, 1523, model entry 2505), `global-config/systematic.jsonc:166` (`project-standards-reviewer`), `global-config/rate-limit-fallback.json:610`, `verify/checkers/check-runtime-agents.cjs:144`, and tests (`test_q90_t30_fallback_repair`, `test_model_variants`, `test_grok_seat_policy`, `test_q90_t30_kimi_removal`, `test_stage_review`, `test_review_pipeline_permissions`, `test_claude_agent_seat_policy`, `test_q142_retire_mimo`, `test_model_independence`). Sandbox side (reviewer-isolation-policy, relay agent fragments) belongs to orca-09.
- **Route:** lean, OpenCode master; deploy by derive `--apply` and an owner restart. Then resend the Q182 U3 readability lens once.
- **Threat model:** in scope: an agent seat that fails at run time or loses model independence. Out of scope: hostile actors. Risk: medium (seat policy others consume).

### Q192. Native review START refused: gentle-ai returns a tree as the base selector (18/12/26)

- **Status:** CAUSE PROVED 18/12/26 (sandbox Tier 2 orca-09): gentle-ai 5.3.0 returns the base tree when the input `--base-ref` is not a full 40-hex commit. The broker refused correctly. Workaround: pass the full commit id to STATUS, START and materialize. Optional broker hardening (refuse non-40-hex `baseRef` before the consent reserve) is proposed to the owner by the sandbox Tier 2.
- **Facts:** Q182 U3 candidate `97f50e2..0f82f38` (worktree `q73-review`, branch `review/q182-u3-c1`). STATUS v9 returns lineage `review-d9dc8d39a643d727` and `next_transition --base-ref=49d854f1a1dc7615fbe0967ba424404d53226420`, which is the tree of `97f50e2`, not a commit. The broker check `broker/src/sdd-service.ts:1419-1427` (since `cb2ceb9b`, 05/12/26) resolves the provider `base-ref` token as `^{commit}`, so START is refused: with `baseRef` = the tree, "the review base ref cannot be resolved to a commit" (`:1166`); with `baseRef` = `97f50e2`, "the provider-negotiated base selector does not resolve to the staged baseline" (`:1426`). Same refusal in worktree `q182-u3-review`. gentle-ai 5.3.0 (installed 10/12) and the broker check were the same on 14/12, when the Q179 smoke review passed (fresh base).
- **Hypothesis disproved:** lineage state is not the cause (a plain clone with no `.git/gentle-ai` shows the same result).
- **Threat model:** in scope: a review that binds a base the owner did not approve. Out of scope: hostile actors. Risk: high (consent guard). Route: sandbox Tier 2.

### Q191. One Todoist project per development project for milestones and deadlines (owner, 18/12/26)

- **Status:** DONE 18/12/26 for the workflow repo: Todoist `Computer > Projects` (`6jCJ4phQ7rHcG5Gm`) > `Workflow optimisation` (`6jCJ4pvMJ732rPwP`); rule in `roles/tier-2.md` "Todoist milestones (Q191)". Other projects: their Tier 2 creates theirs at next resume.
- **Owner 18/12/26, verbatim:** "An item to queue in the wlrkflow is for each project to have a todist project in Computer/Projects to track ongoing development milestones in an easy way for user and agents as well as set deadlines for certain steps if relevant"
- **Goal:** each development project (workflow repo, sandbox broker repo, OpenCode Go proxy, others) has a Todoist project that the owner and the agents both use for milestones, with deadlines where relevant.
- **Facts (18/12/26):** Todoist project `Computer` (`6j2P3hF6v323WMvP`) has no sub-projects. `Projects` is a section of it (`6j2P3qvrqr9JwWwP`), and a section cannot hold projects. Agents reach Todoist through the `td` CLI (authenticated on this host). Open task "Connect todist to tier 1 agent" is related.
- **Plan questions:** (1) layout: sub-projects of `Computer`, or a new `Projects` parent project under `Computer`; (2) which tiers write (Tier 1, Tier 2, masters have no shell); (3) what is a milestone versus a `docs/TODO.md` queue item, so the two do not drift; (4) whether `tracker_drift.py` also checks Todoist.
- **Owner 18/12/26, verbatim:** "the todoist layout needs to allow for new projects to be added. Maintenance of the todoist projects are likely the role of the proj3ct specific tier 2 agent"
- **Decided (owner 18/12/26):** the layout lets a new project be added without a change to the others; the Tier 2 session of each project maintains its Todoist project. Q179 docs fix, Q182 U3 review split and Q191 run in parallel.
- **Threat model:** to be set at plan time (D41). Risk: low (owner productivity data, no code path). Route: lean.
- **Prerequisites:** none.

### Q190. Reviewer re-derive accepts the installer-owned entries in the reviewer config root (orca-cb, 10/12/26)
- **Status:** DONE 11/12/26 (workflow main merge of fix/q190-reviewer-installer-entries; Codex APPROVE msg 1530).
- **Prerequisites:** Q178 reviewer derive on workflow `main` (`9bafe39`).
- **Source:** orca-cb, 10/12/26: on `9bafe39`, `derive-v2-config.py --source global-config --reviewer` (dry run) refuses "unexpected pre-existing config discovery entries in the reviewer root": `config/opencode/plugins` and `config/opencode/.q178-projection-anchor`. The sandbox installer writes the anchor there (`V2R_PROJECTION_ANCHOR`) and owns `plugins/` after install (`reviewer-server-isolation.ts`, `lib/reviewer-isolation-policy.ts`). Every re-derive after the first install refuses; a config update needs a manual cleanup.
- **Description:** the reviewer derive accepts exactly these installer-owned entries: the anchor file with its exact expected bytes, and `plugins/` that holds only the two manifest-listed files. It keeps the refusal for any other entry, a link, or a different content. It does not write or change these entries.
- **Threat model:** in scope: content in the reviewer root that the derive did not write, a link or extra file under `plugins/`, owner mistakes and stale state. Out of scope: hostile owner-uid process, compromised account.
- **Facts (orca-cb, sandbox master `6e09e68`):** anchor `config/opencode/.q178-projection-anchor` = exactly `q178-reviewer-projection/v1` + LF (28 bytes), regular file, not a link, owner-owned, not group/other-writable (`secure-launcher-v2-reviewer.conf:48-49`, `install-user-files-v2:1380-1398`). Manifest `~/.local/share/opencode-v2-reviewer/control/q178-reviewer-manifest-v1.json` (conf:54); key `plugins` maps `reviewer-server-isolation.ts` and `lib/reviewer-isolation-policy.ts` to sha256 (`install-user-files-v2` ~:1064, pinned list ~:1012). Installed: `plugins/reviewer-server-isolation.ts`, `plugins/lib/reviewer-isolation-policy.ts`, 0644 in 0755 dirs. Proposed check: exactly these two regular files, sha256 equal to the manifest map. Codex to check that the derive does not trust the manifest more than needed.
- **Risk:** security guard (reviewer config boundary). Codex review at high effort before merge. Interim: owner removes `plugins/` and the anchor, derives, writes the anchor again, installs (orca-cb guides).

## Done

Closed items live in [`docs/TODO-DONE.md`](TODO-DONE.md). When an item closes, move its whole
block there under its "Done" heading.
