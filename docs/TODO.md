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

- **Critical path, native review (sandbox Tier 2 owns):** Q178 remaining slices, then S2a
  activation and the workflow S2w merge (`a1376d3`). Unblocks Q176 merge, Q90-D1 U1b, Q108.
- **Ready in the sandbox repo:** Q174 (Q108 S0), then Q175 (Q108 S1); then Q108 W1 merges.
- **Due 29/11/26:** Q120 baseline week ends; set thresholds, then `docs/q120-u4b`.
- **Ready in the workflow repo (small):** Q25, Q143, Q144, Q48, Q12, Q50, Q28.
- **Partial, finish or park:** Q42 (fork adapter), Q87 (live activation), Q126 (verifier check),
  Q139 (D38 edits), Q101/Q119-Q125 (Track A), Q10.2-.4.
- **Owner decisions:** Q155 (D39); proposed closes Q22, Q24, Q51, Q79, Q93, Q104a, Q124, Q141;
  Q14b; Q27.
- **Queued behind Q178:** Q179 (version pinning), Q182 (lean as deployed default, needs evidence).
- **PLANNED, not yet triaged against V2:** the remaining PLANNED items (Q05-Q20, Q52, Q57-Q63,
  Q68-Q75, Q77, Q80-Q84, Q91, Q97, Q99, Q102-Q105, Q110-Q113, Q117-Q118, Q127, Q129-Q130,
  Q132, Q134). Many predate V2 and the D40 and lean routes.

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

### Q05. Workflow policy (old item 5)
- **Status:** PLANNED.
- **Prerequisites:** Q02.
- **Source:** `docs/TODO-HISTORY.md` item 5; `docs/PLAN.md` Sequence 4; B0 fix 4 and the B1
  selection table in `docs/advisor/handoff-workflow-optimisation.md`.
- **Description:** policy across task classes and the ODD/SDD/advisor layers; the
  complexity-and-impact axis, where impact decides how much advice (B0 fix 4); the per-project
  impact-surface declaration delivered by the host; the heavier route always governs; the B1
  selection table.

### Q06. B3 — activate the external advisor lane
- **Status:** BLOCKED.
- **Prerequisites:** agent-sandbox-integration plan A slices A3, A5, A6 and A7/A8 installed
  (external); Q04.
- **Source:** `docs/advisor/handoff-workflow-optimisation.md` B3; `docs/advisor/interface-contract.md`.
- **Description:** grant the orchestrator `host_advisor_ask`, `host_advisor_get`,
  `host_advisor_list` in `global-config/opencode.json`, deny them to workers, `advisor-*` and
  relay lanes; add verifier checks (grants, no non-user launcher references `advisor-open`, and no
  agent or skill starts a review with `externalLenses: true`); flip the external lane from PLANNED to mandatory.
  Initial state on activation is `pair-default`: both hosts per non-trivial unit (owner,
  2026-10-01). Also activate `post-code-pair`: both hosts review the committed unit before
  `ce:review` and the native review. Prerequisite with the sandbox side: an advisory request
  kind for post-code review (proposed `advisory-review`; interim fallback `pre-code-advice` with
  `binding.step: "post-code"` and a commit snapshot). Verify that the broker's `group` gives first-pass independence for the pair. Pass condition:
  after host A submits, `host_advisor_get` on B's request (and B's advisor view) shows no
  `response` from A until B has submitted. Then both responses are visible, and each carries the
  same `group` and its own `resolvedHost`.

### Q07. B4 — routing guard integration (warn-only)
- **Status:** BLOCKED.
- **Prerequisites:** Q06; Q03 (R2-001 fixed before another stage relies on `allowsSpecialists`).
- **Source:** `docs/advisor/handoff-workflow-optimisation.md` B4.
- **Description:** optional `advice` stage satisfied only by an observed `host_advisor_get`
  result (`status: submitted`, matching `binding.task`) and, in the interim, an observed
  `advisor-*-pre` or `advisor-*-post` dispatch result. Owner decides whether the stage exists.
  (The external-lens capture warning was dropped: reviews stay on the in-OpenCode agents.)

### Q08. B5 — advisor handoff document
- **Status:** BLOCKED.
- **Prerequisites:** Q06.
- **Source:** `docs/advisor/handoff-workflow-optimisation.md` B5; `docs/ADVISOR-HANDOFF.md` "Requested".
- **Description:** answer the two "Requested" items with plan A's verified contracts
  (cross-project read-only inspection; workspace isolation) and describe the external lane next
  to the ten registered split advisors.

### Q09. Tracking contract in the recipe (old item 6)
- **Status:** PLANNED.
- **Prerequisites:** Q05 (same `WORKFLOW.md` policy area; avoids conflicting edits).
- **Source:** `docs/TODO-HISTORY.md` item 6; `docs/PLAN.md` "Tracking contract".
- **Description:** state in `WORKFLOW.md` that the orchestrator maintains this file, the plan and
  an in-agent list; updating them gates starting a NEW unit; a unit paused awaiting user input
  does not block.

### Q10. Recipe drift and gaps (old item 7), one unit per bullet

- **Reconciled 28/11/26 (git-checked):** Q10.1 DONE; Q10.2-.4 NOT STARTED. Recheck their relevance to V2 before scheduling.
- **Source:** `docs/TODO-HISTORY.md` item 7.
- **Q10.1 Systematic version drift.** Status: DONE (2026-10-01). Both `global-config/opencode.json`
  and `~/.config/opencode/opencode.json` pin `@fro.bot/systematic@3.21.0`; the 3.21.0 package still
  ships the `screen`/`prepare`/`merge`/`finalize` pipeline (`skills/ce-review/references/
  pipeline-invocation.md`) and the four guard reason codes. `WORKFLOW.md` wording updated to
  "3.18.4+ (verified in the installed 3.21.0)".
- **Q10.2 Documentation class review option.** Status: PLANNED. Prerequisites: Q05. The
  documentation class has no mandated review option; `document-review` is the candidate.
- **Q10.3 Global tooling adapter and stage coverage.** Status: PLANNED. Prerequisites: Q03.
  Global tooling has no adapter skill and no stage coverage, so the guard cannot see it.
- **Q10.4 `ce:review` helper pipeline needs a sandbox worker.** Status: PLANNED. Prerequisites:
  Q12. The read path re-probe passed on 2026-10-01; re-assess whether the helper pipeline now
  runs once Q12 records the revised worker rules.

### Q11. Emergency fix route (old item 9)
- **Status:** PLANNED.
- **Prerequisites:** Q05 (the open question, a seventh task class versus an orthogonal session
  mode, is settled when the policy is defined).
- **Source:** `docs/PLAN.md` "Emergency fix route (design — to implement)"; `docs/TODO-HISTORY.md` item 9.
- **Description:** user-declared priority lane that parks the current unit, minimum ceremony,
  bounded diff, review debts recorded as named follow-ups.

### Q12. Worker contract — sandbox tool rules (old item 10, amended per B0 fix 1)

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

### Q16. Routing guard T7 — review-due marker from the assessment output
- **Status:** PLANNED.
- **Prerequisites:** Q03.
- **Source:** `odd/tasks/routing-guard-keys.md` T7c "Implementation order" 4 and "Review stage semantics".

### Q17. Routing guard T7 — durable project-scoped signal and project-aware markers
- **Status:** BLOCKED.
- **Prerequisites:** Q13 (project-scoped signal channel and ledger move, agent-sandbox-integration).
- **Source:** `odd/tasks/routing-guard-keys.md` T7c "Implementation order" 5 and Debt
  (project-blindness: no trustworthy session-project source).

### Q18. Routing guard T8 — bug-fix route with its own stages and no ODD tracker
- **Status:** PLANNED.
- **Prerequisites:** Q03, Q05.
- **Source:** `odd/tasks/routing-guard-keys.md` T8 and T7c stage tables (reproduce-bug, `ce:work`, `ce:review`).

### Q19. Routing guard — learnings stage
- **Status:** PARKED.
- **Prerequisites:** the post-archive condition must become observable (external condition).
- **Source:** `odd/tasks/routing-guard-keys.md` T7c "Implementation order" 2.

### Q20. Routing guard — advisory findings of `review-10d26170c9d40efc` not covered by Q03
- **Status:** PLANNED. Verified 2026-10-01 against `systematic-routing-guard.ts` at `069cc4b` (no
  later guard commit fixes any of them):
  - R2-003: undetermined. Only its id and line are recorded; the review text is needed to act.
  - R3-child-regex-format: OPEN (`:904`, strict `id="(ses_...)"` match).
  - R3-console-warning-dedup: MOVED to Q03 (2026-10-02).
  - R3-copy-path-gap: MOVED to Q03, and confirmed OPEN (2026-10-02): copy-out checks
    `workerPath` (the source), not `hostTarget`.
  - R3-systematic-apply-marker-gap: OPEN. `sandbox_apply` is excluded from `pathKnown`, and
    `patchTrackerPath` at `:805` is dead code.
  - R4-001 (verifier factory): treated as OPEN per the tracker; the verifier code was not read.
- **Prerequisites:** Q03.
- **Source:** `odd/tasks/routing-guard-keys.md` review `review-10d26170c9d40efc`.
- **Findings remaining here:** R2-003 (tracker wording, `routing-guard-keys.md:133`);
  R3-child-regex-format; R3-systematic-apply-marker-gap; R4-001
  (verifier, partially fixed: factory required but not invoked).

### Q22. Disposition of open review lineage `review-17a7dab1e332596a`

- **Reconciled 28/11/26 (git-checked):** PROPOSED CLOSE (owner): lineage likely cleared by the 4.1.1 review-store reset (`99f490f`).
- **Status:** READY. Lineage is in `correction_required`, superseded by the approved lineage
  `review-16c862492747259a`; its disposition is unresolved.
- **Prerequisites:** none. The owner decides the disposition through the gentle-ai lifecycle.
- **Source:** `odd/tasks/routing-guard-keys.md` Debt.

### Q23. Magic Context mirror flattens tracker newlines
- **Status:** PLANNED.
- **Prerequisites:** none.
- **Source:** `odd/tasks/routing-guard-keys.md` Debt.
- **Description:** the mirror stores the tracker body newline-flattened, so a verbatim write-back
  collapses markdown structure; restore from git and re-apply sections as real multi-line text.

### Q24. gentle-ai sync overwrites the live OpenCode config

- **Reconciled 28/11/26 (git-checked):** PROPOSED CLOSE (owner): V1 incident; V2 live config is derived by `derive --apply`.
- **Status:** READY.
- **Prerequisites:** none. Coordinate with Q14b (part of the sync diff is the `engram` MCP).
- **Source:** observation 2026-10-01, Q01.
- **Description:** a `gentle-ai sync` at 20:28 on 2026-10-01 rewrote `~/.config/opencode/opencode.json`
  and `AGENTS.md`. It:
  - reset `gentle-orchestrator`'s `permission.task` to `{"*": "deny"}`, dropping the `advisor-*`,
    `asi-review-*` and Systematic specialists;
  - reverted 12 agent models (e.g. `review-validator` back to `glm-5.2`);
  - dropped search-contract prompts and `github_ro`;
  - added the `sdd-*-local` agents and the `engram` MCP.

  The verifier recovers all of this, but only when it is run; a restart before it would have
  loaded the drift. Make it detectable or self-correcting: run the verifier after every
  gentle-ai sync (`WORKFLOW.md` "After Updates"), and/or have the health plugin flag drift at
  OpenCode start.

### Q25. `docs/ADVISOR-HANDOFF.md` corrections

- **Reconciled 28/11/26 (git-checked):** READY, NOT STARTED: small doc fix.
- **Status:** READY.
- **Prerequisites:** none. Small and factual. It matters because the sandbox project builds against
  this document.
- **Source:** advisor-integration (`docs/TODO-HISTORY.md` "2026-10-01 — Advisor dispatch verification PASSED").
- **Description:**
  - `sandbox_finish` and `sandbox_apply` are not registered on the advisor surface; they are not
    permission-denied. Say so.
  - State that the read tools require an active worker.
  - Replace "cannot return results": `sandbox_bash` output and `sandbox_diff` return in-tool; only
    the persisted export needs `finish`.
  - Keep the isolation caveat (advisor-security): the boundary is designed in, not proven, until
    the isolation guarantees are verified.
  - Drop the file-mode defect if listed (fixed).

### Q27. Advisor worker lifecycle — owner decision
- **Status:** BLOCKED on an owner decision.
- **Prerequisites:** owner decides who owns export and teardown of an advisor's workspace.
- **Source:** advisor-integration (`docs/TODO-HISTORY.md` "2026-10-01 — Advisor dispatch verification PASSED"); design gap introduced by the workspace-tool split
  (`8570dc6`).
- **Description:** the granted mutation tools activate a single-lifecycle worker that an advisor
  can never finish or tear down: it is mutable but cannot be exported. Options to decide between:
  - the orchestrator tears down (discards) every advisor worker after the advice is recorded;
  - a narrow advisor-side `sandbox_discard` grant;
  - withdraw the mutation tools and route all execution through structured test requests.
  Record the choice in `WORKFLOW.md` and `docs/ADVISOR-HANDOFF.md`.

### Q28. Deployment gating matrix

- **Reconciled 28/11/26 (git-checked):** READY, NOT STARTED.
- **Status:** READY.
- **Prerequisites:** none for the matrix itself. Implementing the gates depends on Q03, Q07, Q26.
- **Source:** owner requirement, 2026-10-01: "All changes to workflow will ultimately have to be
  correctly gated when deployed." `docs/PLAN.md` Constraints.
- **Description:** a table mapping every workflow rule to its enforcement point (routing-guard
  stage or check, verifier check, native gentle-ai gate) and a status: enforced, planned, or
  advisory-only (with the reason). At minimum these rules:
  - pre-code advice record (interim `advisor-*-pre` and `pair-default`);
  - post-code advisory review (interim `advisor-*-post` when no `ce:review`; `post-code-pair`).
    Concrete check for the interim branch: after a non-trivial unit's work-unit commit, before
    the native review starts, warn if neither a `ce-review` skill marker nor an observed
    `advisor-*-post` dispatch with step `post-code` exists for the session. When a `ce-review`
    marker exists, no advisor dispatch is required. Implementation is a guard stage (with Q03
    namespacing and Q07). Until then the rule is advisory-only, recorded here as such;
  - `ce:review` before the native review where owed;
  - native review lanes only `asi-review-*`, and no `externalLenses: true`;
  - ODD tracker before the first source write;
  - external sessions only user-opened;
  - Engram channel scope (once adopted).

  Each gap becomes a named follow-up item in this file.

### Q50. Propose the interface-contract amendment to agent-sandbox-integration

- **Reconciled 28/11/26 (git-checked):** READY, NOT STARTED: no amendment sent to agent-sandbox-integration.
- **Status:** READY.
- **Prerequisites:** none. The contract changes only by agreement of both sides
  (`docs/advisor/interface-contract.md` intro).
- **Source:** external review, 2026-10-02 (finding 4); owner decisions recorded in the handoff
  amendments.
- **Description:** send agent-sandbox-integration a proposed contract revision that:
  - withdraws the `review-lens` request kind, §4 external-lens lineages,
    `host_review_start externalLenses` and `host_review_capture_result inputFromAdvisorResponse`
    from this side's needs;
  - adds an `advisory-review` request kind for the post-code advisory review (same mechanics as
    `pre-code-advice`, with a commit or `resultRef` snapshot);
  - records `pair-default`/`post-code-pair` group use.
  Until it is agreed, this repo's copy stays as published, and the handoff amendments state the
  divergence.
- **Incident 2026-10-02 11:28:** an external sync overwrote both `docs/advisor/` files here. It
  deleted the three owner amendments, and added the external-lens capture path as "implemented in
  `broker/src/advisor-relay.ts`, verified live". Owner resolution:
  - the amendments are restored;
  - the contract keeps the sandbox side's implementation text, annotated "not used by
    workflow_optimisation".
  Raise it in the Q50 proposal, and ask agent-sandbox-integration not to sync over this repo's
  copies. These files diverge by design until the contract is agreed.

### Q51. Scripted advisor dispatch is unreliable

- **Reconciled 28/11/26 (git-checked):** PROPOSED CLOSE (owner): V1 `opencode run` failure; recheck on V2 or close.
- **Status:** READY.
- **Prerequisites:** none.
- **Source:** `odd/tasks/auto-update-partial-install.md` T0 (2026-10-02).
- **Description:**
  - `opencode run --agent advisor-*` silently falls back to the default primary agent ("is a
    subagent, not a primary agent"). The advisor never receives the brief.
  - A run that asks `gentle-orchestrator` to dispatch the advisor by Task stalled at instance
    `init` for 900 s, with no session created. A 4 s run just before it had completed. The cause
    is unknown.
  - Needed for any automated advice record, including the verifier's.
  - Investigate with `--print-logs --log-level DEBUG`, and with concurrent and sequential runs.
  - Until fixed, the advice step is dispatched from the TUI.

### Q52. Auto-update partial-install follow-ups
- **Status:** PLANNED.
- **Prerequisites:** Q04 for T4.
- **Source:** `odd/tasks/auto-update-partial-install.md` (DONE except T4); reviews
  `review-f0d7d1d1572a4195` and the follow-up review.
- **Description:**
  - T4: shell-level integration test for the verifier's §2c mapping and the pin-preservation
    fallback.
  - Comment at `verify-workflow.sh` §2c noting that the quiet period comes from the helper's
    `QUIET_PERIOD_SECONDS`.
  - Plugin fork: the lock is not atomic (`lock.ts` read-then-write), and the history log's
    "Updated X" regex never matches. Both are owned by the local fork.

## Project-manager layer (owner decision 2026-10-04)

Source for the whole group: `docs/handoffs/2026-10-04-pm-layer-workflow-optimisation.md`
(Handover B: design, verified facts, acceptance per item). Tracker: `odd/tasks/pm-layer.md`.
One PM subagent session per work unit; the orchestrator dispatches only `explore` and `pm-*`.

### Q56. PM layer: pilot `pm-odd`
- **Status:** BLOCKED on Q55's remaining acceptance work, deployment, and owner disposition of the
  explicitly limited removal evidence.
- **Prerequisites:** Q55 post-code advisory review is done; its other acceptance items remain open.
  The verifier mirror and restarts of `sandbox-broker.service` and `secure-opencode.service` are
  recorded as completed for the existing smoke/removal observations. In one `pm-odd` session,
  retain `host_register_project` as absent from the registered tool set (registration-layer
  control, not broker refusal) and the permitted-operation smoke evidence. Removal check (c)
  PASSED: dispatch to `pm-probe` failed with `Unknown agent type: pm-probe is not a valid agent
  type`. Checks (a) and (b) are PARTIALLY PASSED, not outstanding wholesale: permitted calls
  demonstrate authorization passed and the installed `READ_ONLY_AGENTS` list omits `pm-probe`;
  the broker deny path is unobservable because `host_register_project` is not registered, and the
  broker's separate identity list is unverifiable from this workspace. Preserve those caveats and
  do not label the three-check set fully passed. Evidence: `odd/tasks/pm-layer.md`, “Q58 bootstrap
  prerequisites — observed evidence”.
- **Description:** run global-tooling units here through `pm-odd`, with
  `gentle-orchestrator-legacy` kept selectable. Ten consecutive units without route escape. Q58
  may run through `pm-odd` as the pilot's bootstrap unit only; it does not count toward the ten-unit
  criterion because its route-key enforcement is not yet live during its own execution. Start the
  count only after Q58's enforcement is live. Q58's review must be driven independently by the
  orchestrator or another coordinator, not by the implementing `pm-odd` session: the unit that
  establishes review independence must not itself be reviewed without it.
- **Pilot smoke (2026-10-19):** one standalone tiny-fix unit completed end to end through `pm-odd` and returned `DONE`; implementation `47781da`, metadata `a104abc`; both assessments passive; orchestrator readback matched. This does not start the ten-unit count, which begins only after Q58's enforcement is live. Q59's implementation is not a Q56 pilot unit and earns no pilot credit; no new pilot validation is inferred.
- **Counted unit 1/10 (2026-10-22):** Q85 ce:review pipeline host permissions — verified through pm-odd; route workflow-odd-secure; no route escape; source already complete; metadata commit 916a4f5e3291f42507bfb47b429bcea5c6d65e4c; assessment passive (3 paths / 33 lines, review_due=false). Owner count authorization on 2026-10-22 supersedes the earlier blocked-count timing for this unit; it does not assert that Q58 enforcement or broker runtime registration is live.
- **Counted unit 2/10 (2026-10-22):** Q85a PM unit-start deterministic anchor — verified through pm-odd; route workflow-odd-secure; no route escape; source already complete; metadata commit 1ab7647be851e2930c23023c87daa42564086066; assessment passive (4 paths / 29 lines, review_due=false).
- Counted unit 3/10 (2026-10-22): Q79 D/E mirror-write ownership — verified through pm-odd; route workflow-odd-secure; no route escape; source verified; metadata commit PENDING-COMMIT.
- Counted unit 4/10 (2026-10-23): Q86 ce:review 16-parameter contract revision — SOURCE COMPLETE; route workflow-odd-secure; PM-dispatched `odd-apply`; source commit `83bdeeab3d9f3bf430c54d4ffbb00e097e1856cd`; PM accepted PM01–PM05; correction_rounds_used 1; source assessment medium / `under_budget` / `review_due=false` with boundary `77b4df8` retained; metadata closure PENDING-PM-COMMIT/assessment. Reviewer delivery and helper byte custody BOTH UNRESOLVED; ASTRA caller aliases OPEN. Process exceptions: orchestrator-run pre-advice `ses_e98032642ffeiI5jf9yzRYlKki` and post-code `ses_e97ed133effeHLcEpI7U9gAhhl` are not PM checks; no PM pre-advice compliance or clean/no-process-defect claim. No route escape claimed.
- **Counted unit 5/10 (2026-10-23):** Q89 multi-agent v2 phase 1 planning — route
  workflow-odd-secure; PM-dispatched `odd-apply`; planning artifact committed as
  `28d4a43` and assessed medium/`under_budget`; count
  explicitly authorized by the dispatch brief even though earlier planning units were not counted;
  no implementation, deployment, or native review claimed.

### Q57. PM layer: slim the orchestrator
- **Status:** PLANNED.
- **Prerequisites:** Q56. Coordinate with Q29c (user-owned orchestrator prompt).
- **Cap status (owner 2026-10-19):** the numeric orchestrator cap is DEFERRED to this item; the
  "about 8,000 characters" below is a planning target, not an enforced threshold. No threshold is
  invented here and `docs/PLAN.md` is unchanged.
- **Description:** forward contract (Q90 decision, 2026-10-23): `permission.task` routes to PM
  and Tiny only; the six `asi-review-*` lanes and `advisor-*` run on the PM; the orchestrator does
  assessment/consent/acknowledgement only and is not a lens. Host mutations are removed except
  `host_register_project`. Split `global-config/AGENTS.md`; update `WORKFLOW.md`,
  `workflow-route` and the adapters. The earlier "deny by default with `explore` and `pm-*`
  allowed" draft is SUPERSEDED by Q90; the numeric cap remains DEFERRED per Status above.

### Q60. PM layer: model assignment
- **Status:** PLANNED — seats selected by Q90 (2026-10-23); remaining implementation OPEN. Model-ID existence and seat/independence readiness remain open.
- **Prerequisites:** Q56.
- **Description:** PMs on `openai/gpt-6.1-sol`; writers on DeepSeek; move `advisor-design-pre`
  and `advisor-security-pre` off Sol; fallback chains keep a PM off its writer's family; exclude
  PMs from the Astra aliases. Owner decision: a cheaper PM for tiny-fix and documentation units.
- **Supersession (2026-10-23, Q90 decision 3):** the old PM-on-Sol assignment is SUPERSEDED:
  PM `glm-5.3-flash` high with `qwen3.8-flash` high fallback, Planner `openai/gpt-6.1-sol` high
  (xhigh for gate 1 on multi-step/high-risk). Writers remain DeepSeek; `advisor-design-pre` and
  `advisor-security-pre` move off Sol; PM/writer fallback family independence and the Astra
  exclusion remain requirements. That implementation is still OPEN; the cheaper PM for
  docs/tiny-fix is satisfied by the selected GLM seat, but deployment is UNVERIFIED.
- **Model-assignment update (2026-10-28, commit `3e2264d`, native review acknowledged with
  non-blocking findings only):** reliability lens `claude-haiku-5-5` `high`; both validators
  `openai/gpt-6.1-sol` `high` (native review actors excluded from Astra aliases in the plugin
  and verifier); `advisor-integration-pre` `mimo-v2.6-flash`; `advisor-integration-post` and
  `advisor-maintainability-pre` `glm-5.3-flash` `high`, so each advisory's pre and post differ.
  `minimax-m3.1-flash` has no seat. DONE for these seats. The PM seat is NOT done: `pm-odd` and
  `pm-systematic` now run `muse-spark-1.3-contributor` with no variant (owner, 2026-10-28, after a
  two-model trial against `mimo-v2.6-flash`; PM fallback stays the per-agent `qwen3.8-flash` then Gemini
  override, the verifier PM seat policy and tests updated). PM seat DONE; Q60's "cheaper PM" is met. Refuter, `gentle-ai-verify` versus the Planner and the DeepSeek `high`
  fallback review remain open. Refuter stays `grok-4.7` `high` (owner, 2026-10-28): rare (about 5 calls a week, about $0.25 each), separate family, routes to Command Code while Go is exhausted. Verifier tiers (commit `4507394`, four-lens native review approved, non-blocking findings only): `gentle-ai-verify-routine` (Haiku `high`) is the default verifier; `gentle-ai-verify` (Sol) when the Risk line names a high-risk item. DONE. M3.1 session/hang/Go-allowance acceptance is CLEARED (owner, 2026-10-28: `minimax-m3.1-flash` has run in other lenses without a hang); the open-gate wording further down in Q90 is historical. `minimax-m3.1-flash` returns on four recall-oriented `ce:review` personas (`performance`, `pattern-recognition`, `maintainability`, `agent-native`) for a family independent of every other seat; `project-standards` is on `mimo-v2.6-flash`; six Luna personas moved to `glm-5.3-flash` `high`. Deferred review findings: validator on Sol has no failover (by
  design, excluded from fallback); Astra tests skip without `bun` and assert by substring.

### Q61. PM layer: remaining routes and close
- **Status:** PLANNED.
- **Prerequisites:** Q57, Q58, Q59, Q60.
- **Description:** move the Systematic route to `pm-systematic` (SDD is retired by v4; `pm-sdd` was
  RETIRED by Q65 on 2026-10-11, so Q61 no longer lists it); remove
  `gentle-orchestrator-legacy`; `ce:compound`. Require relay-delivery proof from a dispatch
  outside the coordinating PM session, carrying a genuine provider-issued binding; Q54 showed
  reachability only, not delivery. Do not require the PM itself to dispatch or prove its own relay
  delivery. For V2,
  the four-level nesting must be probed in Q41, because V2 has no `subagent_depth` (Q43).

### Q62. Keep retired models aligned with seat assignments
- **Status:** PLANNED.
- **Prerequisites:** none.
- **Description:** resolve the maintenance gap between the retired-model list and seat
  assignments. Three seats in a row were blocked by the retired-model list; the list and
  assignments are maintained in different places, with no mechanism keeping them in sync.
  Define one authoritative relationship or a check that detects drift, then reconcile both
  records without blocking valid assignments accidentally.

### Q63. Native review CLI lifecycle and store-integrity blockers
- **Status:** BLOCKED (upstream CLI/schema gap; store repair unsupported); malformed compact-state
  lineages deferred pending the Gentle AI 4.x upgrade.
- **Prerequisites:** Gentle AI must publish a usable intended-untracked-selection schema and
  provide a supported repair path for malformed compact state. Installed build is 3.7.0 (stable);
  the owner is preparing for 4.x.
- **Source:** Native-review investigation of `review-df3efa401830a824` on Gentle AI 3.7.0,
  stable, protocol 1.5; findings recorded in `odd/tasks/pm-layer.md`.
- **Description:**
  - The lineage reached `correction_required` with
    `next_transition: intended_untracked_selection_required`, but the required exact
    `gentle-ai.review-intended-untracked-selection/v1` JSON schema is not exposed by the CLI.
    `gentle-ai review capabilities` lists 18 schemas, while `gentle-ai review schema` accepts
    only `capture-result-dry-run`, `refuter`, `reviewer`, and `validator`. The tested inputs
    `[]`, `{"intended":[]}`, and `--untracked-scope=exclude` were rejected with
    `invalid_request`. A lineage at this transition cannot be advanced through the CLI: this is
    a blocking CLI/schema gap.
  - `gentle-ai review inspect-authority` reported `complete: false`, `valid: false`, 10 compact
    entries, six `malformed_compact_state` entry diagnostics, and one valid recovery edge.
    `gentle-ai review repair --preflight` reported `status: unsupported`, six unsupported
    lineages, and zero eligible candidates; automatic repair is unavailable. Affected lineage
    IDs: `review-2a1bfe11a622fa3c`, `review-43365ff5c2bb5a93`,
    `review-59015664a1ffc9ea`, `review-64494052f59ee6b9`,
    `review-ca0b00d6638492b9`, `review-fb8e1806d1fc1169`. These pre-existing shared-store
    findings were reported by the CLI; no store files were inspected. The existing log entries
    locate the store at `.git/gentle-ai`.
  - Defer these six malformed compact-state lineages pending the Gentle AI 4.x upgrade. Do not
    file or comment on an upstream report while a published fix may exist in the pending release:
    the residue protocol forbids reporting when a fix is not verifiably absent. If 4.x ships
    without fixing this, an upstream report becomes appropriate then.
  - After upgrading, run `gentle-ai review inspect-authority` and confirm the six entries either
    read cleanly or are repairable, with `gentle-ai review repair --preflight` reporting eligible
    candidates. Record the outcome here. Also re-check the unpublished
    `gentle-ai.review-intended-untracked-selection/v1` schema after upgrading; this schema gap is
    separate from the malformed-state question and may or may not be affected by 4.x.
  - Run provider-returned lifecycle/recovery commands verbatim; do not append caller-authored
    flags. The recovery-command rule is already established in the gentle-ai v4 notes above
    (around line 590) and `docs/TODO-HISTORY.md` (2026-09-30 item 1, around line 104); this item
    reinforces rather than duplicates that rule.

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

### Q29. Decisions before upgrading (owner) — ALL DECIDED 2026-10-02
- **Status:** PLANNED, gated by "owner decides to upgrade".
- **Prerequisites:** none.
- **Source:** v4.0.0 release notes; `docs/PLAN.md` "Route for former-SDD work (proposed, v4)",
  "Memory and inter-agent communication".
- **Description:** decisions only; record each in `docs/PLAN.md` Recorded design decisions.
  - (a) DECIDED (owner, 2026-10-02): the full former-SDD route in `docs/PLAN.md` (ODD doc → `ce:brainstorm` → `ce:plan` → advice → `ce:work` → post-code advice → `ce:review` → native review → `ce:compound`).
  - (b) DECIDED (owner, 2026-10-01): Magic Context remains the default memory pathway
    throughout, and mandatory Engram instructions are removed.
    - On upgrade, override or disable v4's Engram `odd/<feature>/tasks` mirror; the ODD tracker
      mirror stays Magic Context.
    - Engram is at most the opt-in inter-agent channel (Q14).
    - See Q35 for removal and enforcement.
  - (c) DECIDED (owner, 2026-10-02): keep a user-owned `gentle-orchestrator` prompt, rebuilt from
    v4's managed OpenCode prompt (`internal/assets/opencode/orchestrator.md` at v4.0.0) as the base,
    with our secure rules in marked blocks so upstream changes show as diffs. The verifier keeps
    restoring it after every sync.
  - (d) DECIDED (owner, 2026-10-02): agent mapping, keeping the proven cross-family
    writer/verifier pair:

    | role | agent | model (from) |
    |---|---|---|
    | explore | `gentle-ai-explore` | deepseek-v4.1-flash (our `explore`) |
    | write, cloud | `gentle-ai-worker` | deepseek-v4.1-flash (`sdd-apply`) |
    | write, local | `gentle-ai-worker-local` (ours) | kinver/professional (`sdd-apply-local`) |
    | verify | `gentle-ai-verify` | gpt-6.1-sol (`sdd-verify`) |
    | execution fallback | `general` | gpt-6-luna (unchanged) |
    | retired | `sdd-*` | — |

    The definitions are user-owned, with sandbox tools, the search contract and the Magic Context
    adapter carried over. The per-session write-path choice (`session-decisions.md:11-17`) maps
    to `gentle-ai-worker` vs `gentle-ai-worker-local`. The verifier's writer/verifier diversity
    check (`verify-workflow.sh:2273`) moves to the `gentle-ai-worker`/`gentle-ai-verify` pair.
    Keep `asi-review-*`, `advisor-*`, `jd-*` and Astra aliases, re-checking family diversity.

### Q68. Sandbox lifecycle ordering in the worker prompts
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

### Q71. PM-handoff prompt gaps (orchestrator brief schema + PM complete-memory read)
- **Status:** PLANNED (source not yet written).
- **Prerequisites:** none. Part of the Q56 pilot prerequisites.
- **Source:** observed live `pm-odd` smoke tests 2026-10-15 (an incomplete `pm-unit-brief/v1`
  rejected with `BRIEF_SCHEMA_INCOMPLETE`; a mirror-readback claim rejected with
  `MIRROR_COMPLETE_READBACK_UNAVAILABLE`); tracker `odd/tasks/q71-pm-handoff-prompts.md`.
- **Description:** teach the orchestrator prompt the `pm-unit-brief/v1` required-field list (via
  `overlay.md`, assembled into `global-config/opencode.json:590`) and teach BOTH PM prompts
  (`pm-odd` `:1921`, `pm-systematic` `:2041`) the `ctx_memory` `action: "get"` complete-read
  mechanism, with a committed per-agent test and non-vacuous positive controls. Tracker:
  `odd/tasks/q71-pm-handoff-prompts.md`.

### Q72. Tiny-fix route (direct delegation, no PM, no tracker)
- **Status:** PLANNED.
- **Prerequisites:** none. Part of the PM-layer completion work on `chore/pm-layer-completion`.
- **Source:** gentle-ai v4.2.0 INLINE boundary (PR #5530 / issue #5529) cannot map onto a read-only
  orchestrator; tracker `odd/tasks/q72-tiny-fix-route.md`.
- **Description:** add a tiny-fix route for genuinely tiny work (a few lines or a config value) as a
  direct delegation with no PM, no ODD tracker, no advice record and no review slices, available to
  the orchestrator and both PMs. T1 gives the routing guard a tiny-fix exemption (with a paired
  non-vacuous test), adds `gentle-ai-worker` and `gentle-ai-verify` to both PM task allowlists, edits
  the `WORKFLOW.md` `Tiny fix` row and its escalation-only backstop, aligns the three route skills,
  adds the tiny-fix option to both PM prompts, and adds `tests/test_pm_task_allowlists.py`. Tracker:
  `odd/tasks/q72-tiny-fix-route.md`.

### Q73. Native-review slice cadence
- **Status:** PLANNED (T0 tracker + advice + queue entry created; T1 pending). Tracker:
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

### Q74. Tiny-fix writer model independence
- **Status:** PLANNED.
- **Prerequisites:** none. Part of the PM-layer completion work on `chore/pm-layer-completion`.
- **Source:** owner decision 2026-10-15 narrows writer-model independence to the tiny-fix route, where
  the orchestrator directly dispatches the writer; tracker `odd/tasks/q74-writer-model-independence.md`.
- **Description:** re-point the tiny-fix writer from `gentle-ai-worker` (DeepSeek) to `general`
  (`openai/gpt-6-luna`) across every route surface; add and pin the orchestrator↔tiny-fix-writer
  independence clause; add `tests/test_model_independence.py` with a same-family positive control.
  PM-dispatched writer work is already independent because PMs run `openai/gpt-6.1-sol` and dispatch
  `odd-apply` (DeepSeek), so do not re-point those models. Record PM↔`gentle-ai-verify` Sol sharing
  and Astra-alias collapse as waivers. Full scope, constraints and acceptance criteria are in the
  tracker.

### Q75. Tiny-fix permit race: bind the permit to the intended child
- **Status:** PLANNED (T0 tracker + advice + queue entry created; T1 pending). Tracker:
  `odd/tasks/q75-tiny-fix-permit-race.md`.
- **Prerequisites:** none. Part of the PM-layer completion work on `chore/pm-layer-completion`.
- **Source:** Q72 T1a review finding `R3-tiny-fix-permit-race`: the first `session.created` from a parent consumes its pending tiny-fix permit using only `parentID`; two independent pre-code advisors graded this a BLOCKER. See `odd/advice/q75-tiny-fix-permit-race.md`.
- **Description:** bind the one-shot permit to the intended writer using a parent-keyed candidate set plus an observed child-agent match; normalize `-local` and `-astra` writer variants; cover non-writer-first sibling races and the PM-dispatched path. Resolve whether child `chat.message` events arrive with the agent, or fail closed. Preserve one-shot, TTL, own-session-only behavior and all five existing `1d` cases. Correct or cover Q72's erroneous claim that an Astra permit case exists at `tests/routing-guard/routing-guard.test.ts:1056-1061` (that range is the PM adapter alias test).

### Q77. PM mirror readback under Magic Context 0.46
- **Status:** PLANNED.
- **Prerequisites:** none. Part of the PM-layer completion work on `chore/pm-layer-completion`.
- **Source:** owner-confirmed Magic Context 0.46 subagent tool surface and two live `pm-odd` BLOCKED results (2026-10-17); tracker `odd/tasks/q77-pm-mirror-readback.md`.
- **Description:** make `docs/specs/pm-handoff.md`'s mandatory tracker/mirror readback achievable without registering `ctx_memory` for subagents (removed by design). U1 adds `tracker_sha256` and `mirror_sha256` to the brief, has the PM hash the committed tracker file independently and compare it with the supplied tracker hash, specifies BLOCKED outcomes, records the comparison/method in the result envelope, preserves metadata-worker mirror-write ownership, and adds a schema test. U2 updates the orchestrator overlay, both PM prompts and regeneration chain. The live runtime falsifier is HOST-ONLY. Full scope and acceptance criteria: `odd/tasks/q77-pm-mirror-readback.md`.

### Q79. Deterministic mirror-write ownership

- **Reconciled 28/11/26 (git-checked):** PROPOSED CLOSE (owner): source complete, branch merged or deleted; native review of A/B/C never recorded. Waive or close.
- **Status:** SOURCE/PREDICATE COMPLETE for D/E (2026-10-23); units A/B/C are source-complete but NOT natively reviewed. D/E source was present; execution checks: prompt-source 29 OK including the real extracted PY heredoc equality control, PM handoff 26 OK, PM layer 13 OK, anchor 11 OK (39 anchors/99 tokens), full Python 244 OK (zero failures/errors), `bash -n` rc 0, JSON parse rc 0; extracted D predicates produced the expected mismatch codes, and the actual E heredoc returned rc 0/5/2/1/4 for real/mutation/invalid-config/assembler-failure/timeout. Explicit limitation: extracted/stubbed predicate proof only; the full host verifier was NOT run, the live synthetic mirror falsifier is pending, the deterministic mirror tool is unimplemented, and mirror write/verification was NOT performed. The A/B/C native review gap remains OPEN. Q56 counted unit 3/10 (2026-10-22); metadata commit PENDING-COMMIT.
- **Prerequisites:** none. Part of the PM-layer completion work on `chore/q72-t1b-tiny-fix-contract`.
- **Source:** owner decision 2026-10-18: a DETERMINISTIC host tool owns tracker-mirror write and verify; explicitly retract Q77's metadata-worker ownership decision. Magic Context 0.46 removed `ctx_memory` from subagents by design.
- **Description:** correct the contradictory `pm-handoff.md` ownership contract and `metadata_work_unit` envelope semantics; update the orchestrator overlay and its `## Key Learnings` chain, `WORKFLOW.md`, and `odd-and-review.md`; complete the seven-step prompt regeneration atomically; add the `ctx_note` residue guard, F13 embedded-prompt/assembler verifier check, correct `systematicMemoryPolicy`, and resolve the `explore` grant. If the deterministic host tool has not landed, record that mirror write is not performed rather than implying a successful write/readback. Explicitly retract Q77 in `CLAIM-RETRACTIONS.md`. Full scope and checks: `odd/tasks/q79-mirror-write-ownership.md`; pre-code advice: `odd/advice/q79-mirror-write-ownership.md`.

### Q80. Guard: advisory-strategy unit C
- **Status:** BLOCKED (resume after PM-layer completion).
- **Prerequisites:** PM-layer completion (Q56-Q61).
- **Source:** `odd/tasks/q72-tiny-fix-route.md:38` (currently listed only as out of scope); pre-code advisory findings recorded in the audit that identified this gap.
- **Description:** GUARD work, to be resumed after the PM layer. Resolve the 12 advisory findings before implementation: (1) `ROUTE_STAGES` has no post-code stage; (2) `ce:review` replacing post-code advisors is not representable; (3) “end of ODD” does not survive the review-cadence slice rule; (4) warning-only enforcement implies a documentation-only obligation; (5) the verifier checks prose presence, not behaviour; (6) the external-lane skip clause cannot be recorded; (7) the on-demand clause has no decision criteria; (8) before-commit conflicts with end-of-ODD sequencing; (9) vacuous-pass traps require positive controls; (10) identify the tests and anchor rows to change; (11) reconcile ownership disagreement among `WORKFLOW.md`, `overlay.md`, and `pm-handoff.md`; (12) distinguish post-code advice from the staged reviewability receipt.

### Q81. Guard: record skipped external-advisor use
- **Status:** BLOCKED (resume after PM-layer completion; design required).
- **Prerequisites:** PM-layer completion (Q56-Q61).
- **Source:** `WORKFLOW.md:507-523,533`; the audit found no skip field in `odd/advice/**`, the brief schema, or the result envelope.
- **Description:** Design how to record a SKIPPED external-advisor use. `selection.rule` currently names selection rules only, and a missing advice record is a blocked gate, never a silent skip; define and test an explicit skip representation and its required rationale/evidence rather than treating absence as skip.

### Q82. Guard: add ODD post-code and review stages
- **Status:** BLOCKED (resume after PM-layer completion).
- **Prerequisites:** PM-layer completion (Q56-Q61); coordinate with Q28.
- **Source:** `global-config/plugins/lib/routing-guard-helpers.ts:74-110` (`workflow-odd-secure` currently has `advice` and `tracker` stages); `docs/TODO.md` Q28:429-430; `odd/tasks/routing-guard-keys.md:114`.
- **Description:** Add a post-code stage to ODD `ROUTE_STAGES` and make `ce:review` satisfy an ODD review stage where applicable. Q28 mentions a guard stage but no item owns it, and the `ce:review` half is unrecorded; reconcile this with the current description of ODD review as a CONTINUOUS STATE, not an artifact.

### Q83. Guard: reconcile the three writer lists
- **Status:** BLOCKED (resume after PM-layer completion).
- **Prerequisites:** PM-layer completion (Q56-Q61); coordinate with Q28.
- **Source:** `global-config/plugins/lib/routing-guard-helpers.ts:18-19` (`ODD_SPECIALIST_WRITERS`, 13 writers); `global-config/skills/workflow-odd-secure/SKILL.md:15` (names only `odd-apply`); `docs/specs/routing-guard-q03.md:46` (Q28 assignment by name).
- **Description:** Enumerate and reconcile the guard's 13 `ODD_SPECIALIST_WRITERS`, the ODD route skill's `odd-apply` writer naming, and `pm-odd`'s task allowlist. Q28 assigned this drift by name, but no item records the three lists or their comparison.

### Q84. Reconcile post-code advice sequencing drift
- **Status:** BLOCKED (resume after PM-layer completion).
- **Prerequisites:** PM-layer completion (Q56-Q61).
- **Source:** `WORKFLOW.md:471,520`; `docs/specs/pm-handoff.md:23`; `global-config/prompts/gentle-orchestrator/overlay.md:199`.
- **Description:** Reconcile the three normative surfaces: `WORKFLOW.md` and `pm-handoff.md` say post-code advice runs BEFORE the work-unit commit, while the orchestrator overlay says it runs against the COMMITTED implementation snapshot before the native review entry. Record the agreed sequence and keep all three surfaces consistent.

### Q86. Record the ce:review contract parameters

- **Reconciled 28/11/26 (git-checked):** PARKED: only unit 1 (`83bdeea`) merged; no later units.
- **Status:** IN PROGRESS — unit `q86-ce-review-contract-u1` (documentation) SOURCE COMPLETE at `83bdeeab3d9f3bf430c54d4ffbb00e097e1856cd`; PM accepted PM01–PM05; metadata closure PENDING-PM-COMMIT/assessment (assess from retained boundary `77b4df8f1955fb8bc9255c3cde6a7246be5fed87`). Open follow-ups remain; whole Q86 is not solved.
- **Prerequisites:** none.
- **Source:** external agent `agent-sandbox-integration` supplied the contract parameters for the
  `ce:review` helper; tracker `odd/tasks/q86-ce-review-parameters.md`.
- **Description:** current documentation contract revision (unit `q86-ce-review-contract-u1`):
  sixteen NORMATIVE parameters with stable, named `CEV-*` refusal codes now live in `WORKFLOW.md`
  and the tracker; every refusal names its code and the applicable field, cap, observed size, path,
  or policy detail. Reviewer delivery and helper byte custody are BOTH UNRESOLVED; no mechanism is
  selected or claimed solved. The ASTRA caller-alias question remains OPEN and uninvestigated. Q56
  counted unit 4/10 (2026-10-23): source committed at `83bdeea`; PM accepted PM01–PM05;
  correction_rounds_used 1; source assessment medium / `under_budget` / `review_due=false` with
  boundary `77b4df8` retained. Metadata commit and assessment are PM-owned and pending. The
  former reviewer-delivery RESOLVED claim is retracted in `CLAIM-RETRACTIONS.md`.
- **Deferred follow-up (not this unit, not authorized executable work):** drift-guard test for the
  contract codes; prerequisites are this contract revision and an explicit future code
  authorization.

### Q87. Finite verification budget by task type

- **Reconciled 28/11/26 (git-checked):** Source complete on main (`30f7665`, `5a8a8ab`, `8437aa3`); live activation not performed.
- **Status:** IN PROGRESS — SOURCE COMPLETE (U2a + U2b); deployment/live activation not performed.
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

### Q91. Planner tier (renumbered from the unmerged Q67 plan on docs/pm-planner-delegation, 9938cd1)
- **Status:** PLANNED.
- **Prerequisites:** Q90.
- **Description:** Placeholder for the unmerged planner tier; Q90 owns the forward decisions.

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

### Q45. Workflow documents for V2
- **Status:** PLANNED; folded into Q96 (2026-11-01), which now carries the WORKFLOW.md and CLAUDE.md
  V1-only wording. The scope below stays as the record of what was identified.
- **Prerequisites:** Q41, gentle-ai v4 (Q29-Q39).
- **Description:**
  - `WORKFLOW.md:142`, `:165` ("OpenCode V1 v8 review work"; "V2 native review remains
    unavailable") and the `asi-review-*` relay lane text (`:173-177`): rewrite for gentle-ai v4's
    V2 relay. Owner decision: the reviews stay on in-OpenCode agents (decided), but the relay
    mechanism changes to gentle-ai's managed V2 review transport.
  - Note that V2 reads `AGENTS.md` only, never `CLAUDE.md`.
  - Update the routing-guard and plugin-order notes for the refusal-skips-later-hooks limitation.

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

### Q48. Forward-compatibility rule and lint

- **Reconciled 28/11/26 (git-checked):** READY, NOT STARTED.
- **Status:** READY.
- **Prerequisites:** none for the rule; the lint is easiest after Q26 (anchors).
- **Source:** owner, 2026-10-02 (`docs/PLAN.md` Constraints).
- **Description:**
  - Add the forward-compatible-by-default rule to `WORKFLOW.md` (global tooling section) and to
    the delegation brief for writers.
  - Add a verifier check (advisory-only until Q28 lists it as enforced) that flags NEW
    occurrences on a branch relative to `main`:
    - SDD agents, skills or `host_sdd_*` grants;
    - `strict_tdd`;
    - V1-only plugin entrypoints without a V2 `Plugin.define` in this repo's plugins;
    - new "Gentle AI 3.x" or "OpenCode V1" literal headings.
  - Existing occurrences stay until their upgrade item removes them.

### Q49. Upgrade readiness dry-run (detect drift between main and the upgrade branches early)
- **Status:** PLANNED.
- **Prerequisites:** Q36 apply tool (`--dry-run`), and the upgrade branches once they exist.
- **Source:** owner, 2026-10-02.
- **Description:**
  - A read-only mode (verifier flag or a standalone script) that:
    - test-rebases the v4 and V2 branches onto current `main` in a throwaway worktree under the
      home directory, never `/tmp` (CodeGraph worktree rule);
    - runs the change-set `apply --dry-run` against the current live files.
  - Reports rebase conflicts and conflict-skipped operations, and changes nothing.
  - Run it after each merged work unit that touches `global-config/`, `WORKFLOW.md`, skills or
    the verifier.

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
- **Owner decision (2026-11-10):** Paperclip should ultimately run as a user service (item 10). Owner answers 2026-11-10, verbatim: "1. No 2. Before apply 3. Yes approve both 4. Yes 5. Yes after review and when all sessions are idle 6. Discard  7. Yes 8. Yes allow, does not need to ask, 9. Keep them 10. Ultimately should be a user service 11. Yes"
- **Status:** PLANNED. **Prerequisites:** none. Runs in parallel with all OpenCode 2 work. **Source:** owner, 2026-11-08.
- **README review DONE (2026-11-11, D13; read-only clone of github.com/paperclipai/paperclip at `d9d5958`, nothing run; Tier 2 spot-checked telemetry, adapter restriction and the HTTP allowlist):** built-in systemd user unit (`paperclipai service install`), Node >= 24.11, embedded Postgres (port 54329), UI/API port 3100, data under `~/.paperclip`, `PAPERCLIP_BIND=loopback` by default. D21 fit: restrict to `PAPERCLIP_ADAPTERS=[{"adapterType":"http"}]` (other types rejected at agent creation; heartbeat-time enforcement for existing agents UNKNOWN); the `http` adapter POSTs each heartbeat to a bridge, which would ask Orca to launch; agents report back over REST with agent keys (issues, comments, cost-events with `billingType` and `costStatus: unpriced`). Budgets and approvals are enforced in code, but only for runs Paperclip dispatches. Surprises: telemetry and the announcements feed are on by default; `local_trusted` mode has no API auth on loopback; the HTTP adapter refuses loopback targets unless `PAPERCLIP_HTTP_ADAPTER_PRIVATE_ENDPOINT_ALLOWLIST` is set; `*_local` adapters default `dangerouslySkipPermissions`/bypass to true (moot when disabled); quota reading needs subscription credentials stored in Paperclip; onboarding seed defaults to `claude_local`; fast release cadence, pin a version. Next: owner decision on install shape and auth mode; spec the bridge (Paperclip http adapter -> Orca launch).
- **Bridge spec DRAFTED (2026-11-11):** `docs/specs/paperclip-orca-bridge.md` (bridge between Paperclip's http adapter and Orca `worker-start --run`; agent map for opencode2, codex, claude, with antigravity owner-driven only). An Antigravity parallel plan (owner-pasted, read-only) was checked against the files and folded in (spec section 9): the bridge is the only Paperclip REST client, so agents hold no Paperclip key and this supersedes the README-review note that agents report over REST; no raw `orca terminal send` dispatches; a watch cursor kept on disk; the completion signal is an open decision because sandboxed masters cannot send `worker_done`. Phases, in order: (1) owner install, alongside (2) the Orca gap fixes (the `dispatch-worker.sh` retain fix and dispatch-id check, a watch cursor, the completion-signal decision); then (3) bridge inbound, once the `dispatch-worker.sh` fix is in; (4) bridge outbound, once 2 and 3 are done; (5) one real task across two repositories, once 1 and 4 are done. Every `scripts/**` unit gets a Codex review with a SECURITY section, then the owner commits it. Codex review (2026-11-11): FLAWS_FOUND on ab17ee7 (33 claim verdicts; HIGH: existing non-http agents still run when their adapter is disabled, so an audit and quarantine is needed before start; the bridge needs a dedicated company board identity, because the cost API refuses another agent's costs; forged or replayed wakes need assignment binding and dedup; a dead handle must not start a duplicate master). The first Codex session's patch was lost in delivery; a recovery Codex rewrote the spec (410 lines, S1-S16 across the five phases, a SECURITY section), and Tier 2 spot-checked the three source-backed HIGH claims in Paperclip d9d5958 (agents.ts:1883-1885, http/execute.ts:11,40-50, costs.ts:195-198). **Owner decision (2026-11-12, verbatim):** "I approve the spec and the advised options for the 3 questions" (bridge in `scripts/`, Python stdlib; assignment and comment wakes only; sync split by direction). Spec APPROVED. Next: phase 1 (owner install and hardening) and phase 2 (Orca gaps) can start in parallel.
- **Description:** Download Paperclip, review its README (D13), disable its local CLI adapters (D21, OPEN-10) and record tickets and cost-events for one real task across two repos with Orca launching every agent. Define the Paperclip issue fields and who keeps them in step with the repo trackers (D14, OPEN-5). Confirms or kills spec sections 7 and 10. Read-only on the repos; the install location and the Paperclip attach path need an owner decision before any nono change.
- **Owner decisions (2026-11-08):** (1) OPEN-6 provider terms: an agent prepares a cited per-provider summary and the owner decides and signs; owner's working belief, to be checked against the quotes, is that only Google prohibits direction by another agent; a silent clause is not permission. (2) Attach path: host-side only (Orca launches Tier 5; Paperclip reads published state or a host-side bridge calls its REST API; Paperclip never launches or attaches to a CLI); no nono profile change and no sandbox-to-Paperclip access; the OPEN-11 Engram probe runs separately, read-only, and any profile change is a later owner decision. (3) Install location is deferred until the README review says which options are real; the README review (download, S36/S44) starts now and is read-only.

### Q120. Usage ledger and one-week baseline per subscription (Track A; D6, D25, OPEN-14)

- **Reconciled 28/11/26 (git-checked):** Code merged (`d57becb`). Baseline week ends 29/11/26; then set thresholds. `docs/q120-u4b` pending.
- **Status:** CODE MERGED (2026-11-20, U1-U4a at `d57becb`); live baseline week 2026-11-23..29 pending, thresholds wait for it. Worktree `~/ai-workspace/worktrees/workflow_optimisation/q120-usage-ledger`, branch `feat/q120-usage-ledger` from workflow `main` `cd0f84d`. Steps: Tier 2 initial plan with Opus review (advisor ladder trigger 3), Codex spec (D1), then a workflow master. Was: IN PROGRESS (2026-11-20, owner: "progressing with q120"); was: PLANNED. **Prerequisites:** none. **Source:** owner, 2026-11-08.
- **Description:** Metering first (D6 makes feasibility a gate). Build the ledger in `workflow_optimisation`, capture a one-week baseline (7 consecutive local dates) per subscription, and feed the numbers to Q103 and Q112.
- **Owner decisions (2026-11-08):** (1) baseline runs one week, not one day, because usage differs by weekday; thresholds wait for it. (2) Ingest `opencode.db` for what it covers; Sol is moving out of OpenCode (external review) and Luna's use is low, so the OAuth blind spot is accepted for the rest; the planner and `gentle-ai-verify` seats are on Sol today and need a new model when it moves (queue separately; Q99 assumes Sol on the verifier). (3) Threshold authority: an agent prepares the usage review with evidence and the owner approves any limit in the daily review of the work; no limit changes without it.

### Q121. Tier 3 prompt flow (Track A; D12)
- **Status:** PLANNED. **Prerequisites:** Q120 (baseline) for sizing; the role files in `roles/` already exist. **Source:** owner, 2026-11-08.
- **Description:** Tier 2 drafts, the owner reviews and pastes. Define the draft format, where drafts are stored, and how the result returns to Tier 2.

### Q122. Jev input-size check, plan-comparison gate and advisor step before delegation (Track A; D17, D18, section 9)
- **Status:** PLANNED (partly delivered: the advisor triggers in `~/.claude/rules/advisor.md`). **Prerequisites:** none for the input-size check; the calibration run (spec section 12 item 5) sets thresholds. **Source:** owner, 2026-11-08.
- **Description:** Add the Jev input-size check and the plan-comparison gate to Tier 2; verify the advisor step is in the delegation path; run the calibration on past stages.

### Q123. Per-role wording of the minimality principles (Track A; D19, section 14)
- **Status:** PLANNED. **Prerequisites:** none. **Source:** owner, 2026-11-08.
- **Description:** Apply the minimality principles to `roles/tier-1.md`, `tier-2.md`, `tier-2s.md`, `tier-4.md`. The OpenCode seats' wording is covered in Q102 and Q113.

### Q124. Tier 4 Codex spec role and result review (Track A; spec D22, section 13)

- **Reconciled 28/11/26 (git-checked):** PROPOSED CLOSE (owner): spec role in use (Q90, Q108, Q120); only the tier-4 sign-off is open.
- **Status:** PARTIAL: `roles/tier-4.md` and `roles/codex-commands.md` exist and Codex has reviewed Q106 and Q107 work. Open: Codex writes the spec for a stage (section 12 item 4), and the tier-4 spec-review section is still marked pending owner review. **Source:** owner, 2026-11-08.

### Q126. CodeGraph is read-only in worktree sessions (nono profile grants per-project `.codegraph` only)

- **Reconciled 28/11/26 (git-checked):** Grant `68dfe8a` merged and proven. Verifier check missing. V1 profile part obsolete.
- **Status:** PROVEN, VERIFIER CHECK AND V1 PROFILE OPEN (2026-11-08). Grant committed in the sandbox repo (`68dfe8a`, on `master` at b2d904e), installed, and `secure-opencode-v2.service` restarted. Proof (dispatch `ctx_ae836ccfa892`, Q114 session in `q107-relay-roots`): one `codegraph_codegraph_explore` call with `projectPath` set to the worktree answered with no read-only error (157 symbols across 22 files; `releaseReservation` at `broker/src/service.ts:4992`, `LifecycleClaim` at `:2494`). The earlier "CodeGraph is unavailable (read-only DB)" did not reproduce. Note: the call needs `projectPath` set to the worktree. Open: a verifier check that the V2 profile carries the `.codegraph` grant, the same grant in the V1 profile if V1 stays as rollback, and worktrees outside `~/ai-workspace/worktrees` stay uncovered.
- **Evidence:** every worktree has a `.codegraph/` (made by `scripts/codegraph-ensure.sh`) and the MCP shows Connected, but `~/.config/nono/profiles/opencode-v2-secure.json` lists write grants per project `.codegraph` (lines 34-58) and none under `~/ai-workspace/worktrees/`. The tool exists (`codegraph_codegraph_explore`); the sandbox makes its SQLite DB read-only.
- **Description:** grant write on `.codegraph` under the worktree root in both nono profiles (check whether nono accepts a glob or needs `register-project` worktree-root mode, D36), then prove with a worktree session that `codegraph_codegraph_explore` answers. Add a verifier check that fails when the worktree root has no `.codegraph` grant.

### Q127. Review session transcripts for contract non-adherence (owner, 2026-11-08)
- **Status:** PLANNED. **Prerequisites:** none; feeds Q104, Q111, Q113. **Source:** owner, 2026-11-08.
- **First cases (owner, 2026-11-08):** (1) Q114 `pm-odd` (`ses_e46079d08ffeCJOJP3V3wC76Z7`) went to writers with no Planner and no advice although the unit's Risk line names items 4 and 1: find out whether the Planner was never dispatched, was refused (Q105), or was skipped. (2) Q115 (Risk items 3 and 5) went to a `general` writer directly, and the Track A docs unit did the same (that one is within the Documentation row). Route-table defect to fix with Q113: `WORKFLOW.md:179` "Global tooling change" is "delegate in-repo source change" with no plan or advice step, so a unit whose Risk line names a high-risk item must route through the Planner and the advisors the handoff selects, and the owner's "advice is mandatory for every non-trivial change" rule must be stated in the OpenCode contract, not only in `CLAUDE.md`. Orchestrator briefs (Tier 2) name the Risk line and never the route.
- **Findings (transcript read, 2026-11-08; sources: `opencode.db` `session_message`, `routing-guard.log`):** (a) `pm-odd` dispatched only `odd-apply`; no Planner or advisor call and no refusal text, so the Planner was skipped, not blocked. (b) [CORRECTED by owner 2026-11-08: the guard is warning-only and blocks nothing; it LOGGED these, it did not stop the work. The real stops were the broker (`PLAN_ROOT_PROTECTED`) and an environmental `Permission denied: 'node'`. The stall is not shown to follow from the skipped steps.] The routing guard logged: `odd-apply` dispatch was flagged "before advice record odd/advice/<change>.md exists" and "before tracker stage artifact exists", and the Q115 writer logged about 25 `sandbox_write`/`sandbox_edit` refusals ("workflow-odd-secure bootstrap: write ... before tracker stage artifact exists"). (c) `pm-odd` loaded only `workflow-odd-secure` (not `workflow-route`, which the guard names), and could not find `docs/specs/pm-handoff.md` in the worktree (host_git_head C6 not shipped). (d) The writer's `sandbox_edit` of the tracker was refused with `PLAN_ROOT_PROTECTED`; `pm-odd` reported BLOCKED with "no Risk line was supplied", although the Tier 2 brief carried one, so the Risk line was lost between orchestrator and PM. (e) No CodeGraph call by `pm-odd`; the read-only DB failure is in the orchestrator session (Q126).
- **Owner decision (2026-11-08):** the Q114 and Q115 route violations are accepted: the Tier 2 brief was very specific, so they are evidence for refinement, not a defect in the work done. No corrective message is sent.
- **Description:** Read the Run's OpenCode 2 transcripts and classify each deviation from the role contract by cause: brief gave code-level instructions instead of the outcome; skill or handover not found or not read (V2 skills root lacks `work-unit-commits` and `chained-pr`, Q116); tool unavailable (Q126); prompt silent or ambiguous. Output: a table of deviations with the prompt or AGENTS.md line that should change. The OpenCode 2 `AGENTS.md` and each agent's system prompt must then say explicitly where to find skills and handovers and which tool does which job. Q113 carries the rewrite.

### Q102. Multi-tier orchestration, Track B: OpenCode workflow narrowing and sandbox changes
- **P1e (2026-11-16):** sandbox master `term_e4833801…`, worktree `reaper-churn`, branch `feat/q102-p1e-advance-consent` from `cea9a19e`. Plan rev2 Gate 1 PASS (on `refs/odd/feat/q102-p1e-advance-consent`): gentle-ai cannot take consent in advance, so the broker keeps an owner-only record keyed (project, owner-declared change label, end-of-day expiry), label bound at `chainCreate`, consumed in `buildReviewStartOp`. Units: t2 consent store (dispatched `ctx_b1f99c78f5f7`), t3 consume/void/expiry, t4 native review on the stage clone (own plan). Accepted residual: a same-label Gate-1 escalation voids consent only via an explicit `reviewConsentRevoke`; end-of-day expiry bounds a missed call.
- **P1b (2026-11-13):** dispatched to a fresh master (`term_594b1b21`, `ctx_c54109262e22`) through `pm-odd` with its own writer. Planner Gate 1 = ESCALATE (msg_7f0f28b21cb8, plan r2 `3499cae`, gate `5a5d99b`): ratified D3 option B is guard-incompatible, because `clone` is an execution-bearing subcommand, so `hardenGitArgv` calls `assertRepositoryLocalConfigSafe(cwd)`, which fails closed when the cwd (the clone parent) has no `.git` (`broker/src/gitguard.ts:207,255-264,562-583`), and a caller `-C` is refused (`:230-233`); verified by Tier 2. **Tier 2 decision (D3 revision):** clone cwd = the canonical source repository root (the guard then checks the source repository's local config), target an absolute argv path, checkout and post-checks with cwd = the clone, no `gitguard.ts` edit, no `git -C`. The Planner re-issues Gate 1 on r3.
- **P1b Gate 1 PASS and size exception (2026-11-13):** plan r3 passed Gate 1; frozen writer result `6ab3bea2` (six allowed paths) is 861 authored lines / 44,862 bytes, over the 400-line cap. Master asked split (Option 1) or exception (Option 2) in msg_fdf84391cfad. Owner, verbatim: "Single slice". Option 2 sent to `term_594b1b21`: owner review-size-exception for the one coherent security slice, install approved, then Gate 2; commit stays with the owner. Risk carried: native review may refuse the candidate as `lens_context_budget_exceeded`. **Superseded (2026-11-13):** Gate 2 fixes grew the change to 1,243 authored lines (tracker commit `85b4fcc`; broker paths uncommitted); asked whether the exception still stood, owner, verbatim: "We should split". Master asked for a slice plan (about 400 lines each, own tests, sequential), Codex and owner commit per slice. **Split plan approved (2026-11-13):** five slices P (git adapter, contracts), A (clone materialisation), B (clone-aware runtime resolution), C (service composition and authority; carries the missing `ChainRecord`/`StageStatus` import at `service.ts:7180`), D (real-Git composition proof). Each proven in a standalone clone; staged with `git apply --cached` so the working tree keeps the rest; backups in the tracker `backups/` (ignored). Typecheck gap: `tsc --noEmit` fails TS2688 (no bun types). **Slice P COMMITTED** by owner as `76d3654` (+194/-3): Codex FLAWS_FOUND msg_6d830600543a (linked-worktree `.git` test, MEDIUM), fixed with a fixture repo, PASS msg_a00aa0d14f09. Note: `pm-odd` returned ROUTE_DISPUTED on the fix round, so a sandbox writer made it (routing follow-up). **Slice A COMMITTED** by owner as `4b08323` (+365): rebuilt on host, sha256 `6fe42dd3…` matched, 64/0; Codex PASS msg_99885ae8ac69 with one LOW advisory (`broker/src/review-clone.ts:373,380`, lstat/realpath errors escape without a `ReviewCloneError` phase; carry into slice B); Codex caveat: mock tests do not prove real-Git mode preservation or failure cleanup, so slice D stays required. **Native review consent (2026-11-13):** Tier 2 asked "Do you consent to two native reviews, slice P (`7758f0f..76d3654`) first and then slice A (`76d3654..4b08323`)?"; owner, verbatim: "Yes". Dispatched to the P1b master as `ctx_9a12b4a8dc32`. First attempt blocked (`managed_assets_outdated`; P range not addressable because assess evaluates base-ref..HEAD). Owner ran `gentle-ai sync --agent opencode`. **Slice A native review APPROVED** (`ctx_f8a29d4a5ff4`, lineage `review-0a278083658d5609`, medium, lens review-reliability, authority consumed). Informational warnings for slice B, all `broker/src/review-clone.ts`: R3-001 line 284, the reserved leaf is built from the raw `stateDir` while the postcondition (336, 380-382) needs `realpath(clonePath) == clonePath`, so a symlinked `stateDir` component refuses every time and leaves a reserved leaf; R3-002 lines 403-404, untested `GitGuardError` guard-phase, generic spawn-failure, `stderrTruncated` and null-exit branches; R3-003 line 399, `timeoutMs` (default 120000) forwarding unasserted. Plus the Codex LOW at 373,380. **Slice P native review not obtained:** a P-only candidate needs a registered project root with HEAD `76d3654` (separate clone + `host_register_project` + broker restart); consent for P remains unused. **Slice P CLOSED by explicit owner decision (2026-11-13)**, owner, verbatim: "Close p by decision". This closure is not native review of P; P is Codex PASS only, and its adapter is exercised by the native reviews of later slices (C composes it). Native-reviewed boundary for P1b: `4b08323`. **Slice B:** proof sha `4f100fb7` (197 lines); Codex FLAWS msg_f69c2e4717fd (F1 MEDIUM clone-prefixed `..` escaping to an approved root, `sdd-runtime.ts:616-620`; F2 LOW masked fixtures). Fix delivery through the sandbox failed three times (inline delta corrupt, pool 4/4, Q145); discard also refused by the same clean-proof check. **Owner override (2026-11-13):** Tier 2 asked "Do you grant that override for the slice B fix?"; owner, verbatim: "yes". Tier 2 wrote the fix in a host scratch clone: 55/0, 213 assertions, build OK, controls bite (no F1 guard 54/1; old fixture 52/3). Fixed slice B `cd67b16f` (+226/-7, `backups/q102-p1b-slice-b-fixed.patch`) staged by the owner with `git apply --index`; Codex re-review `ctx_78db21c7670a`. **Re-review FLAWS** msg_cdab2b826ba4: F2 closed, original F1 blocked, residual MEDIUM at `sdd-runtime.ts:620-631`, the alias `/srv/./state/review-clones/../../live` keeps its `.` segment past the raw-prefix check and resolves to the live checkout. Fixed (same override) with a segment walk before normalisation that refuses `..` once the path is at or inside the clone root; new regression test for the `.` alias on assess and status; ordinary `/broker/..` alias still accepted. Results 56/0, 219 assertions, build OK; mutation control (guard limited to raw prefix) fails only the new test (55/1); full broker suite 17 failures, the identical set at base `4b08323`. Fixed slice B `866aa618` (+242/-7, `backups/q102-p1b-slice-b-fixed2.patch`) awaits owner restage, then Codex re-review round 3. **Round 3 FLAWS** msg_d43b8f7a4bed (`ctx_5dd04e15f12e`): MEDIUM at `sdd-runtime.ts:628-633`, the walk compared lexical prefixes, so a symlinked prefix (`/srv/state-alias/review-clones/../../live`) never entered the root. Advisor (stuck rule, third round on one class): stop patching spellings and classify physically. Fixed (same override): `physicalStep`/`physicalPath` follow each existing component through `realpath` (ENOENT/ENOTDIR continue lexically, any other error fails closed); the configured root is matched in both lexical and physical form; the fallback uses the final physical position, so an aliased leaf with no `..` takes the clone branch and is refused as non-canonical. Table tests: symlinked prefix, symlink into the root then `..`, aliased leaf, symlinked configured root (with ordinary-alias control). Results 60/0, build OK; mutation control (lexical `join` in place of `realpath`) fails exactly the 4 symlink rows (56/4); full broker suite has the same 17 base failures plus one flaky gitguard test (`host-git-guard-u2.test.ts` https positive control, 3/3 pass alone, does not import sdd-runtime). Fixed slice B `fc0cfa8c` (+340/-7, `backups/q102-p1b-slice-b-fixed3.patch`) awaits owner restage, then Codex round 4 with the invariant stated. Retraction recorded in `CLAIM-RETRACTIONS.md`. **Round 4 FLAWS** msg_2979db96bf90 (`ctx_e32e1e375a26`): F3 MEDIUM `sdd-runtime.ts:656-669` (symlink inside a leaf, e.g. `<leaf>/out -> <live root>`, leaves the clone with no `..`); F4 MEDIUM `sdd-runtime.ts:571-575` (an outside link to that link crosses the clone inside one realpath). Residual limits (not findings): pathname races between classification, realpath and spawn; bind-mount and casefold aliases. Advisor (stuck, fourth round): drop the walker; gate ordinary resolution for assess/status on an exact allow-list and send everything else to the canonical clone branch. **Blocked on an owner decision:** ordinary resolution also accepts D36 worktrees under an approved root (`resolveProjectID`, worktree-aware IDs), and callers pass agent-supplied `projectDir`, so an exact-string gate on configured paths would refuse worktree reviews. Second retraction recorded. **Owner decision (2026-11-13):** Tier 2 asked "Do you accept assess and status refusing non-canonical paths to real projects (symlinks, trailing slashes) so that this rule can hold?"; owner, verbatim: "Yes, accept that narrowing". Round 5 fix (same override): walker and `physicalStep`/`physicalPath` deleted; assess/status reach ordinary resolution only for a string equal to a configured project path or a canonical path (realpath === input) outside the lexical and physical clone root; everything else takes the canonical clone branch. Stated assumptions (doc comment): broker-owned unswappable ancestors, no bind-mount aliases, case-sensitive namespace. New rows F3, F4, and narrowing (trailing slash, `/.`, `//` refused by assess/status, still accepted by `reviewModeStatus`; configured and canonical controls resolve). Results 63/0, build OK; mutation control (endpoint classification) fails all 8 escape rows from rounds 1-4 (55/8); full broker suite: the identical 17 base failures. Fixed slice B `5d8316c0` (+355/-7, `backups/q102-p1b-slice-b-fixed4.patch`) staged by the owner (hash verified). **Codex round 5 PASS** msg_73ee9295b1e2 (`ctx_381853fb3474`): no violating input class; F1-F4 and the round 2-3 aliases closed; canonical D36 worktree roots, configured `/broker/..`, other methods and the no-clone-root path unchanged. Assumptions (not findings, no worsening versus base): stable broker-owned ancestors between check and spawn, no bind-mount aliases, case-sensitive namespace. **Slice B COMMITTED** by owner as `7af946ce` (+355/-7, committed diff sha256 `5d8316c0…` matches the reviewed candidate). **Native review consent:** Tier 2 asked "Do you consent to a native review of slice B (`4b08323..7af946ce`)?"; owner, verbatim: "yes". First dispatch `ctx_856781c0518a` never reached the master (abandoned); re-dispatched `ctx_179cd41934a5`. **Slice B native review APPROVED** msg_51320304091e, lineage `review-2dcb2511d5d104a9`, medium, lens review-reliability, 362 changed lines, no BLOCKER/CRITICAL. Advisories (non-blocking): R3-001 WARNING `sdd-runtime.ts:654`, the clone branch checks containment against the lexical root and `rootReal` (:628) is unused there, so a symlinked state-dir ancestor refuses legitimate clones (same policy question as slice A R3-001); R3-002 WARNING `sdd-runtime.test.ts:1383`, the sibling-of-root case refuses at realpath, never reaching containment; R3-003 WARNING `sdd-runtime.test.ts:1565`, other-methods test asserts only the error class; R3-004 WARNING `sdd-runtime.ts:613`, the root-basename refusal is untested; R3-005 WARNING `sdd-runtime.ts:637`, the owner narrowing makes assess/status stricter than `reviewModeStatus` (accepted by owner decision); R3-006 SUGGESTION `sdd-runtime.ts:995-998`, comment claims a service.ts output bound this slice cannot show. Carry R3-002/R3-003/R3-004 as test-only follow-ups and R3-001 with slice A R3-001 (state-dir symlink policy) into slice C. Native-reviewed boundary for P1b: `7af946ce`. Next: slice C. **Owner override for slice C (2026-11-13):** Tier 2 asked "Do you grant the same override for slice C, so I build and test it on the host as I did for slice B, with Codex review before you commit?"; owner, verbatim: "yes". **Slice C built on host:** the uncommitted master composition (`reviewStageAtClone` in `service.ts`, D1 tests; saved as `backups/q102-p1b-slice-c-pre-override.patch`, slice D as `...-slice-d-pre-override.patch`) plus the missing `ChainRecord`/`StageStatus` type import and four guard tests: ineligible stage records (states, zero/short commits, null/zero attempt, n and chain mismatch, unapproved project) refused with no spawn and no clone root; truncated stdout/stderr refused on the flag; non-zero assess surfaced; APPROVED attempt 2 reviewed at `stage-1.2`. Results: service-host-tools 86 pass, 5 fail (all pre-existing `/tmp` registration refusals); mutation controls bite (no truncation guard, no state guard: 1 fail each); full broker 2097 pass, the identical 17 base failures; build OK. Slice C `7e7c0712` (+278/-3, `backups/q102-p1b-slice-c.patch`) staged by the owner (hash verified). **Codex PASS** msg_e22150b0775c (`ctx_8a4eec58d391`), SECURITY none, two LOW test advisories for C2: R4-001 `service-host-tools.test.ts:1676-1682` the omitted-attempt case never asserts `stage-1.1` independently; R4-002 `service-host-tools.test.ts:1627-1644` `stageFixture` leaves temp repos and clones on disk (no teardown). **Slice C COMMITTED** by owner as `53b999ce` (committed diff sha256 `7e7c0712…` matches the reviewed candidate). **Native review consent:** Tier 2 asked "Do you consent to a native review of slice C (`7af946ce..53b999ce`)?"; owner, verbatim: "yes". Dispatched `ctx_907d983229a2`. **Slice C native review APPROVED** msg_c19809935e16, lineage `review-f6f2e816e1b4a1c9`, medium, lens review-reliability, 281 changed lines; trees `e8cc620`..`4d24ead` verified as `7af946ce`..`53b999ce`. Advisories (non-blocking, for C2): R3-001 WARNING `service.ts:7235-7241` the review-spawn seam does not read `timedOut` (Tier 2 check: `SddRuntimeExecutor.run`/`runRaw` already refuse `timedOut` at `sdd-runtime.ts:991,1024`, so this is a missing test, not a gap; reviewer could not see sdd-runtime.ts); R3-002 WARNING `service-host-tools.test.ts:1714-1740` no failing `gitSpawn` test for the Git leg; R3-003 WARNING `service-host-tools.test.ts:1611-1625` `gitRun` inherits `GIT_*` and lacks `GIT_CONFIG_NOSYSTEM`; R3-004 SUGGESTION `service-host-tools.test.ts:1627-1645` fixture teardown (same as Codex R4-002). Native-reviewed boundary for P1b: `53b999ce`. Next: slice D, then C2 hardening. **Owner override for slice D (2026-11-13):** Tier 2 asked "Do you grant the same host-side override for slice D, with Codex review before you commit?"; owner, verbatim: "yes". **Slice D built on host:** the master's real-Git composition proof (`review-clone.test.ts`, pre-override sha `16a15b77…`) with each helper-refusal row tightened from a bare `toThrow()` to its specific message. It proves helper → materialiser → real `reviewAssess` through the production Git adapter (clone HEAD, alternates, 0700 mode, source branches and worktrees untouched), a guard-phase refusal for a repository-local `core.editor`, a distinct clone-phase generic spawn failure, and no `reviewAssess` after a materialisation failure (covers slice C native R3-002). Results 78/0; mutation controls bite (no chain-id guard, no pre-clone allowlist check: 1 fail each); full broker suite: the identical 17 base failures. Slice D `971b2705` (+232) staged by the owner. **Codex FLAWS** msg_3ea6e18a1f1b (`ctx_d751b2f0cd29`), test strength only: MEDIUM `review-clone.test.ts:594-596` review argv/cwd recorded but HEAD and completed Git legs never observed at review time; MEDIUM `:625-626` source checked by branch names and worktree count only; LOW `:622` raw `rev-parse <sha>` echoes absent objects. Fixed (same override): `reviewSpawn` records the clone HEAD (`rev-parse --verify HEAD^{commit}`) and the Git-leg count at invocation (asserted `stageCommit`, 4); a before/after source snapshot (refs with OIDs, HEAD, `worktree list --porcelain`, `status --porcelain`); baseline proven with `rev-parse --verify <sha>^{commit}` and `cat-file -t`. Controls bite: moving source main during review fails; a review observed before the last Git leg fails; raw `rev-parse` of an absent SHA echoes it while `--verify` exits 1. Results 78/0; full broker suite: the identical 17 base failures. Fixed slice D `9b174408` (+248, `backups/q102-p1b-slice-d-fixed.patch`) staged by the owner. **Codex round 2 FLAWS** msg_df2b30d99dcb (`ctx_28aa0ea3decd`): rounds-1 items CLOSED; one MEDIUM `review-clone.test.ts:617-619`, the Git-leg counter increments before the adapter promise resolves, so it proves initiated, not completed, legs. Fixed: the recorder awaits each leg, delays the fourth by 25 ms, and counts only on resolution; the at-review assertion uses the completed count. Mutation control (production `review-clone.ts:349` fires the baseline leg without `await`) fails exactly on `gitLegs` 3 vs 4. Results 78/0; full broker suite: the identical 17 base failures. Fixed slice D `95a05a87` (+254, `backups/q102-p1b-slice-d-fixed2.patch`) staged by the owner (hash verified). **Codex round 3 PASS** msg_ded56b95d44b (`ctx_af0cc4dd77a6`), no remaining in-scope findings. **Slice D COMMITTED** by owner as `d1d44b88` (committed diff sha256 `95a05a87…` matches the reviewed candidate). **Native review consent:** Tier 2 asked "Do you consent to a native review of slice D (`53b999ce..d1d44b88`)?"; owner, verbatim: "Yes". Dispatched `ctx_845f665643b1`. **Slice D native review APPROVED** msg_0e7077433b34, lineage `review-45f663a31a179108`, medium, lens review-reliability, 254 changed lines; trees `4d24ead`..`3c789ab` verified as `53b999ce`..`d1d44b88`. One advisory for C2: R3-001 WARNING `review-clone.test.ts:512` the truncation assertion matches only the substring "bound"; pin the full message. Cosmetic: the guard test title says "inert core.editor" while its comment says "repository-local exec key". **P1b status:** slices A, B, C, D committed and native-reviewed (boundary `d1d44b88`); slice P is Codex PASS only, closed by owner decision. Remaining: C2 hardening (slice A R3-001..R3-003 + Codex LOW 373/380; slice B R3-001..R3-004, R3-006; slice C R3-001..R3-004 + Codex R4-001/R4-002; slice D R3-001), with slice A/B R3-001 needing the state-dir symlink policy decision. Not merged. **Owner override for C2 (2026-11-13):** Tier 2 asked "Do you grant the same host-side override for C2, covering everything except the state-folder symlink question, with Codex review before you commit?"; owner, verbatim: "Yes". Advisories from slice A (R3-001..R3-003, Codex LOW) and slice B (R3-001..R3-004) are NOT in C; proposed as a separate hardening slice C2 (R3-001 needs the state-dir symlink policy decision). **C2 built on host (2026-11-13, same override):** typed `cannot be inspected` refusals for lstat/realpath in `assertPrivateDirectory` (slice A Codex LOW 373/380); exact-message tests for guard, spawn-failure, truncation, null-exit and timeout phases plus `timeoutMs` forwarding (slice A R3-002/R3-003); sibling-of-root case created on disk with its real message, other-methods message pinned with an approved-root control, root-basename refusal tested, comment points at `reviewStageAtClone` (slice B R3-002/R3-003/R3-004/R3-006); D1 fixtures torn down, `gitRun` drops inherited `GIT_*` and sets `GIT_CONFIG_NOSYSTEM`, `stage-1.1` asserted for an omitted attempt, timed-out assess refused (slice C R3-001/R3-003/R3-004, Codex R4-001/R4-002; slice C R3-002 was covered by slice D); full truncation message pinned and guard test retitled (slice D R3-001, cosmetic). Not in C2: slice A/B R3-001 (state-dir symlink policy, owner decision pending); slice B R3-005 accepted by owner decision. Results: review-clone 86/0, sdd-runtime 64/0, service-host-tools 87 pass with the 5 pre-existing `/tmp` registration failures; full broker suite 2121 pass, the identical 17 base failures; `bun build src/main.ts` OK. Mutation controls bite: no basename guard (1 fail), text-prefix containment (sibling row fails), no lstat catch (vanished-leaf test fails), no `timedOut` check (timeout test fails), unscrubbed env under `GIT_DIR` (7 fail), no teardown (18 dirs leak). C2 `aca7ad88` (+134/-10, `backups/q102-p1b-c2.patch`, applies cleanly at `d1d44b88`) staged by the owner (hash verified). **Codex PASS** msg_43fd1b85abd8 (`ctx_a262d016adf6`), no findings, no weakened or vacuous assertions; SECURITY: no in-scope flaw, no production behaviour change beyond output-free typed filesystem refusals; state-dir symlink policy excluded and owner-pending. **C2 COMMITTED** by owner as `218af1fa` (committed diff sha256 `aca7ad88…` matches the reviewed candidate). **Native review consent:** Tier 2 asked "Do you consent to a native review of C2 (`d1d44b88..218af1fa`)?"; owner, verbatim: "Yes". Dispatched `ctx_fd45659c92c9`. **C2 native review APPROVED** msg_a4484c639e78, lineage `review-850b4eb928ffd6ed`, medium, lens review-reliability, 5 files, 144 changed lines, zero findings; trees `3c789ab`..`541e938` verified as `d1d44b88`..`218af1fa`. Reviewer scope note: imports for `basename`, `rmSync`, `GitGuardError` sit outside the visible hunks, so it asserted nothing about them (the full suite and build pass). Native-reviewed boundary for P1b: `218af1fa`. **P1b status:** slices A-D and C2 committed and native-reviewed; P is Codex PASS only, closed by owner decision. **Owner decision (2026-11-14):** Tier 2 asked "Should a symlinked broker state folder be unsupported (refuse it with a clear error) or supported?"; owner, verbatim: "Yes unsupported". Follow-up slice C3: keep the refusal, remove the reserved leaf on that refusal, name the cause in the error, document the limit; Codex review, owner commit, native review as before. **Owner override for C3 (2026-11-14):** Tier 2 asked "Do you grant the same host-side override for C3?"; owner, verbatim: "Yes but why is the pool still full". Open by design: slice B R3-005 accepted by owner narrowing. Not merged.
- **Owner decision OPEN-1 (2026-11-10):** native review runs **before apply**, on a host-side `git clone --shared` with the stage commit checked out and `--base-ref` at the stage baseline; the owner approves both the real state directory and the `opencode-v2-secure` profile read grant it needs, and consents to one trial start/capture/acknowledge run (D37). The after-apply fallback is not used. Owner answers 2026-11-10, verbatim: "1. No 2. Before apply 3. Yes approve both 4. Yes 5. Yes after review and when all sessions are idle 6. Discard  7. Yes 8. Yes allow, does not need to ask, 9. Keep them 10. Ultimately should be a user service 11. Yes" (items 2-3).
- **P1c dispatched (2026-11-14):** owner, verbatim: "the focus currently is to get the process set up for staging of OpenCode work. We do not need to repeatedly pause waiting for user input" (and YAGNI: "not hunt down rare edge cases"). Q137 is deployed and P1b merged (`a016134`), so P1c is unblocked. Branch `feat/q102-p1c-review-trigger` at sandbox `master` `3ee473c` in worktree `~/ai-workspace/worktrees/agent-sandbox-integration/sandboxctl-exit`, retained master `term_741ef9a6…`, dispatch `ctx_78d076d60c8a`, via pm-odd, units uncommitted for the owner. Parallel: `main` baseline tests (3 failures) on `fix/main-baseline-tests` at `612c42e`, master `term_ad459e91…`, `ctx_a42b77d892be`. Deferred under YAGNI: Q118 plugin route (host-created worktrees suffice), Q120 ledger, Q146 advisories.
- **P1c-A delivered and Codex round 1 (2026-11-14):** master worker_done msg_fb07f1830571: 7 files +371/-67 uncommitted on `feat/q102-p1c-review-trigger` at `a11b4ae` (two proposed commits), Gate 1 PASS r3, Gate 2 PASS; host broker suite 2206 / 2 fail (the `v2-launch` baseline). Tier 2 answered the master's allowlist question with option 1 (test-only seam in `staging-stage-rework.test.ts`). Codex FLAWS_FOUND msg_3c04bb54b613, both confirmed by Tier 2 in source: F1 HIGH `staging-chain.ts:644-656` approves on `{}`/`[]` or non-boolean `review_due`; F2 MEDIUM `service.ts:7657-7665` leaves the created clone after a status-0 envelope is rejected, so retries fail create-only. Fix round dispatched `ctx_8ffab3dd558f` (timeout late-completion cleanup only if small, else P1c-B). Codex worker released.
- **Parallel: broker baseline (2026-11-14):** owner approved a second sandbox master (exception to one-master-per-repo, disjoint files): `term_0eed64c3…`, worktree `~/ai-workspace/worktrees/agent-sandbox-integration/v2-launch-baseline`, branch `fix/v2-launch-baseline` from `master` `3ee473c`, dispatch `ctx_9b4d6052d384`: make `broker/tests/v2-launch.test.ts:64`/`:94` pass, stale-vs-defect per test, off the P1c files. Codex review follows.
- **Status:** PLANNED.
- **Prerequisites:** none to start. Lands `agent-sandbox-integration` first, then `workflow_optimisation`
  (spec section 13). Work in `agent-sandbox-integration` starts from a clean branch or fresh worktree.
- **Source:** owner, 2026-11-04.
- **Description:**
  - narrow the orchestrator contract to simple repeated steps, then the need-to-know pass over each
    phase's instructions (spec D10, D11); the routing guard enforces the result later;
  - Planner contract and plan-per-stage handling in `agent-sandbox-integration`;
  - staging build at the spec D24 scope (P0-P2, reduced P4, P6 kept, P5 if needed, P3 deferred),
    starting with the P0 native-review spike (spec OPEN-1);
  - staging completion without the owner as the manual step (owner, 2026-11-06): a staged result is reviewed in the sandbox (Codex, native review), and an approving recorded verdict lets the broker install and commit it; S17 becomes "protected paths need a recorded approving verdict", not "a human commits". Owner-only paths stay owner-installed even with a verdict: credentials and secrets, and the nono profiles. The owner sees only exceptions (reject, STALE, high-risk item, blocked). Workers end in one explicit state: `staged-awaiting-review`, `approved-installed`, `rejected`, `stale` or `blocked`, and the orchestrator routes on it (record the states in `roles/README.md`). Until staging exists, Tier 2 commits an approved result as a stopgap.
  - gate routing: code records a clear-match verdict, a clear fail goes back to the Planner, an unsure
    result goes to an independent spec-check agent (spec D22, OPEN-16, OPEN-19). This changes who may
    author `host_gate_verdict`, so it is its own commit with an independent verifier;
  - nono profile probes: Engram reachability and the Paperclip attach path (spec OPEN-10, OPEN-11);
  - allow read-only Engram in OpenCode and amend `WORKFLOW.md:204` (spec D23, OPEN-4), after OPEN-11 passes.
  - apply the minimality principles to the OpenCode seats' instructions (spec D19, section 14).
  - OpenCode 2 allows background subagents (spec D32): use them for non-blocking parallel dispatch in the narrowed orchestrator contract;
  - add a host tool to create a new git branch (spec D33). Extend the planned host git tools (`agent-sandbox-integration/odd/tasks/host-git-tools.md`, T2 mutation tier) instead of building a parallel tool; the main sandbox checkout has uncommitted work on the same broker files, so coordinate before starting;
  - extend `host_register_project` and `scripts/register-project.ts` with a worktree-root mode (spec D36): create `~/ai-workspace/worktrees/<project>/`, register the root (read grant in both nono profiles, `BROKER_PROJECTS`, launcher root) with no `git init`, `.atl` or `.codegraph`; its restart hint must name `secure-opencode-v2.service`. Owner decision (2026-11-06): the broker treats the root as ONE project; the unit must prove, with a test, that stage, apply and review flows resolve a worktree path under the root. Dry run on the unextended script (2026-11-06) showed it would `git init` the root and create `.atl` and `.codegraph` there. Sandbox unit, coordinated with the host git tools.
  - [broker half DONE 2026-11-07, agent-sandbox-integration `feat/host-git-head`, Codex spec review: C1, C2, C7 MET; remaining: C4 migrate `pm-handoff.md:7,74,78,87,171` and the PM prompts at `global-config/opencode.json:2374,2513` off `.git/HEAD`, C5 explicit `host_git_head` grants in the pm-odd/pm-systematic definitions (`opencode.json:2375,2429,2514,2568`) with a merged-config readback, C6 ship `pm-handoff.md` as a global skill; also a root-registered PM end-to-end `gitHead` check] add a read-only `host_git_head` host tool (branch name and head SHA for any project path, linked worktrees included, via `gitDirFor`) and change the PM `unit_start_anchor` contract (`docs/specs/pm-handoff.md:7,87,200`) to read the branch head with it, not from `.git/HEAD`. Found 2026-11-06: in a linked worktree `.git` is a pointer file, so the PM's `read` of `.git/HEAD` fails (`Not a directory`) and every PM route returns `MISSING_REQUIRED_UNIT_START_ANCHOR`. Prerequisite: `host_git_branch` (same broker files). Give pm-odd and pm-systematic the tool as `allow`. Interim: run PM units in a full clone (`.git` is a directory). Also ship `pm-handoff.md` as a global skill, because it is unreadable from any other repo; [C4, C5 and C6 DELIVERED 2026-11-08 on `chore/q128-pm-handoff-skill`: the contract and both PM prompts read the anchor with `host_git_head`, a merged-config test pins the grants through the derived V2 config and its Sol-only `-astra` aliases, and `pm-handoff` ships as a global skill.]
  - make native `grep` prompt-free for the orchestrator only (owner, 2026-11-06): the global `permission.grep: "ask"` in `global-config/opencode.json` is crippling staging; set `grep: allow` for `gentle-orchestrator` and keep every subagent and PM `deny`. Sync `WORKFLOW.md:107-109` ("native `grep: ask` for the orchestrator only"), `skills/workflow-*` and `workflow-route`, `verify/checkers/check-runtime-agents.cjs`, `scripts/derive-v2-config.py`, and the pinning tests (`test_verifier_v2_config.py`, `test_derive_v2_config.py`, `test_q90_planner.py`, `test_verifier_v2_mode.py`). Ship with the D33 permission-rules unit (same file).
  - enable parallel implementation of non-overlapping units (spec D31, OPEN-20): replace the "single writer thread" rule (`global-config/prompts/gentle-orchestrator/overlay.md:66`, `base.md:161`, `skills/workflow-odd-secure/references/odd-and-review.md:83`) with a disjoint-edit-surface rule where the parent owns git and one seam check runs at the end; move writer fan-out guidance out of the skill reference into the orchestrator contract; re-base the PM `unit_start_anchor` on the stage's pinned baseline commit with a per-unit tracker component (owner confirmed, OPEN-20 resolved; first check what else relies on the whole-branch anchor in `docs/specs/pm-handoff.md:7,200`); test first by dispatching two disjoint writers and checking whether `host_sandbox_result_install` accepts both.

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
- **Status:** PLANNED.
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

- **Reconciled 28/11/26 (git-checked):** W1 `40e832f` committed, not on main. Q167 and Q173 merged, so S0 (Q174) and S1 (Q175) can start. W1 stays unmerged until both install.
- **W1 (2026-11-21):** owner commit `40e832f`, tracker merge `55974e1`; `main` deferred until sandbox Q173, Q174, Q175 install. Native review refused before start (`lens_context_budget_exceeded`, dispatch `ctx_9a823ebf66f4`, no lineage): the regenerated one-line orchestrator prompt in `global-config/opencode.json` (~67K chars) exceeds the lens budget on any split, as in Q154. Owner, verbatim: "Yes" to a native-review exception with the Tier 4 Codex APPROVE (re-check 2) as review evidence, noting this is part of the reason for the intended significant cut-down of the orchestrator prompt (Q90-D1 prompt reduction).
- **Status:** SPEC LOCKED (2026-11-21): `docs/specs/q108-daily-review-consent.md` (Codex D1 `ctx_dfed092c7a5e`; Opus check LOCK WITH AMENDMENTS `specs-staging/q108-opus-check.md`, all eight points carried). Design owner-approved: per-label morning consent with a per-label review budget (default 1, ceiling 20), no repository-wide blanket (`specs-staging/q108-judgement.md`). **Units:** S0 staged START consent binding (sandbox, security guard, Tier 4) and S1 per-label budget (sandbox, Tier 4), independent, both after Q167 then Q173, serialised where files collide, to the sandbox Tier 2; W1 roles + three prompts + contract test (workflow), must not activate before S0, S1 and Q173 are installed; T1 one real staged change, blocked on S0 + S1 + W1 deployed and owner restarts. Rewritten by owner direction: the 2026-11-07 version (review only with the owner present, consent relayed live) is superseded by P1e advance consent (sandbox `8cdd939b`, `df49ad68`) and Q162 day-scoped consent. **Prerequisites:** Q107 DONE, staging chain at D24 scope DONE, P1e DONE, Q162 DONE. Q173 (enforcement) is a prerequisite, not parallel work: S0/Q174 and S1/Q175 wait for Q167 then Q173, W1 stays inactive until all three are installed, and T1 stays blocked on all three plus W1 deployment and the owner restarts.
- **Source:** owner, 2026-11-07; rewritten 2026-11-21 (owner: consent "pre-approved at the start of the day", reviews "continue throughout the day on staged work", final commit and apply "with user input").
- **Description:** put the amended D37 flow into practice: the start-of-day consent step in the Tier 1 daily routine and `roles/tier-1.md`/`tier-2.md`; Tier 5 masters and PMs run native review on a staged candidate only under a matching pre-approval and otherwise stop and report, never grant; the end-of-day sign-off, apply and commit stay with the owner; drop the live-consent and owner-present wording from the deployed prompts (with Q104). Then the end-to-end trial on one real staged change.

- **Advisor triggers in every runtime (owner, 2026-11-07).** The Claude rule is
  `changesets/claude-advisor-triggers/`. Put the same triggers (fix did not clear the failure, cause or menu
  about to reach the owner, retry hook, step costing the owner an action, competing plans, critical or
  security issue without a simple fix, repeated dispatch rounds) into the OpenCode 2 role prompts
  (`tier-5.md`, PM, orchestrator) and `roles/codex-commands.md`, naming the advisor lanes each runtime can
  actually call (see Q105).

### Q104a. Persistent OpenCode 2 sessions: dispatch per phase, `ask` for blockers (part of Q104)

- **Reconciled 28/11/26 (git-checked):** PROPOSED CLOSE (owner): likely overtaken by Q171 (sandbox `607f736c`).
- A retained session gets each phase as a new dispatch (`roles/README.md`, "Persistent sessions").
  Observed 2026-11-07: `host_orca_report` type `ask` timed out on the broker and the session then sent
  `worker_done`, spending the dispatch. Decide the blocked channel: a non-closing report type
  (`question`/`escalation`/`status`) in `host_orca_report`, or a longer `ask` timeout that the reply
  reaches. Put the decision in `tier-5.md` and the PM prompts; per-dispatch spec wording was ignored twice.

### Q105. Unhide the Planner and the advisors (hidden agents cannot be dispatched by name)
- **DEPLOYED (2026-11-10):** `fix/q105-unhide-planner` fast-forwarded to `main` (`54115d5..8a38c67`, owner push) with Q105 (`ff1af3e`, `5cb31e1`), Q99 (`5b0b84e`, `85cf550`, `06ccc4b`) and Q117 (`8a38c67`); owner ran `derive --apply` and restarted `secure-opencode-v2.service`. Coordinator readback of the live V2 root: service active; 15-agent Planner inventory, none hidden; Grok only on `review-refuter` and `asi-review-refuter`. Native reviews: `review-2c27fd7725fd6425` (origin/main..5507fc5) and `review-b7992667e5563a18` (5507fc5..8a38c67), both APPROVED and burned; Codex PASS on all findings. Open: post-restart Planner by-name A/B dispatch probe (TUI only, Q51).
- **Owner consent (2026-11-10):** native review of `5507fc5..HEAD` on `fix/q105-unhide-planner` (Q99 fixes `85cf550`, `06ccc4b` plus the owner's Q117 commit). Asked: "Do you consent to a native review of `5507fc5..HEAD` (the Q99 fixes plus your Q117 commit) on the q105 master?" Owner, verbatim: "yes". The first native review (lineage `review-2c27fd7725fd6425`, APPROVED, burned) covered `origin/main..5507fc5`; Codex PASS on Q99 (`06ccc4b`) and Q117.
- **Owner decision (2026-11-10):** native review consent granted for `fix/q105-unhide-planner` (item 4); merge to `main`, `derive --apply` and restart only after that review and when all sessions are idle (item 5). Owner answers 2026-11-10, verbatim: "1. No 2. Before apply 3. Yes approve both 4. Yes 5. Yes after review and when all sessions are idle 6. Discard  7. Yes 8. Yes allow, does not need to ask, 9. Keep them 10. Ultimately should be a user service 11. Yes"
- **Status:** PLANNED. Blocks every routed unit's Gate 2.
- **Prerequisites:** none for the probe; the unhide itself is a `global-config/opencode.json` change,
  so it needs the digest re-pin, a derive on V2, an owner restart and an independent verifier. Queue it
  with the D33 permission rules and the orchestrator grep change, which edit the same file.
- **Source:** owner, 2026-11-07.
- **Evidence:** the PM-only T2 unit (2026-11-07) was blocked at Gate 2 because the Planner could see
  only `explore` and refused the `ce:review` substitution. In `global-config/opencode.json` the Planner
  and all 15 `advisor-*` agents are `hidden: true`, while `pm-odd` and `pm-systematic` are visible and
  already hold the `task` allows for the advisors. Earlier finding: `hidden: true` hides an agent from
  the listing, and models do not dispatch names outside the listing. Counter-fact: in the earlier T2
  session the Planner did dispatch exact-name advisors at Gate 1, so the cause is likely but not proven.
- **Description:** 1) Cheaper test first (owner, 2026-11-07): keep the agents hidden and have the
  Planner's system prompt name each advisor it must call by its exact name (the `task` permission
  already allows them). Probe with the same model as the failed Gate 2: does the Planner dispatch
  `advisor-testing-post` and the other required lanes by name? Record the result per lane. 2) Only if
  the by-name prompt does not work, unhide the Planner and the advisors, then repeat the probe (A/B
  against the hidden config). The listing-size concern (the reason for hiding, 9 dispatchable agents)
  is addressed by the callers' `task` permissions, which deny `*` by default; verify the orchestrator's
  listing does not grow. 3) Add a verifier check that every advisor the Planner is allowed to call is
  either visible to it or named in its prompt, so a mismatch fails the verifier instead of failing at
  Gate 2.

### Q110. Tier 2 project state and handover record (so Tier 2 coordinates and hands over to Tier 1)
- **Status:** PLANNED. **Prerequisites:** none. **Source:** owner, 2026-11-07.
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
- **Status:** PLANNED. **Prerequisites:** the usage ledger (Q101, D25), Q111 (master per repo). Design item first; no code before the owner approves the shape.
- **Description:**
  - **Cost record per task.** Every dispatch records wall time, tokens and usage budget per tier and model, by task class, route and size, so the ledger holds actuals next to the estimate made at dispatch.
  - **Learning loop.** Tier 2 estimates a task from past actuals of the same class (median and spread), records the estimate, and compares it with the actual at close; the error feeds the next estimate. Report estimate error per class so it visibly improves.
  - **Priority across projects.** Each queued unit carries a priority, a deadline if any, and a cost estimate. Tier 2 allocates against the limits that actually bind: remaining usage budget per subscription for the period, wall-clock time, and the worker cap (4 concurrent workers, to be confirmed against Orca and the subscriptions). Under tight limits it runs the highest-priority work that fits and says what was deferred and why.
  - **Plan for a period.** Given a window (a day, a week), produce the allocation: what fits, what is deferred, what the estimate error range is. The owner reviews it in the daily session.
  - **Open:** confirm the worker cap; decide where the ledger and estimates live (spec D25 says `workflow_optimisation`); decide the priority scale with the owner.

### Q129. Route tracker tool: code tells each agent its next step (owner idea, 2026-11-08)
- **Status:** PLANNED (design first; no code before the owner approves the shape). **Prerequisites:** Q113 (need-to-know and blocking guard), Q105. **Source:** owner, 2026-11-08.
- **Idea:** a code-based tool that tracks one change from route selection to completion. The OpenCode 2 orchestrator selects the route once; every other agent calls the tool and receives only the next step for its role. A change is complete when every gate on the selected route has passed. It cuts failed routing, context and time, and gives the guard something to enforce when it starts blocking.
- **Owner decisions (2026-11-08):** state is kept in a database keyed by a change id, with the session ids linked to it. The guard marks a change complete, and completion is confirmed from evidence (recorded dispatches, advice records, gate verdicts), not from an agent's assertion. The tool's code is the only database writer; agents have no direct access (no read or write grant to the file in any nono profile or tool allowlist) and reach it only through the tool's commands. Known limit, to be stated in the design: the evidence can show an advisor was delegated, not that its advice was used.
- **Owner decisions (2026-11-08, continued):** (1) One central database, shared between projects, replaces the guard's per-session `routing-keys/` files (the guard is refactored to keep its workflow keys and stage markers there). (2) Automatic backup and pruning: a completed change is reduced to one summary entry. (3) `ROUTER-LOG.md` is retired; the database records each routed task automatically from the orchestrator's initial route call. (4) Stage tracking must stay correct whether or not a model uses the tool: the guard observes the stage-relevant tool calls and artifacts itself (dispatches, advice records, tracker artifacts, gate verdicts), so a model that follows the prompt or remembers the route without calling the tool is still tracked.
- **Design questions:** where the database lives and how the file is kept out of agent reach (the guard keeps per-session state under `routing-keys/` today); how it relates to `odd/tasks/` trackers, `host_gate_verdict` and the advice records; who may advance a gate (a contract others consume, high-risk item 3); how it behaves for the V1 rollback; whether it replaces `ROUTE_STAGES` or is generated from it.

### Q130. V2 runtime-agent sweep: derived aliases and mirrors inherit their base's identity exemptions
- **Status:** PLANNED. **Prerequisites:** Q115 (narrowed), a Planner-capable checkout (Q128, `host_git_head` C4-C6, or a full clone). **Source:** Codex Q115 review, owner decision 2026-11-08.
- **Risk:** item 2 (security sweeps) and 3; needs the Planner and a security advisor.
- **Description:** make section 9 run against the real derived V2 config instead of being skipped. Edit `verify/checkers/check-runtime-agents.cjs` so a derivation-exact `-astra` alias or access mirror inherits its base's identity-keyed exemptions (exact-name lists such as `planWriterAgents` and the coordinator list). First failing tests: Codex's two cases, `planner-astra` with `host_plan_write: ask` (Sol planner), and a Sol `pm-odd` alias with `host_review_acknowledge_approved: allow`; plus `correctness-reviewer` with that grant must still fail. Do not import `derive-v2-config.py` into the verifier unless it is added to the digest manifest.

### Q113. Need-to-know information per agent, and a blocking routing guard
- **Status:** PLANNED (owner, 2026-11-07). **Prerequisites:** Q104, Q111; extends Q102 (D10, D11).
- **Description:** once the architecture is built: (1) tighten what each agent is shown to what its one purpose needs, with each PM delegation starting from a fresh, narrow context and the master keeping the long context through Magic Context; (2) finish the routing guard and switch it from warning-only to blocking, so the OpenCode 2 workflow must be followed (today it is warning-only apart from one generic-task block). Do (2) only after (1) and the role contracts are in place, with a documented list of what it blocks and a rollback.

### Q179. Pin tool versions and run scheduled maintenance sessions for OpenCode, plugins and gentle-ai

- **Reconciled 28/11/26 (git-checked):** NOT STARTED: after Q178 lands, when the owner decides.
- **Status:** QUEUED (owner, 2026-11-23). Starts when the owner decides to pin versions; not before Q178 lands.
- **Why:** OpenCode 2.4.0 auto-updates npm plugins written as a version range or `@latest` every 24 h and reloads them without a restart. The V2 config uses ranges (`@cortexkit/opencode-magic-context@~0.49.34`, `@fro.bot/systematic@~3.31.4`, `@cortexkit/aft-opencode@~0.66.0`), so code on a security host would change silently. Pinning stops that, but then updates only arrive by deliberate review.
- **Owner requirement:** once versions are pinned, hold regular maintenance sessions that review and apply updates across OpenCode V2, every plugin and gentle-ai, together with any changes our setup needs (config, relay, installer, derive-v2-config, docs), so important new features are not missed.
- **Done means:** (1) exact versions pinned in workflow `global-config/opencode.json` and carried by `derive-v2-config.py`; `"automations": false` unless the owner opts in; (2) a recurring maintenance schedule agreed with the owner (cadence, trigger, which session runs it), each session producing a short report: release notes read, binary/types diffs for the hooks and APIs we depend on (subagent report gate, session create, tool editor, permission.assert, context and model.request hooks), magic-context and gentle-ai contract checks, a proposed upgrade set with risk, owner-run commands; (3) a checklist doc in the tracker that each session follows; (4) the first session run and recorded. Coordinate with the workflow session (shared gentle-ai and OpenCode).
- **Inputs:** 2026-11-23 OpenCode 2.4.0/2.4.1 review (`~/orca/STATE-sandbox.md`); Q178 probe (`docs/specs/q178-probe/`) as the template for live host checks.

### Q182. Make the lean route the deployed default (owner, 28/11/26)

Owner decision 28/11/26: lean becomes the default route. Cheap step DONE the same day: Tier 2 briefing
rule in `roles/tier-2.md` "Lean route (default)"; masters are briefed lean and opt in to
`gentle-ai-verify-lean`. This item is the full change, planned for later: `WORKFLOW.md` default tiers,
`workflow-*` route skills, orchestrator and `pm-odd` prompts, routing-guard `ROUTE_STAGES` and the
tests that pin the current flow, so the deployed workflow selects lean without a brief. Prerequisite:
evidence from lean units run under the cheap step (Q180 was one plan round and two diff rounds).
Threat model: to be set at plan time (D41). Risk: high (guard and route contract). Status: QUEUED.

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
- **Status:** DISPATCHED (2026-11-22): master term_b5fe7739, worktree sandboxctl-exit, branch fix/q176-state-fd-leak from 4111943c. Was: QUEUED (owner approved), before Q174.
- **Problem:** `SessionStore.persist` (`broker/src/state.ts:140-155`) opens the temp file with `openSyncForSync` to fsync it and never closes the descriptor; `renameSync` then unlinks the old inode, so every state write leaks one fd. Broker pid 2395595 (up from 2026-11-21 12:27) reached 4096/4096 fds, 4032 on deleted `sessions/ses_*.json` (up to 477 per file); every sandbox and host_review_* call failed with EMFILE until the owner restarted the broker 2026-11-22 10:58. Found by the workflow session, cause confirmed by sandbox Tier 2.
- **Done means:** the fsync descriptor is closed in a `finally` on every path (fsync failure included); same review of any other `openSync` in `broker/src` without a matching close; a regression test that performs many persists and asserts the process fd count (`/proc/self/fd`) does not grow, with a positive control. Risk medium (broker availability). Route: S17, OpenCode master, Codex Tier 4, owner commit, native review, merge, broker restart.

### Q175. Q108 S1: per-label daily consent budget (`consent-record --max-reviews N`)

- **Reconciled 28/11/26 (git-checked):** NOT STARTED. Q167 and Q173 merged; waits only on Q174.
- **Status:** QUEUED (2026-11-21, workflow Tier 2 session, spec locked `01960c0`). Prerequisites: Q167 and Q173 merged and their commits recorded (spec "Ordering and delivery" 1); Q174 (S0) merged first, because S0 and S1 collide on `broker/src/sdd-service.ts`, `broker/src/review-consent.ts`, `broker/tests/review-consent.test.ts` and `docs/config-manifest-host-tools.md`.
- **Spec:** tracker `docs/specs/q108-daily-review-consent.md` section "S1" (binding). Summary: `consent-record --max-reviews N` (1..20; absent = 1 with byte-identical proof bytes; N per label); each START takes one slot per arm, one terminal event per arm and slot, no refunds, last slot won under the synchronous reserve, day = broker local day; mid-day top-up is revoke then re-record; `consent-list` shows capacity and spends; rollback hazard documented. Budget ~390 authored lines.
- **Route:** sandbox S17, OpenCode master, Codex Tier 4 with SECURITY, owner commit and install, native review, merge, broker restart (plus `install-user-files-v2` if plugin paths change). Risk high (spec items 1-4). Consent is the owner's: no brief or dispatch carries consent.

### Q174. Q108 S0: staged START consent binding on the verified review-clone identity

- **Reconciled 28/11/26 (git-checked):** READY, NOT STARTED: Q167 and Q173 merged. Next: sandbox Tier 2.
- **Status:** QUEUED (2026-11-21, workflow Tier 2 session, spec locked `01960c0`). Prerequisites: Q167 and Q173 merged and their commits recorded (spec "Ordering and delivery" 1). Runs before Q175 (shared files).
- **Spec:** tracker `docs/specs/q108-daily-review-consent.md` section "S0" (binding). Summary: at `096549b`, `reserveConsentForReviewStart` accepts only canonical approved roots (`sdd-service.ts:497-520`), so a review on a review clone never reaches the morning consent. START, bound STATUS/capture and lineage use the verified `reviewClonePathFor` identity, prefix-committed, with no fallback to an ordinary root; CONSUMED records N.M, the ref and the commit; a failed binding returns no reservation and the post-Q173 caller emits its typed CONSENT_* refusal, never the interactive path. Budget ~375 authored lines.
- **Route:** sandbox S17, OpenCode master, Codex Tier 4 with SECURITY, owner commit and install, native review, merge, broker restart. Risk high (clone/root guard, review/consent contract). Consent is the owner's: no brief or dispatch carries consent.
- **Downstream (workflow side, not ours):** W1 stays inactive until Q174, Q175 and Q173 are installed; T1 waits for all of them.

### Q155. D39: Tier 1 drafts an independent plan with an Antigravity subagent in parallel with Tier 2

- **Reconciled 28/11/26 (git-checked):** PROPOSED, awaiting owner approval (D39).
- **Status:** PROPOSED 2026-11-16, awaiting owner approval. Spec row D39 (`docs/specs/multi-tier-orchestration.md`).
- **Source:** owner, 2026-11-16, asking whether the plan covers "the parallel plan generations being delegated directly by tier 1 to subagents at the same time as delegating to tier 2 to make that plan, followed by passing the tier 3 antigravity to tier 2 once the subagent has finished it". It did not: D38 keeps Tier 3 as a separate copy-and-paste session.
- **Done means (on approval):** D39 accepted with its three open points settled; spec section 4 phases and tier rows 1-3, `roles/tier-1.md` and `roles/tier-2.md` updated; the D17 comparison input named; no agent starts a turn in Tier 1.
- **Related:** D18 amended 2026-11-16 (advisor only at three points, not automatically on every plan; live in `~/.claude/rules/advisor.md`). The Tier 1 row and `roles/tier-1.md:8` still carry the original D18 wording; update them with the Q139 edits.

### Q144. `pm-odd` refuses commit-free proof units (ROUTE_DISPUTED)

- **Reconciled 28/11/26 (git-checked):** OPEN, NOT STARTED.

- **Status:** OPEN (2026-11-13). **Source:** Q102 P1b slices P (fix round), A and B.
- **Description:** the staged-slice flow asks a master to prove a slice in a disposable clone and return a regeneration recipe, committing nothing (the owner commits). `pm-odd` returned `ROUTE_DISPUTED` on each such unit because its contract has no commit-free class, so the master fell back to a sandbox writer outside the PM route. The work was correct and Tier 2 re-verified it on the host, but the PM layer was skipped three times.
- **Fix options:** add a commit-free "prove and report a patch" unit class to the `pm-odd` contract and route skills (and the guard's `ROUTE_STAGES` if it needs a stage), or state in the role files that proof units go to a sandbox writer directly. Must keep `ROUTE_STAGES`, `opencode.json` task permissions and the route skills in agreement.
- **Prerequisites:** none. Related: the Planner Systematic-route deadlock seen on the P1b master (to be filed).

### Q143. The V1 verifier restores from a hard-coded checkout, not the one it is run from

- **Reconciled 28/11/26 (git-checked):** OPEN, NOT STARTED: `verify/10-env.sh:33` still defaults to `ai-workspace/workflow_optimisation`.

- **Status:** OPEN (2026-11-13). **Source:** incident during the Q142/P1b `gentle-ai sync`.
- **Description:** `verify/10-env.sh:33` defaults `WORKSPACE` to `/home/james/ai-workspace/workflow_optimisation`, whatever the current directory or the path of the script run. On 2026-11-13 Tier 2 told the owner to `cd` into the tracker checkout and run `bash verify-workflow.sh --recover-config-only`; the recovery used the other checkout (branch `chore/coordinator-selection`, `dcb4f0b`, no `advisor-evidence` agent, no `pm-handoff` skill) and wrote its stale `AGENTS.md` and `rate-limit-fallback.json` (six `mimo` references) into `~/.config/opencode`. Both were restored by the owner from the recovery's own `.before` copies (`backups/workflow-recovery/20261113T180839Z.3095650/`), verified byte-identical by Tier 2. V2 was not affected. Pre-sync backup: tracker `backups/pre-gentle-sync-20261113-180713.tgz`.
- **Fix options:** default `WORKSPACE` to the entry script's own directory; or refuse when the caller's checkout differs from `WORKSPACE` and branch/HEAD is not the canonical one; at minimum print the source root and its branch before any recovery write. `scripts/**` and the verifier are protected (owner commits; manifest and pin update).
- **Prerequisites:** none.

### Q141. host_review_capture_correction_plan is ask-gated with no Tier 2 approval path

- **Reconciled 28/11/26 (git-checked):** PROPOSED CLOSE (owner): main `opencode.json` now has `allow`; no commit names Q141.
- **Status:** OPEN (2026-11-13). **Source:** owner, verbatim: "I've noted that host_capture_correction_plan is ask gated, it needs to message tier 2 before calling this so tier 2 can approve, or we should just make it allow and let it automatically approve the correction."
- **Evidence:** `global-config/opencode.json` sets `host_review_capture_correction_plan` to `ask` for several agents (live V2 lines 954, 2697, 2860), and `broker/src/role-policy.ts` in agent-sandbox-integration names it. In the Q140 review a worker reached the prompt in a Run-bound session, where nobody answers an ask.
- **Options:** (1) the worker sends an orchestration question to Tier 2 before calling it, and Tier 2 approves; (2) set it to `allow`. To check before choosing: what the capture binds. If the corrected candidate still needs an owner commit and a fresh lens pass, `allow` loses no gate (hypothesis, unverified).
- **Risk:** permission change in `global-config/opencode.json` (and possibly the sandbox role policy); Codex review with SECURITY before merge.

### Q139. Tier 1 on Antigravity, owner-driven (D38 proposal)

- **Reconciled 28/11/26 (git-checked):** D38 accepted (`e827e25`). Open: the edits-on-approval list, question (e), P1e consent tooling.
- **Status:** D38 and the D37 amendment ACCEPTED (owner, 2026-11-13, verbatim: "Yes approved and hydrogen is the new model from google released today"). Next: the "Edits on approval" list below; (f) and the P1e consent tooling stay open.
- **Owner, verbatim (2026-11-13):** "Tier 1 will be run on antigravity with the 'orchestrator' model option. This is also the setup that will be used to do the daily user review of the completed work and delegate the apply from the sandbox by opencode 2. This would need to use hydrogen subagents for exploration of code. The tier 3 role would remain as a role in separate sessions." and "the agy session must not do work directed by the other agent or automated work, so the human user must drive each step. There is no issue with the other agent handing off that work is done as long as agy only acts on human instructions." and "It is also possible for user to interact directly with tier 2 and interaction with tier 3 is essential (copy and paste)."
- **Terms evidence:** Google AI Developers Forum thread 199350 (fetched 2026-11-13). One community reply, author's status not shown, not an official ruling. Conditions it names: unmodified `agy` binary with native sign-in, single-user human-in-the-loop use; no background Gemini/Antigravity worker pools, no wrapping `agy -p`, no extracting or proxying Google OAuth; `oauth-personal` never used for unattended background loops; the user supervises third-party tools. It does not directly address an agent directing others; the owner's boundary (every step owner-driven) is stricter.
- **Design constraint:** nothing may start a turn in the Tier 1 Antigravity session. Today a coordinator gets turns from Orca's "new orchestration message" notices, the watcher's exit, `orchestration send/reply`, `terminal send`, `dispatch-worker.sh --terminal`, `cast send` and bridge wakes. Until it is shown that Orca does not inject notices into an ACP session, Tier 2 (Claude Code) stays the Run coordinator, and Tier 1 reads results only when the owner asks.
- **Edits on approval:** D38 to accepted; tier rows 1-3, the Google usage row and the D18 advisor line in the spec; `roles/tier-1.md` (agent, inputs, daily review, apply delegation; version bump, marked pending owner review); the `roles/README.md` table; `roles/tier-2.md:15,51` (Tier 3 prompt flow unchanged; Tier 2 no longer Tier 1); `docs/PLAN.md`. Owner-applied change-set (not edited live): this repo's `CLAUDE.md` "Manager role (Tier 1/Tier 2)" and `~/.claude/rules/delegation.md`.
- **Open questions:** (a) whether 'hydrogen subagents' count as the "background worker pools" the thread excludes; (b) D18: does Tier 1 on Antigravity still use the advisor on the final plan, and which; (c) D23: Tier 1 strategic memory still goes through Tier 2's Engram writes; (d) whether "delegate the apply" changes who commits protected paths (today the owner, S17); (e) whether Orca injects orchestration notices into an ACP session (decides whether Tier 1 may own a Run); (f) bridge spec section 5 already maps Antigravity as owner-operated only; any change needs a spec amendment, re-approval and a Codex delta review.
- **Owner answer to (a) (2026-11-13), verbatim:** "Subagents inside antigravity". Reading: 'hydrogen subagents' are Antigravity's own built-in subagents, started from the owner-driven Tier 1 session, not an external background worker pool (for example Orca-launched Gemini or `agy -p` workers). (a) closed; (b) to (f) remain open.
- **Owner answers (2026-11-13), verbatim, numbered as the owner sent them:** "1. Subagents in antigravity have no issues so not ruled out. 2. Tier 1 Agy would send work claude code sessions at tier 2 which coordinate opencode and can interact with user. Tier 2 agents tell user when done and user tells agy when ready to read 3. Tier 2 uses advisor for final plan, the role of tier 1 is to work with user to select work across plans for different repos and then read through output with user and confirm work to apply as well as feedback further possible refinement to the user for follow up. It does not finalise work unit plans (which is done by tier 2). 4. Correct. It should also be able to add to it's own memory. 5. The staging plan from agent sandbox integration is for apply and commit of approved work by opencode2 from the worker session outputs with the codex refinement and native review taking place on the worker session output before apply. The codex refinement would continue to be coordinated automatically by claude, the native review, i believe cannot work this way as user authorization is required so this has to take place in the user session with tier 1, although ideally all reviews for a days work could be preauthorized so the user only needs to review final fully refined and reviewed candidates to apply"
- **Resolution mapping:** (a) closed by answer 1. (e) closed by answer 2: Tier 1 never owns a Run and gets no notices; Tier 2 (Claude Code) coordinates OpenCode 2, tells the owner when done, and the owner prompts Tier 1. (b) closed by answer 3: D18 advice on the final plan stays with Tier 2; Tier 1 selects work across repositories' plans with the owner, reads output with the owner, confirms what to apply and suggests refinements; it does not finalise work-unit plans. (c) closed by answer 4: strategic memory via Tier 2's Engram writes, plus Tier 1's own Antigravity memory. (d) answered by 5: apply and commit of approved work by OpenCode 2 under the Q102 staging plan, Codex refinement coordinated by Tier 2, native review before apply in the owner's Tier 1 session.
- **Open from answer 5 (needs evidence, Q102 P1e):** (i) native review today takes a committed candidate (`--committed-only`); reviewing worker output before apply is the P1e change, not current behaviour. (ii) A day-level pre-authorisation of native reviews must be checked against D37 and the gentle-ai consent model (consent burns per review lineage); it is a tooling question, not yet a decision. Owner, verbatim (2026-11-13): "Currently claude passes authorization to opencode so this should be mechanically possible". Verified: consent today is the owner's statement, which Tier 2 relays to the OpenCode 2 master; the master then starts the review (Q135, Q138). So batching is mechanically possible. The limit is D37 ("consent is per candidate"): one owner statement that names each candidate (range and master) keeps to D37; a blanket "all of today's reviews" does not, and would need D37 amended.
- **Owner decision (2026-11-13), verbatim:** "I would approve review of each change when it was confirmed as part of the scheduled work for the day". Consent stays per change, but it is given in advance, when the owner confirms the change for the day's schedule with Tier 1, before its candidate exists. That needs a D37 amendment (today D37 has consent granted at the daily review, with the owner present, on the staged candidate). To settle in the amendment: what binds an advance consent to the eventual candidate (work item ID, repository, master, expiry at end of day); whether a scope change or a Codex fix round voids it; and whether the gentle-ai consent prompt accepts a consent given in advance and relayed later. On approval, add the amendment to the D37 row and plan the change under Q102 P1e. (f) bridge spec section 5 amendment still open.

### Q117. Run the V2 plugin auto-update timer from a stable checkout of main
- **ACTIVE (2026-11-10):** owner created `~/ai-workspace/workflow_optimisation-main` (`main`, fast-forwarded to `8a38c67`), backed up the old unit to `v2-plugin-autoupdate.service.bak-q117`, installed the template unit (adds `--require-branch main`) and ran `daemon-reload`. Preflight: `autoupdate checkout` PASS (`branch=main, commit=8a38c67`), no failing check; MANUAL gates remain the owner's. Finding before the fix: the old unit's timer was live and ran the script from the working checkout on `chore/coordinator-selection` without a branch guard.
- **COMMITTED AND MERGED (2026-11-10)** as `8a38c67`; Codex PASS (F3 closed). Not yet active: create the `~/ai-workspace/workflow_optimisation-main` checkout and install the timer unit (owner). Advisories: the preflight compares a resolved checkout to an unresolved expected path (false WARN only, on a symlinked home); a git spawn failure escapes the autoupdate Refusal handler.
- **Status:** PLANNED (owner approved 2026-11-08). **Source:** Tier 2 deploy review, 2026-11-07.
- **Evidence:** `v2-plugin-autoupdate.service` runs `scripts/v2-plugin-autoupdate.py` from
  `~/ai-workspace/workflow_optimisation` (`docs/systemd/v2-plugin-autoupdate.service.template:15`), the owner's working
  checkout. That checkout is on `chore/coordinator-selection`, not `main`, and carries unpushed or uncommitted edits, so the
  script version the timer runs depends on whichever branch is checked out.
- **Description:** point the unit at a dedicated checkout that only ever tracks `main` (a read-only worktree or clone, fast-forwarded
  by the deploy step), update the template and the installed unit, and make the preflight report which checkout and commit the
  timer would run. The owner installs the unit; no repo script does.
- **Delivery:** the unit uses `~/ai-workspace/workflow_optimisation-main`, enforces `--require-branch main`, and preflight reports its checkout, branch and commit.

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

### Q93. Auto-update propose-only rewrite and pin consumer (V1-safe; prepares Q43)

- **Reconciled 28/11/26 (git-checked):** PROPOSED CLOSE (owner): fork commits not found in any checked repo; likely overtaken by V2 (`scripts/v2-plugin-autoupdate.py`).
- **Status:** IN PROGRESS. Fork rewrite DONE at source (fork commits `ff03f85`, `1ffc20e` on
  `feat/propose-only`; tracker `odd/tasks/auto-update-propose-only.md`). Consumer
  `scripts/plugin_pins.py` DONE at source. NOT DEPLOYED: the live fork `dist/` is still the old
  apply-mode build; T4 (load check on a real V1 host, restart is the owner's action) is open.
- **Prerequisites:** none for the consumer; the V2 load check waits on Q41.
- **Source:** owner, 2026-10-28/29 (`~/ai-workspace/OPENCODE-V2-UPGRADE-PLAN.md` section 9).
- **Description:**
  - The plugin only proposes pin updates (`pending-updates.json`, host-compatibility gate); it no
    longer installs packages or rewrites `opencode.json`/`tui.json`.
  - `scripts/plugin_pins.py report|apply --approve NAME[=VERSION]` is the human-approved apply
    step: it edits only `global-config/`; the verifier mirrors the reviewed source. The consumer
    script does not touch the verifier (no digest re-pin for it); the separate Q42 load-check unit
    does edit the verifier and re-pins the digest.
  - Original A5 ("retire auto-update") is superseded: the old build is replaced by deploying the
    propose-only build at the same reviewed path; removal from the V2 `plugins` list belongs to
    Q43. Until the new build is deployed the old build still rewrites live pins.
  - Open: show peer incompatibility for unpinned entries; a verifier advisory line for pending
    proposals (needs a digest re-pin, deliberately deferred).

### Q97. Trial Orca (Claude Code beside OpenCode V2) instead of the Claude Agent provider
- **Status:** PLANNED (owner, 2026-11-01). Advisory work only for Claude Code; the trial is run by the owner.
- **Why:** the Q94 provider cost too much usage (history replay into a fresh Claude session, 1h cache writes;
  see Q94). Orca (stablyai/orca, onorca.dev, MIT) runs agents as CLI tools in terminals, one git worktree per
  agent, with Claude and Codex usage tracking and SSH worktrees. Not verified: that the shared link is this
  product, and every point below.
- **Prerequisites:** Q94 revert deployed (`derive --apply`, restart, fresh sessions, OpenChamber default model
  reset). Orca installed by the owner (AppImage or AUR); nothing in this repo installs it.
- **Trial (one real, low-risk task):** open the repo in Orca, run a plain `claude` terminal in a worktree beside
  OpenCode V2 on port 4097. Record: (1) cache hit rate and tokens per call from the Claude transcripts, against
  the Q94 numbers; (2) whether `claude` uses the owner's normal `~/.claude` login and whether a separate
  `CLAUDE_CONFIG_DIR` is possible (relevant to the nono profile, which denies `~/.claude`); (3) whether Orca
  worktrees can sit under the home-directory path the CodeGraph rule requires, each with its own `.codegraph/`;
  (4) whether Orca can attach to the nono-sandboxed `opencode2` server or only runs plain CLIs; (5) usage per
  task against the same task done through OpenCode.
- **Decision rule:** adopt only if Claude Code usage per task is clearly lower than Q94 and Orca does not widen
  the sandbox (no new `~/.claude` grant, no new network allowlist entry beyond `platform.claude.com` if the
  owner chooses to add it). Otherwise keep OpenCode non-Claude and use Claude Code in a separate terminal.
- **Does not change:** Claude Code stays advisory in this repo; native review stays on the in-OpenCode
  `asi-review-*` lanes.

### Q99. Guard the verifier seat against Grok (owner, 2026-11-02)
- **DEPLOYED (2026-11-10)** with Q105; see Q105. Advisories from review `review-b7992667e5563a18` (non-blocking, follow-up): an unset `sameProviderFallbackMode` silently drops same-provider Grok targets; seats whose model is only inherited from a top-level default are never scanned as fallback sources.
- **Status:** PLANNED. Needs tests first, `advisor-*` advice and a digest re-pin, so OpenCode agents build it.
- **Prerequisites:** none.
- **Source:** owner, 2026-11-02. One `gentle-ai-verify` run on `opencode-go/grok-4.7` used 10% of the weekly allowance.
- **Description:**
  - Cause (observed): commit `9d33338` on the unmerged `chore/coordinator-selection` branch ("Reapply ... API-credit carrier") restored a stale `opencode.json` that puts Grok on `gentle-ai-verify`. The live V2 config was derived from it on 2026-11-01 20:48.
  - Live V2 file restored to `openai/gpt-6.1-sol` via change set `verifier-off-grok-v2` (journal under `backups/changesets/`). Deployment is UNVERIFIED until the owner restarts the V2 server and a probe reads the model.
  - Branch fixed (2026-11-02): `chore/coordinator-selection` commit `7599b56` puts `gentle-ai-verify` back on Sol and pins it with a test. That commit also swept in another session's uncommitted Luna → Haiku edits to `tests/test_verify_routine.py`.
  - Add a verifier check and a test: Grok may appear only on `review-refuter` and `asi-review-refuter`, in V1 and in the derived V2 config. Include a positive control.

### Q132. Trial a no-tool Gemini model as a review lens (owner, 2026-11-08)
- **Status:** PLANNED; not part of Q131 and must not widen it.
- **Prerequisites:** Google API quota restored; AND a verified (not assumed) answer to how the `asi-review-*` lanes receive the immutable candidate tree, confirming a lens can be fed the frozen candidate context without file tools.
- **Source:** owner direction, 2026-11-08.
- **Description:** a no-tool lens would consume less quota; investigate that transport question first and do not assume the frozen candidate is reachable without tools; it must not displace the tool-bearing in-OpenCode lenses where file access is required.

### Q134. Trim the global `~/.claude/CLAUDE.md` and keep the trim across gentle-ai sync (owner, 2026-11-10)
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

## Done

### Closed in the 28/11/26 reconciliation

Item bodies kept verbatim below the reconciliation line.

### Q01. Advisor layer close-out
- **Status:** DONE (2026-11-22): merged `dea55ac`, deployed; follow-up fix Q177. Was: IN PROGRESS. Registration fixes landed (`c01a73f`, `c5a326b`, `8570dc6`). Verifier
  ran on 2026-10-01: exit 0, "All checks passed (self-repairs applied)". It recovered the gentle-ai
  sync drift in the live `opencode.json` and `AGENTS.md` (Q24), with a backup in
  `backups/workflow-recovery/20261001T211934Z.384302/`. The live config now matches
  `global-config/`, and `gentle-orchestrator` again allows all five `advisor-*`.
- **Prerequisites:** none. Next host action: restart OpenCode (user). Until then the running
  servers (started 17:26 and 18:07) use the config they loaded at start.
- **Source:** `docs/TODO-HISTORY.md` "Advisor registration — verifier findings" and "PRIORITY
  CHANGE"; `docs/advisor/handoff-workflow-optimisation.md` "Where this slots in" 1.
- **Advisor dispatch verification PASSED (2026-10-01):** all five registered and dispatched on
  bounded tasks. Each read real files and cited line numbers. The tool surface was confirmed: the
  four workspace tools are present and every host-returning tool is absent. Findings → Q03, Q25,
  Q26, Q27 (`docs/TODO-HISTORY.md` "2026-10-01 — Advisor dispatch verification PASSED").
- **Restart observed 2026-10-02:** both OpenCode servers started at 05:46:18 and 05:46:42. The
  five-advisor dispatch verification already PASSED on 2026-10-01 (above).
- **Remaining:** run `verify-workflow.sh --behavioral` and a plain re-run (the
  cache-prune check was skipped because config was repaired). Then dispatch each of the five
  `advisor-*` agents once on a bounded task and confirm registration, successful reads, denied host
  mutations, and the assigned model observed.

### Q02. B0 coherence fixes, B1 mandatory advice policy, B2 advisory-evidence protocol
- **Status:** DONE (2026-10-01, review `review-bd57149caec073dc` approved). Tracker `odd/tasks/advice-mandate-and-queue.md` (T1 queue, T2
  `WORKFLOW.md`, T3 `docs/PLAN.md`, T4 ledgers).
- **Prerequisites:** none. The interim lane it defines relies on Q01 verification; until Q01 is
  done an unverified advisor is a missing opinion, not an approval.
- **Source:** `docs/advisor/handoff-workflow-optimisation.md` B0, B1, B2.
- **Description:** advice mandatory for every non-trivial change (interim pre-code lane:
  registered `advisor-*-pre` agents); external lane written as PLANNED; tracker protocol for
  advisory evidence.

### Q03. Guard review findings — fix unit (old item 12)
- **Status:** DONE (2026-10-03; guard fix unit landed). Follow-on review and runtime findings remain
  recorded in the tracker; this queue item covers the completed fix unit.
- **Prerequisites:** Q02 (advice record before coding).
- **Source:** `docs/TODO-HISTORY.md` "12. Guard review findings"; `odd/tasks/routing-guard-keys.md`
  review `review-84383b2e59dc8844`; `odd/tasks/guard-q03.md`.
- **Findings, in fix order.** R2-001 and the cross-route defect are both in the stage-resolution
  path; fix them together.
  - R2-001 (real defect, live): `allowsSpecialists` is inverted; fix first.
  - Cross-route stage satisfaction (advisor-design, 2026-10-01; latent): the stage-resolution path
    carries no route, so a stage is satisfied by a marker from any route.
    - Markers are written as `artifact-${stage.id}` (`systematic-routing-guard.ts:742`).
    - `hasRouteStageArtifactInAncestorChain` (`:281-301`) receives only `stageID`; `ROUTE_STAGES`'
      route key is never threaded in.
    - The legacy `artifact-odd-${stageID}` fallback applies to every route.
    - Verified latent, not live: the only legacy markers on disk are `artifact-odd-tracker` (23),
      and no `workflow-systematic` stage has id `tracker`. It becomes live once two routes share a
      stage id (risk for Q15 and Q18).
    - Fix: namespace markers by route, pass the route into the ancestor walk, and scope the legacy
      fallback to `workflow-odd-secure`.
  - R3-patch-stage-marker-gap: patch path extraction recognises only `odd/tasks/*.md`.
  - R3-child-marker-merge-excl: `COPYFILE_EXCL` stops a re-dispatched child updating a parent marker.
  - R3-marker-write-race and R4-001 (resilience): unawaited marker writes cause false warnings.
  - R3-specialist-warning-dedup: specialist warnings bypass `warningKey` deduplication.
  - R3-stage-logic-untested: add automated assertions for the stage table and its gates (the
    recurring finding across two reviews).
- **Absorbed from Q20 and Q21 (2026-10-02; same file and code path, so edit and review once):**
  - R3-console-warning-dedup (Q20): `host_review_start` `:778-783` and skill-load `:971-976` pass
    `warnConsole=true` unconditionally. Fix with R3-specialist-warning-dedup `:860`.
  - R3-copy-path-gap (Q20), now CONFIRMED OPEN.
    - `sandbox_copy_out` takes `{workerPath, hostTarget}` (agent-sandbox-integration
      `sandbox-tools.ts:478`).
    - The guard's `targetPath` (`:720-727`) prefers `workerPath`, so it checks the sandbox SOURCE
      rather than the host destination.
    - Fix: resolve `hostTarget` first for `sandbox_copy_out`. `sandbox_copy_in`
      (`{hostSource, workerPath}`) is already correct, because there `workerPath` is the
      destination.
    - Impact is low: copy-out targets are allowlisted external paths.
  - R3-unawaited-key-io (Q21): `void refreshWorkflowKeyActivity` `:718` and `void mintWorkflowKey`
    `:1003`. Fix with the marker-write race.
  - R4-001 nested inheritance (Q21).
    - `getWorkflowKeyStatus` `:430-499` and `refreshWorkflowKeyActivity` `:362-390` walk one
      parent level only.
    - It is live in practice: `subagent_depth` is 3 and `frontend-dev` may dispatch
      `frontend-apply`.
    - Walk the same 3-level ancestor chain as `hasRouteStageArtifactInAncestorChain`.
  - R3-missing-key-tests (Q21): key expiry, inheritance, parent refresh and bootstrap-ordering
    assertions, in the same test suite as the stage assertions.
- **Size:** expected above the ~400-line planning heuristic (advisory only), because it is one
  coherent fix unit for one file.

### Q04. Split `verify-workflow.sh` (old item 11)

- **Reconciled 28/11/26 (git-checked):** DONE at source: verifier split into digest-bound `verify/` modules on main.
- **Status:** STAGE 1 DONE at source (2026-10-29): 21 digest-bound modules in `verify/`, thin entry with a
  loader that refuses any digest mismatch, missing or unlisted module; `scripts/verifier_manifest.py`
  `check|update`; tests read the verifier through `tests/verifier_source.py`; reassembly proven
  byte-identical to the former single file and its load-only output identical. STAGE 2 DONE at source (2026-10-29): the four embedded checkers
  (runtime-agents 2,232 lines, systematic-resolution 374, parallel-dispatch 103, routing text 15) are
  standalone files under `verify/checkers/`, digest-bound by the same manifest, installed by
  `cat "$VERIFY_MODULE_DIR/checkers/<name>" > "$VAR"` (each proven byte-identical to its former
  heredoc). Remaining heredocs inside the section modules are small and stay inline. Ordered before B3 because B3 adds verifier checks.
- **Prerequisites:** none. Preserve check ordering, `fail` aggregation, TTY/`NO_COLOR` colour
  behaviour, the digest pinning contract and the `WORKFLOW_VERIFY_*` switches.
- **Source:** `docs/PLAN.md` "11. Split `verify-workflow.sh`"; `docs/TODO-HISTORY.md` item 11.
- **Description:** thin runner plus per-area check scripts (recommended) so each check is
  independently runnable and testable. Motivation is readability and testability, no longer
  tooling: targeted `sandbox_edit` works on the ~4,800-line file (`docs/TODO-HISTORY.md` "2026-10-01 — CORRECTION: sandbox_edit is targeted").

### Q15. Routing guard T7 — `workflow-sdd-secure` phase-agent gating
- **Status:** CLOSED — obsolete on v4. It was obsolete-by-absence: the guard's `ROUTE_STAGES` only ever held `workflow-odd-secure` and `workflow-systematic` (`global-config/plugins/lib/routing-guard-helpers.ts:67-103`), so the SDD phase-agent gating was never implemented (see Q33/Q65).
- **Prerequisites:** Q03.
- **Source:** `odd/tasks/routing-guard-keys.md` T7c "Implementation order" 3.

### Q21. Routing guard — advisory follow-ups of `review-16c862492747259a` not covered by Q03
- **Status:** MOVED to Q03 (2026-10-02). All three were verified OPEN on 2026-10-01 at `069cc4b`
  and are now fixed as part of Q03. Kept here for traceability:
  - R3-missing-key-tests: no guard test file exists. Handle it in the same test unit as Q03's
    stage assertions.
  - R3-unawaited-key-io: `void refreshWorkflowKeyActivity` `:718` and `void mintWorkflowKey`
    `:1003`. The marker writes `:740/908/985` are Q03's race.
  - R4-001: `getWorkflowKeyStatus` `:430-499` and `refreshWorkflowKeyActivity` `:362-390` go
    only one parent level, while marker lookup walks 3 levels (`:281-318`).
- **Prerequisites:** Q03 (R3-unawaited-key-io overlaps the Q03 marker-write race; handle together).
- **Source:** `odd/tasks/routing-guard-keys.md` "Advisory follow-ups".
- **Findings:** R3-missing-key-tests (assertions for key expiry, inheritance, parent refresh,
  bootstrap ordering); R3-unawaited-key-io; R4-001 (nested sessions do not inherit through an
  already-inherited parent). R3-sandbox-catchall was a false positive; R3-odd-marker-gap and
  R3-child-session-regex were fixed by T7a-fix.

### Q26. Verifier prose coupling

- **Reconciled 28/11/26 (git-checked):** DONE at source: T1 `65beb19`, T2 `e393440`, T3 `ee82452`, close `99f490f`, all on main.
- **Status:** IN PROGRESS — T1 (docs anchors) DONE-AT-SOURCE (commit `65beb19`, 31 anchor blocks); T2 (verifier checker + re-pin) pending.
- **Deferred (T2):** the `AGENTS.md` `## Secure workflow router (MANDATORY)` block is not anchored in T1 — its bytes must equal the verifier heredoc (`verify-workflow.sh:1305-1319`, byte-compared at `:4453-4472`), so anchoring it requires a verifier edit + re-pin.
- **Prerequisites:** none. Do it with or before Q04; the split must preserve whatever contract
  replaces the literals.
- **Source:** advisor-maintainability (`docs/TODO-HISTORY.md` "2026-10-01 — Advisor dispatch verification PASSED").
- **Description:**
  - The section-7 region carries on the order of ~170 hardcoded grep predicates over prose in
    `WORKFLOW.md`/`AGENTS.md`/skill references; if a literal drifts the verifier fails, so routine
    doc edits break it.
  - Replace prose matching with stable machine markers (e.g. `<!-- workflow:anchor ... -->`) or a
    single declared anchor list, so wording can change freely.
  - Inputs for Q04: 5,008 lines and only 14 functions, all ending by line 1,276; the rest is one
    top-level body. The 16 numbered section markers are the natural seams, and section numbers are
    cited externally, so numbering and order are preserved. Any split re-pins the digest in the
    same change.

### Q53. PM layer: probe (go/no-go)
- **Status:** DONE. The eight-item probe ran: items 1, 2, 3, 5, 6, 7 and 8 were observed and
  passing; item 4 was unobserved and deferred to Q55. Evidence: `odd/tasks/pm-layer.md` and
  `ROUTER-LOG.md`.
- **Prerequisites:** none.
- **Description:** temporary `pm-probe` subagent and `subagent_depth` 4; record the eight
  observations listed in Handover B (nesting, key mint and inheritance, subagent `question`,
  permission prompts, `task_id` resume, key state after expiry, `ce:plan` load, `ctx_memory`).

### Q54. PM layer: sandbox allowlist (cross-project)
- **Status:** DONE as a report (owner-relayed findings plus live smoke corrections, 2026-10-07);
  check (c), `pm-probe` removal, now PASSES in the deployment verification after commit `ae24a7f`.
- **Prerequisites:** Handover A passed to agent-sandbox-integration and reported installed.
- **Description:** The broker-side grant is every `HOST_MUTATION_OPERATIONS` entry except
  `registerProject`, but the reachable PM surface is the intersection of that grant with tools
  registered to the session. A live `pm-odd` session held `host_git_commit`, `host_review_start`,
  `host_review_acknowledge_approved`, `host_review_capture_result`, `host_review_capture_refuter`,
  `host_review_capture_validation`, `host_review_capture_correction_plan`,
  `host_review_capture_unachievable`, `host_review_recover`, and `host_review_validate`. It did not
  hold `host_git_push`, `host_gh_issue_create`, `host_plan_append`, or
  `host_sandbox_result_install`; this change adds `host_git_push` and
  `host_sandbox_result_install`, while `host_gh_issue_create` and `host_plan_append` remain absent
  by design. All five identities are refused by sandbox read/list/grep/diff and mutation tools, so
  PMs do not enter the sandbox. Other owner-relayed answers remain: (1) `task_id` resume YES,
  mechanism unobserved; (2) depth-1 relay REACHABLE, but full context delivery is unverified; (3) PM
  surface includes host reads, AFT, CodeGraph, AST-grep, context and read/glob, with no host bash or
  sandbox tools; (4) no depth-sensitive behavior was reported, and raising depth 3→4 should not
  affect binding, worker initialization or session-root relay resolution.
- **Live smoke correction (observed after owner restart):**
  `host_git_commit({"message":"test: identity probe"})` returned `cannot commit: no applied B→C
  result for this session`; `host_review_start({})` returned `the candidate has no pending changes;
  already-committed work can be reviewed by rerunning review start with --base-ref <commit>`. No
  `HOST_MUTATION_*` token appeared. `host_register_project` is absent from the registered tool set,
  so its deny path is unobservable for `pm-odd` (tool-registration-layer control, not broker
  refusal). Identity binding is confirmed live for permitted operations; the deny path is
  unobservable, not refuted. The security advisor's author→commit→review→approve loop is confirmed
  reachable: commit, review start, capture and acknowledge are all in the observed tool set.
- **Removal correction — check (c) FAILED:** A Task dispatch to `pm-probe` still succeeded, with
  its Q53 probe brief. The canonical→live mirror had not run since commit `8d40f97`, so
  `~/.config/opencode/opencode.json` still defined the agent; restart alone applies nothing. The
  correct deployment sequence is verifier mirror → restart (V1 only; on V2 it is `derive --apply` →
  restart, see `docs/upgrades/opencode-v2-operations.md`). Positively, the still-live `pm-probe`
  refused an instruction shaped like a liveness beacon. Required services are
  `sandbox-broker.service` and `secure-opencode.service`. Related: Q50 (interface contract).
- **Deployment verification (observed after commit `ae24a7f`):** Check (c) PASSES. A Task dispatch
  to `pm-probe` returned `Unknown agent type: pm-probe is not a valid agent type`; the removal is
  live. The canonical→live deployment chain is confirmed end to end: commit → verifier mirror →
  restart → live. A restart alone applies nothing; this is the observation that proved the order.
  `pm-odd`'s live tool set was verified at 12 host-mutation tools: `host_git_commit`,
  `host_git_push`, `host_review_acknowledge_approved`, `host_review_capture_correction_plan`,
  `host_review_capture_refuter`, `host_review_capture_result`,
  `host_review_capture_unachievable`, `host_review_capture_validation`, `host_review_recover`,
  `host_review_start`, `host_review_validate`, and `host_sandbox_result_install`.
  `host_gh_issue_create` and `host_plan_append` are absent by design. Resuming the earlier
  `pm-odd` session retained its prior conversation, a second independent observation of `task_id`
  resume behaviour (the first was the synthetic probe). In this unit, `pm-sdd` was extended to the
  same host-mutation set, retaining `host_sdd_archive_compose` as its route-specific extra. This
  extension is superseded by Q65's retirement of `pm-sdd`.
- **Observed removal-check reconciliation (2026-10-08):** check (c) PASSED by the failed dispatch
  recorded above. Check (b) is PARTIALLY PASSED: installed `/home/james/.config/opencode/plugins/
  sandbox-tools.ts`, `READ_ONLY_AGENTS` lines 64–69, lists `gentle-orchestrator`, `pm-odd`,
  `pm-systematic`, and `pm-sdd`, with no `pm-probe`; the separate broker identity list in
  `agent-sandbox-integration` is unreachable from this workspace (the `~/ai-workspace` listing
  was permission-denied), so that half is UNVERIFIABLE here. Check (a) is PARTIALLY PASSED: live
  `pm-odd` returned business errors for `host_git_commit` (`cannot commit: no applied B→C result
  for this session`) and `host_review_start` (`the candidate has no pending changes…`), with no
  `HOST_MUTATION_*` token; authorization passed for those permitted calls. The deny path is
  unobservable because `host_register_project` is not registered, which is a tool-registration
  control, not a broker refusal. Full detail and the confirmed review boundary are in
  `odd/tasks/pm-layer.md`.

### Q55. PM layer: handoff contract, agents and writer

- **Reconciled 28/11/26 (git-checked):** DONE at source: `8980254`, `551b7d3` on main.
- **Status:** IN PROGRESS. Implementation landed in commit `8980254`. The contract-completeness and
  unit-start branch-verification text landed in `docs/specs/pm-handoff.md` in commit `551b7d3`
  (brief-in `feature_branch` field at `docs/specs/pm-handoff.md:7`; branch criterion/mechanism/PASS/
  BLOCKED hazards at `:15`, ordered unit-start step at `:19`, and deterministic missing-artifact /
  boundary / prerequisite BLOCKED procedures at `:28`). Q55's post-code advisory review is DONE;
  findings and open decisions are recorded in `odd/tasks/pm-layer.md`. This closes the contract-text
  gap, not the pilot: the later `pm-odd` bootstrap run, independent relay-delivery proof, remaining
  smoke/deployment steps, and ten-unit pilot remain open under Q56.
- **Prerequisites:** Q53.
- **Description:** `docs/specs/pm-handoff.md`; `pm-odd`, `pm-systematic`, `pm-sdd` and
  `odd-apply` in `global-config/opencode.json`; PM prompts within budget; guard data
  (`SPECIALIST_WRITERS`, `pm-` as coordinator) with tests first. Q54's live `pm-probe` removal
  verification now passes check (c); see Q54. The post-code advisory review is DONE; see
  `odd/tasks/pm-layer.md`. Route-specific classification is verified, but hard rejection is not (the
  guard is warning-only).

### Q58. PM layer: guard ordering

- **Reconciled 28/11/26 (git-checked):** DONE at source: `7a427d7`, `d25228b`, `4b63481` on main. Relay-delivery proof stays UNVERIFIED.
- **Status:** SLICES COMPLETE AND SHIPPED; the `pm-odd` bootstrap run executed 2026-10-19 as `q58-bootstrap-advisory-clearance-u1` (task `q58-bootstrap`) and addressed the five advisory findings. Slice 1: `7a427d7`; direct-writer-dispatch warning: `d25228b`; advice-before-writer stage: `4b63481`; supporting routing-gate and breadcrumb fixes: `9c215b1`. Implementation commit `b3fba8dd6666af98cf6ba00d61eac425747b9f20` on `chore/q72-t1b-tiny-fix-contract` (six allowed paths, 66 insertions / 8 deletions; owner-supplied readback, not this writer's execution). The exact PM host assessment after that commit returned status 0 with empty stderr: `{"schema":"gentle-ai.review-assessment/v1","risk":"medium","reasons":[{"code":"executable_change","path":"tests/test_pm_handoff_spec.py"}],"changed_paths":6,"changed_lines":74,"candidate":{"kind":"base-diff","base_ref":"deab3b5b07c84c9adbd1ffe4f5b7ed02b8dd1422","consumed":false},"review_due":false,"review_due_reason":"under_budget"}`. No native review is DUE; the reviewed boundary remains `deab3b5b07c84c9adbd1ffe4f5b7ed02b8dd1422`, and the medium slice remains accumulated/pending — NOT passive, approved, or consumed; the external orchestrator drives any future native review. Independent relay-delivery proof remains UNVERIFIED and the bootstrap unit does not count toward the ten-unit pilot. Observed historical closure, scoped to metadata commit `905e347bd2dc25d814e576737bd9a53e1b948c1a` only and not a final result for any later correction commit: the final committed-candidate assessment was `medium` / `under_budget` / `review_due=false` with `changed_paths=6`, `changed_lines=94`, and `consumed=false`; the reviewed boundary was retained at `deab3b5b07c84c9adbd1ffe4f5b7ed02b8dd1422`; the medium slice remains accumulated/pending with no native review due; independent advisor Task `ses_eaa48d2e6ffeXfsGxfQXo4HFLk` inspected the METADATA candidate and returned no blockers before that metadata commit; the metadata receipt was 34 authored changed lines / 28470 bytes with no generated or binary paths; no approval claimed.
- **Bootstrap run executed 2026-10-19:** `q58-bootstrap-advisory-clearance-u1` (task `q58-bootstrap`) cleared the five advisory contract/ledger findings in `docs/specs/pm-handoff.md`, `tests/test_tiny_fix_route.py`, `tests/test_pm_handoff_spec.py`, `ROUTER-LOG.md`, and this item; the dispositions and observed check outputs are in `odd/tasks/pm-layer.md`. No native review is due (`under_budget`); any future native review is external to the implementing writer, independent relay-delivery proof remains UNVERIFIED, and this bootstrap unit does not count toward the ten-unit pilot.
- **Prerequisites:** Q55 and Q56 pilot evidence/caveats remain recorded above. The Q58 implementation, reviewability, and slice evidence are in `odd/tasks/pm-layer.md`. Q58 feeds Q28 (gating matrix).
- **Description:** Slice 1 adds a warning-only check that PM coordinators hold their own route's
  adapter key before gated host mutations and any `host_review_*` call; inherited and wrong-route
  keys do not satisfy it. The binding premise was verified live with a temporary `chat.message`
  probe, which has since been removed. The completed remaining slices warn when `gentle-orchestrator` dispatches a writing specialist directly instead of through its route coordinator, and when a writer is dispatched before the advice record exists. The prior commit-before-review half is superseded by the pre-commit advisory rule recorded in the workflow formalisation. Commits `9c215b1`, `d25228b`, and `4b63481` are recorded in `odd/tasks/pm-layer.md`; the routing-guard suite reports 94 passed / 0 failed (previously 80 passed). The advice-record convention is documented in `WORKFLOW.md` and the tracker.
  **Owner decision: enforced independence.** The coordinating PM cannot dispatch relay lenses;
  review is driven from outside the PM session. Q58's route-key rule is necessary but not
  sufficient: it verifies that the PM loaded its route skill, not that the reviewer differs from
  the author. Require relay-delivery proof from a dispatch outside the coordinating PM session,
  with a genuine provider-issued binding; Q54 showed reachability only, not delivery. The PM itself
  must not dispatch or prove its own relay delivery. The `pm-odd` bootstrap run executed 2026-10-19
  (see Status above), and the independent relay-delivery proof remains UNVERIFIED. Q58 ran through
  `pm-odd` as Q56's bootstrap unit only (see Q56); its review must be driven independently, not by
  the implementing `pm-odd` session.
- **Open question — undecided:** each PM still holds `host_review_start` and review lifecycle
  tools, so a PM can start a review it cannot complete without relay lanes. Options:
  (a) the PM keeps `host_review_start` and another actor drives the lens; or
  (b) review start also leaves the PM session. Do not resolve this in Q58.
- **Supersession (2026-10-23, Q90 decision 1):** the enforced-independence requirement and the
  open `host_review_start` question are RESOLVED for the forward contract: the PM runs the six
  native `asi-review-*` lanes and keeps the review lifecycle, while the lenses are independently
  driven outside the implementing writer, not outside the PM. The historical text above is
  retained unchanged as the record at its date.
- **Open external/upstream item — review relay deadline:** two review lenses expired with `reviewer_relay_deadline_expired: review relay deadline of 600000 ms expired` despite taking 16–19 minutes. The deadline is `RELAY_DEADLINE_MS = 600_000` at `~/.config/opencode/plugins/lib/reviewer-relay-core.ts:112`, overridable through `config.deadlineMs` at `:778` and `:1294`. That file is not tracked here (this repository tracks only `global-config/plugins/lib/routing-guard-helpers.ts`), and nothing in this repository sets the deadline. The fix belongs to the external plugin owner, not local Q58 work; details are in `odd/tasks/pm-layer.md`. New data point (2026-10-14): a resilience review lens needed 26m18s against the 600000 ms deadline; the owner permanently increased the relay timeout, and because that file is not tracked here the fix lives with the external plugin owner.

### Q59. PM layer: verifier
- **Status:** **DONE (source + metadata); activation/deploy UNVERIFIED.** Implementation
  `q59-pm-verifier-impl-u1` is COMPLETE and SOURCE-COMMITTED in five commits on `chore/q72-t1b-tiny-fix-contract` at
  `41fbe77a7ba3214c340e610df935ff7fb73b62c0`: `58b1c8c` (S1), `44f22bd` (S2a), `4677915` (S2b),
  `db85a6b` (S2c), `41fbe77` (S2d/e). Each source commit has an owner-relayed native review
  APPROVED + ACKNOWLEDGED with authority burned: `review-87858bd36a02d266` (S1 + S2a),
  `review-028c45784dd7c5b9` (S2b), `review-5bea3eacbe067a77` (S2c), `review-8bf653955b7f58f5`
  (S2d/e). These are owner-supplied acknowledgements, not worker-produced evidence; no
  acknowledgement token was independently read and no acknowledged source candidate is
  re-reviewed. Observed before this M1 metadata edit: focused 7 Python modules 102 PASS; full
  Python 228 PASS with no skips; routing-guard 104 pass / 0 fail / 254 expectations; direct JS
  harness PASS; `bash -n`, `git diff --check` and pin regex PASS; 103 same-predicate controls
  (91 rejections + 12 accepted); all 43 prompt metrics asserted (orchestrator 57167, PMs 2968 and
  2982; PM cap <6000; numeric orchestrator cap DEFERRED to Q57). Current pin
  `28ff39379aee7460bce784386e62c83bf5f51aea2b93074e2f35230fa299e7ad`; historical `57fdc56c...`,
  `22aa96f9...` and `bdce2e68...` are HISTORICAL, not current. Activation/deploy is UNVERIFIED:
  verifier mirror, service restart, full verifier, deploy and live probes are HOST-ONLY and NOT
  RUN. Unit metadata closure is COMPLETE in the M2/final record; Q59 earns no Q56 pilot credit
  and no deployment claim is made.
  Tracker: `odd/tasks/q59-pm-verifier.md`.
- **Prerequisites:** Q55; easier after Q26 and Q04. Q26 and Q04 are not hard blockers (owner:
  Q04 is NOT a blocker); re-verify Q55 handoff acceptance at implementation start rather than
  inferring it from aggregate status.
- **Description:** replace the single-name `gentle-orchestrator` checks with a coordinator
  set that also asserts the PM identity surface; permission, depth and family-independence checks;
  prompt-size budgets; behavioural probes through the orchestrator (Q51); digest re-pin. The
  historical "23" count is UNVERIFIED and is replaced by the tracker's line-numbered
  inventory/classification. Owner decision (2026-10-19): all prompt sizes are measured
  (`gentle-orchestrator=57167`, `pm-odd=2968`, `pm-systematic=2982`); the PM `<6000`-character cap
  is enforced; the numeric orchestrator cap is deferred to Q57 ("about 8,000" is the planned
  target, not an invented threshold). Corrected PM contract: the orchestrator alone keeps
  `general`; both PMs dispatch a mid-unit tiny fix only to `odd-apply` or `gentle-ai-worker`
  (DeepSeek), never `general`, and otherwise use their PM-authorized writer/verifier lanes (local
  writer `kinver/professional`; verifier OpenAI Sol); strict declared maximum task keys reject an
  unknown key whether `allow` or `deny`. Owner authorization for `global-config/opencode.json` is
  limited to removing `general` from the two PM task maps; source commit1 also changed only the
  two PM Tiny-fix sentences. Seven test modules were extended (six Python, one JS),
  `test_anchor_manifest.py` ran unchanged, and the current pin is
  `28ff39379aee7460bce784386e62c83bf5f51aea2b93074e2f35230fa299e7ad` (historical `57fdc56c...`,
  `22aa96f9...` and `bdce2e68...` are superseded). Split source receipts: S1 253/32,732;
  S2a 189/22,277; S2b 162/13,680; S2c 185/13,674; S2d/e 213/19,607. These five are the committed
  source history, not a pending metadata SHA. Each commit was assessed immediately against its
  prior boundary with `committedOnly=true`, and the now owner-supplied reviews closed the due
  high-risk candidates. Config/prompt runtime is still not attested; full verifier, deploy and
  live probes are HOST-ONLY and were NOT RUN. Q54's identity on a permitted broker call is inferred
  because the broker echoes no identity.
- **Forward check (Q90 decision 1, 2026-10-23):** verify the PM runs the six `asi-review-*` lanes
  and the review lifecycle; do not require a "lack of relays" check. Verify the PM model/prompt
  is `glm-5.3-flash`; keep the `<6000`-character prompt cap, the digest re-pin and the historical
  evidence/status above.

### Q64. PM workflow execution optimisations
- **Status:** DONE (2026-10-09); the owner selected install-then-refine and all four rules are
  formalised in `WORKFLOW.md`, `docs/specs/pm-handoff.md`, and `odd/tasks/pm-layer.md`.
- **Prerequisites:** none; the refinement-loop decision is made (install-then-refine, option a).
- **Source:** owner, 2026-10-09; observations and decision recorded in
  `odd/tasks/pm-layer.md`, “Workflow optimisations (owner, 2026-10-09)”.
- **Description:** confirm the appropriate feature branch before unit work; install each writer
  result before dispatching a fresh writer to refine on the installed base, with only the reviewed
  result committed; run required independent post-code advisory review from the PM before the
  work-unit commit (native review remains separate); and delegate bounded read-only investigation
  to `explore` agents.

### Q30. Workflow documents
- **Status:** DONE-AT-SOURCE (T1 committed `522683b`: both skill files deleted; a detect-only `RETIRED_WORKFLOW_SKILL_PRESENT` check added; pin `12ebaf72…`).
- **Deploy (OWNER, pending):** after the verifier mirror and OpenCode restart, run `rm -rf ~/.config/opencode/skills/workflow-sdd-secure`; the verifier will fail with `RETIRED_WORKFLOW_SKILL_PRESENT` until it is done (intended).
- **Prerequisites:** Q29.
- **Source:** v4.0.0 release notes. `WORKFLOW.md` :7, :11, :35, :39, :86, :100 (Substantial feature
  row), :105-111 (Classification and SDD Selection Rules), :123, :125 (`sdd-verify` verifies
  `sdd-apply`), :127-134 (Context and SDD Artifact Backend; `gentle-ai.sdd-status/v2`), :140
  `host_sdd_*`, :144, :146, :150-155 (Optional SDD Research), :157, :162, :186-187
  (`sdd-archive-compose`), :196-201 (precondition rows), :212, :223-226 (UI lane in SDD), :241,
  :271-273 (Astra rows sdd-design/spec/verify), :297, :302, :321, :418; file-count rules :52-58
  (esp. :55); TDD-mode forwarding :66. `global-config/AGENTS.md` :49-59 and :236. Skills and
  `docs/PLAN.md`: every SDD mention (regenerate the list with `rg -n SDD docs/PLAN.md` when the
  work starts; line numbers drift).
- **Description:**
  - Delete the SDD sections, rows and the `workflow-sdd-secure/` skill (`SKILL.md`,
    `references/sdd-magic-adapter.md`).
  - Rewrite Task Classes and the selection rules to the Q29a route.
  - Replace file-count delegation with the evidence budget.
  - Retitle the "Gentle AI 3.5.0" headings to version-neutral or 4.x.
  - Remove TDD-mode-selection assumptions (test-first is the default; still forward the runner).
  - Remove the `user:host-sdd-runtime-boundaries` block (`host_sdd_status`, `host_sdd_continue`)
    and the `workflow-sdd-secure` routing line in `AGENTS.md`.
  - Update the Astra table.
  - Skills: `workflow-route/SKILL.md` :3, :13, :14, :18, :20, :22;
    `workflow-route/references/session-decisions.md` :9, :11-12, :17 (`sdd-apply-local`/`sdd-apply`
    write path), :34, :38, :50-52, :58, :80, :85, :88; `workflow-odd-secure/SKILL.md` :8, :11
    (file-count triggers), :12, :14; `workflow-odd-secure/references/odd-and-review.md` :3-8, :19,
    :33, :40, :56-57; `workflow-systematic/SKILL.md` :13;
    `workflow-systematic/references/specialists.md` :20.
  - Update the session-decisions write path to the Q29d agents.
  - Update `docs/PLAN.md` at the cited lines.

### Q31. Agent allocation (`global-config/opencode.json`, `tui.json`, `systematic.jsonc` if needed)

- **Reconciled 28/11/26 (git-checked):** DONE: S5b `df2e443` on main; gentle-ai v4 complete (`1d065f8`).
- **Status:** IN PROGRESS — source complete, committed and reviewed; deploy (verifier mirror +
  restart) is the owner's pending step.
- **Prerequisites:** Q29.
- **Source:** v4.0.0 release notes. `global-config/opencode.json`: `gentle-orchestrator` :522
  ("Gentle AI SDD Orchestrator"), :647 (local prompt "# Gentle AI — SDD Orchestrator
  Instructions"); `permission.task` sdd-* :546-555, :594; `host_sdd_*` permissions :622-629,
  :643-644, :2133, :2158-2173; agents `sdd-apply` :1117, `sdd-apply-local` :1165, `sdd-archive`
  :1213, `sdd-design` :1261, `sdd-explore` :1309, `sdd-init` :1357, `sdd-onboard` :1405,
  `sdd-propose` :1453, `sdd-spec` :1501, `sdd-tasks` :1549, `sdd-verify` :1597, `sdd-research`
  :1749 (prompts `{file:./prompts/sdd/sdd-*.md}` plus the "USER-OWNED MAGIC CONTEXT SDD ADAPTER");
  `asi-review-*` :595-600, :1809-2013; `jd-*` :537-539, :672, :720, :770.
  `global-config/tui.json` :6 `opencode-sdd-engram-manage`.
- **Description:**
  - Remove the `sdd-*` agents and their `permission.task` entries.
  - Set every `host_sdd_*` permission to `deny` (owner, 2026-10-01). Deny rather than delete, so a
    host tool that still registers is refused explicitly. Today the global grants
    `host_sdd_status`, `host_sdd_continue` and `host_sdd_task_result` are `allow`, and the
    orchestrator's `host_sdd_attempt_grant` and `host_sdd_archive_compose` are `ask`. All become
    `deny`. This can land before the upgrade (Q37).
  - Add and allow the v4 generic agents per Q29d, with explicit models.
  - Reconcile the re-provisioned `review-*` and `jd-*` agents with our definitions.
  - Retitle the `gentle-orchestrator` description and prompt per Q29c.
  - Drop `opencode-sdd-engram-manage` from `tui.json`.
  - Engram MCP per Q14b.
  - Remove the `./prompts/sdd/` prompt files no agent references.

### Q32. Verifier (`verify-workflow.sh`)
- **Status:** DONE-AT-SOURCE (T0–T5 are committed and reviewed — `odd/tasks/q32-verifier-v4.md`; final pin `14d37ce9…` after Q65; deployment is pending the owner).
- **Prerequisites:** Q29, Q31. Q26 strongly preferred, Q04 preferred.
- **Source:** v4.0.0 release notes; `verify-workflow.sh` line refs below (read-only mapping,
  2026-10-01).
- **Description:** the verifier will FAIL on v4. Remove or replace:
  - §1: `:3380-3383` `gentle-ai sdd-archive-compose --help`; `:3399-3423` required
    `$SKILLS_DIR/sdd-research|sdd-verify|sdd-archive/SKILL.md` and `commands/sdd-research.md`.
  - §6: `:4277-4278` and `:765` require `workflow-sdd-secure` files.
  - §7: `:4108`, `:4118`, `:4132` grep `WORKFLOW.md` for "## Context and SDD Artifact Backend",
    "Optional SDD Research and Diagnostics — Gentle AI 3.5.0", "gentle-ai sdd-archive-compose";
    `:4333`, `:4339`, `:4349`, `:4357` routing-contract SDD strings; `:2788-2793`, `:2870`,
    `:2889`, `:2904` embedded SDD strings.
  - §9: `:352-355` required agents `sdd-research`, `sdd-apply-local`; `:2273` writer/reviewer pair
    `sdd-apply`/`sdd-verify`; `:2641-2643` `host_sdd_*` permission asserts. Move `host_sdd_status`, `host_sdd_continue` and
    `host_sdd_task_result` out of `registeredHostReads` and assert every `host_sdd_*` is `deny`
    (global and orchestrator), keeping the `HOST_MUTATION_OR_RETIRED_DEFAULT_NOT_DENY` code; `:2663-2679` `sdd-*`
    writer and `SDD_RESEARCH_*` checks; `:2699`, `:2767`; `:2916-2919`
    `MAGIC_CONTEXT_SDD_OVERRIDE_MISSING`; `:2950-2958` runtime probes; `:3108-3126` GitHub MCP
    reader lists that include sdd agents; `:4448-4456` probe list; `:4617`.
  - Section 0 AGENTS recovery: `:861-862`, `:941-952`, `:1268`, `:4202-4248` (host-sdd block).
  - Version: the floor at `:3343-3349` is 3.5.0 and passes on 4.0.0; move it to 4.0.0 and replace
    the `GENTLE_AI_V3_5_SYNC_*` codes (`:3366-3372`, read `~/.gentle-ai/state.json`) with
    `GENTLE_AI_V4_*`.
  - "Gentle AI 3.5.0" heading pins: `:4073` (`WORKFLOW.md:74`), `:4118` (`WORKFLOW.md:150`),
    `:4121` (`WORKFLOW.md:50`), `:2813-2815`, `:2866`, `:2872`, `:4316`, `:4321`: replace.
  - File-count delegation pins `:2774`, `:2823`, `:4125`, `:4318`: update to evidence-budget
    wording, ideally via Q26 anchors.
  - Add checks: no `sdd-*` agent or `host_sdd_*` grant present; v4 generic agents registered with
    the expected tools; `gentle-ai sync` exit status handled; review plugin binary-skew awareness.
  - Re-pin `VERIFY_SCRIPT_SHA256` (`:76` and the health plugin) after the edits.
  - **S5b verifier findings (Q31 S5b native review `review-8b540c67721bcaa1`, 2026-10-11):**
    - `R3-WORKSPACE-001` (`verify-workflow.sh:2895`): an empty `workspaceRoot` silently falls back to
      a relative path.
    - `R4-001` (`:3041`): the Magic Context scrubber lookahead silently no-ops if the following
      heading level changes.
    - `R4-002` (`:4800`): `workspaceRoot` undefined at another call site would throw before `fail()`.
    - `R4-003` (`:4813`): the assembler-missing/failed codes leak an absolute host path + raw error.

### Q33. Guard and plugins
- **Status:** DONE-AT-SOURCE (T0–T1 committed and reviewed — `odd/tasks/q33-guard-plugins.md`; commit `f10468b`; Q15 is closed as obsolete; the `astra-sol-upgrade.ts` name check was resolved — it names only `jd-fix-agent`/`gentle-orchestrator`, both present — its runtime resolution remains statically unprovable).
- **Prerequisites:** Q29; Q03 (route namespacing).
- **Source:** v4.0.0 release notes. `systematic-routing-guard.ts` :219 (skill list contains
  `workflow-sdd-secure`), :505 (`host_sdd_` prefix); `workflow-health-check.ts` :8, :40 (comments);
  `astra-sol-upgrade.ts` :42, :57-70 (depend on `jd-fix-agent`/`gentle-orchestrator` names).
- **Description:**
  - Remove `workflow-sdd-secure` from the guard skill list (:219) and the `host_sdd_` prefix
    handling (:505).
  - Close Q15 as obsolete.
  - ROUTE_STAGES for the Q29a route: requirements, plan, tracker, review, namespaced by route
    (relates to Q03 cross-route namespacing and Q18).
  - Update the comments in `workflow-health-check.ts`.
  - Confirm `astra-sol-upgrade.ts` still resolves its agent names after Q31.

### Q34. Upgrade procedure (runbook)
- **Status:** DONE-AT-SOURCE (T0–T1 committed — `odd/tasks/q34-upgrade-runbook.md`; commit `3789cc1` authored `docs/upgrades/gentle-ai-v4.md`, 257 lines). The runbook WAS executed on 2026-10-13 (gentle-ai 3.7.0 → 4.1.1, Steps 1–12), recorded in the Q34 tracker's execution record.
- **Prerequisites:** Q29-Q33 on one gated branch.
- **Source:** v4.0.0 release notes; Q24 (sync overwrites the live config).
- **Deliverable:** [`docs/upgrades/gentle-ai-v4.md`](upgrades/gentle-ai-v4.md) is the sole
  authority for Gentle AI v4 upgrade execution, activation, recovery and completion checks. Q34
  tracks document readiness only; publishing the runbook does not authorize the upgrade.

### Q35. Remove mandatory Engram instructions everywhere (Magic Context is the default memory)
- **Status:** CLOSED — OpenCode side DONE-AT-SOURCE; Claude-side remainders OUT OF SCOPE.
  - Closure finding (read-only sweep 2026-10-11): no live OpenCode mandatory-Engram instruction
    and no Engram-requiring enforcement remains in this repository. The only literal
    mandatory-Engram text is vendored upstream prompt source
    (`global-config/prompts/gentle-orchestrator/upstream/orchestrator.template.md:155-160`,
    `:179-183`) and its byte-exact render
    (`global-config/prompts/gentle-orchestrator/base.md:303-306`, `:326-329`); the overlay
    (`overlay.md:152-182`) replaces exactly those sections at assembly, and the deployed prompt
    (`global-config/opencode.json:590`) is the assembled artifact verified to contain zero
    `engram`/`mem_` residue by `tests/test_orchestrator_prompt_source.py:310-324` (with a planted
    positive control). The `ENGRAM_*` verifier checks are presence-guards that must be KEPT
    (`verify-workflow.sh:3267`, `:4625-4629`, `:3099-3110`, plus the `recover_agents_file` strip
    `:883-884`, `:929-939`). Magic Context is the OpenCode memory rule (`WORKFLOW.md:66`,
    `:131`), deployed via the four generic-agent adapters in `global-config/opencode.json`. No
    verifier re-pin: Q35 makes no `verify-workflow.sh` edit.
  - Done 2026-10-01: Claude Code text stripped. The `gentle-ai:engram-protocol` block was removed
    from `~/.claude/CLAUDE.md`, and the ODD lines now make the task file the durable record, with
    a Magic Context mirror where the runtime has it and Engram "never required". Backup:
    `backups/claude-md/CLAUDE.md.20261001T222932Z.before`.
  - Owner choice: the Engram plugin stays installed until Q14b brings Engram back as an
    inter-agent MCP. Q14b (an optional, never-mandatory scoped Engram MCP for OpenCode) is a
    separate queue item and is NOT part of Q35.
  - Claude-side remainders — SKIPPED by owner decision (2026-10-11): the plugin's SessionStart
    hook (which injects its own "MANDATORY" protocol text) and the planned Claude Code enforcement
    check are Claude-side and outside this repository (`~/.claude/CLAUDE.md` + the Claude Code
    Engram plugin). Engram is deliberately RETAINED as the Claude Code <-> external-advisor memory
    channel, so neither remainder is removed or enforced against. The ODD lines sit inside the
    gentle-ai-managed `agent-routing` block and the protocol block is gentle-ai-managed too, so a
    future `gentle-ai sync` may restore both; that is accepted, not a Q35 open item.
- **Prerequisites:** none for the OpenCode side (already done). Claude Code side: owner confirms
  the scope of edits to `~/.claude` (outside this repo).
- **Source:** owner decision; read-only survey 2026-10-01.
- **Description:**
  - **OpenCode: already enforced.** Magic Context is the OpenCode memory rule (`WORKFLOW.md:66`,
    `:131`). The verifier fails on `LEGACY_ENGRAM_PROTOCOL_REAPPEARED` (`verify-workflow.sh:4625-4629`)
    and on `ENGRAM_UNEXPECTEDLY_ENABLED` (`:3267`); these presence-guards fire on Engram
    REAPPEARING and must be kept through the v4 upgrade. Q14b must not reintroduce a mandatory
    protocol, only a scoped opt-in channel.
  - **Claude Code (Claude-side; OUT OF SCOPE per the 2026-10-11 owner decision — kept for
    history).** The original plan was to remove:
    - the gentle-ai-managed `<!-- gentle-ai:engram-protocol -->` block in `~/.claude/CLAUDE.md`
      (lines 536-564 today);
    - the ODD lines that require an Engram mirror of the tracker (`:579`, `:620-622`, and the
      resume steps that call `mem_*`);
    - the Engram plugin's SessionStart "ACTIVE PROTOCOL … MANDATORY" injection. Disable it, or
      keep the plugin's tools available without the mandatory hook.
    Correction (owner, 2026-10-01): Claude Code cannot reach Magic Context, so its memory
    pathway is Engram only, used mainly in its advisory role. What is removed is the blanket
    mandatory-protocol text, not Engram itself. `~/.claude/CLAUDE.md` now states the
    per-runtime pathway.
  - **Enforcement (Claude-side, OUT OF SCOPE per the owner decision 2026-10-11):** the planned
    check — failing when `<!-- gentle-ai:engram-protocol -->` or a mandatory Engram hook reappears
    (per the deployment-gating constraint, Q28; relates to Q24 sync drift) — is Claude-side and is
    NOT implemented here. No OpenCode enforcement against Engram is wanted; the OpenCode
    `ENGRAM_*` checks guard against re-introduction and stay.
  - **v4:** apply the same rule to v4's managed orchestrator prompts (Q29b, Q30).

### Q36. Non-destructive change set for the v4 upgrade: apply and revert without clobbering drift
- **Status:** DONE. Tool completed 2026-10-02: `scripts/changeset.py`, spec
  `docs/specs/changeset-tool.md` v1.3, 72 tests, three native reviews approved (tracker
  `odd/tasks/changeset-tool.md`; follow-up T5). The v4 change-set CONTENT is authored at upgrade
  time (Q30-Q33), per the build-late rule.
- Status note (2026-10-11): the TOOL is DONE; the v4 CONTENT is build-late BY DESIGN — authored at
  upgrade time — so Q36's tool is DONE and its content is deliberately deferred: no change-set
  content is authorable inside the repo now (no re-pin). The build-late rule is at
  `odd/tasks/changeset-tool.md:17`; the earlier note cited `docs/specs/changeset-tool.md:17`, which
  is the v1.2 changelog note — a citation drift corrected here. Q30–Q33, Q35, Q38 are committed to
  feat/gentle-ai-v4 and Q39's gate is deferred, so the repo-tracked half already reaches live
  through the verifier mirror. The live `~/.config/opencode` surfaces Q36 once claimed are
  regenerated by the verifier's six `recover_*` functions in `verify-workflow.sh`
  (`recover_opencode_config`, `recover_tui_config`, `recover_reviewed_router_skills`,
  `recover_agents_file`, `recover_systematic_config`, `recover_fallback_policy`), not by change-set
  operations. Exactly two genuine remnants remain and neither can live in a change set: (a) the
  retired skill DIRECTORY `~/.config/opencode/skills/workflow-sdd-secure` — the `file_remove` op
  moves a single FILE, so it cannot express a directory removal; it belongs to the Q34 runbook's
  one-time manual `rm -rf`. (b) `~/.claude/CLAUDE.md`'s gentle-ai-managed blocks — the verifier
  cannot reach them, the Claude side is OUT OF SCOPE per Q35, and Q38 says to check them AFTER the
  v4 sync, so they belong to the Q38 post-sync check, not change-set ops.
- **Prerequisites:** Q29 (the changes to encode); Q26 (stable anchors make markdown edits
  addressable).
- **Source:** owner, 2026-10-01: build it all non-destructively, with a simple process to insert
  the changes when upgrading and, ideally, a revert that will not overwrite drift elsewhere.
- **Description:**
  - **Change set:** `upgrade/v4/` holds declarative operations, never whole-file copies.
    - JSON (`opencode.json`, `tui.json`): operations keyed by JSON path, each with
      `expect_before` and `set` (or `delete`).
    - Markdown (`WORKFLOW.md`, `AGENTS.md`, skills, `~/.claude/CLAUDE.md`): operations keyed by
      an anchor or marked block, with the expected current block text and the replacement.
    - Whole files: add or remove only with the expected hash, e.g. deleting `workflow-sdd-secure`.
  - **Apply (`python3 scripts/changeset.py apply --set upgrade/v4 [--dry-run]`):**
    - For each operation, apply it only when the current value equals `expect_before`.
    - If it already equals the target, record it as already applied (idempotent).
    - Otherwise report a conflict and skip that operation. Never overwrite.
    - Write a journal under `backups/upgrade-v4/<timestamp>/` with, per operation, the before
      value, the applied value and the outcome.
    - Finish by running the verifier: mirror, checks, digest re-pin as committed.
  - **Revert (`python3 scripts/changeset.py revert --journal <journal> [--dry-run]`):**
    - Restore an operation's before value only when the current value still equals what apply
      wrote.
    - Anything changed since (gentle-ai sync, other sessions, manual edits) is reported as drift
      and left untouched.
  - **Repo-tracked files** additionally ship as one feature branch (Q30-Q33); `git revert` of the
    merge is the repo-level rollback. The live files under `~/.config/opencode` and `~/.claude`
    are what the journal protects.
  - **Gating (Q28):** apply refuses when the verifier fails before it starts, and reports the
    verifier result after it finishes.
  - **Failure paths:**
    - The journal is write-ahead: each operation's before value and intent are recorded and
      flushed BEFORE its write, and the outcome after it. An interrupted apply is resumable,
      because rerunning treats applied operations as idempotent and pending ones as fresh.
    - Revert ignores operations whose apply outcome was conflict-skip or already-applied (it
      wrote nothing).
    - Revert refuses a missing journal, or one that fails its checksum or schema, and changes
      nothing.
    - Both tools take a lock so two runs cannot interleave.
  - **Contents (owner, 2026-10-01):** the set includes
    - the `host_sdd_*` → `deny` operations and the matching verifier change, as one unit (Q37);
    - the strict-TDD removals (Q38);
    - the in-flight SDD preflight (Q39). Apply refuses while any in-flight SDD change lacks a
      recorded disposition.
  - **Tests:** a fixture tree covering clean apply, already-applied, conflict-skip, interrupted
    apply then resume, revert, revert-with-drift-preserved, revert of a conflict-skipped
    operation (no-op), and a missing or corrupt journal (refused).

### Q37. Deny the `host_sdd_*` tools (merged into the Q36 change set)

- **Reconciled 28/11/26 (git-checked):** DONE via Q36 (gentle-ai v4 complete, `1d065f8`).
- **Status:** MERGED into Q36 (owner, 2026-10-01: "this should be part of the script"). Not
  applied early. The details below define the Q36 operations and preflight.
- **Prerequisites:** none. It is a global tooling change, routed as source change, then native
  review, then verifier mirror and restart.
- **Source:** owner, 2026-10-01; current grants listed in Q31.
- **Description:**
  - Set the five open `host_sdd_*` grants to `deny` in `global-config/opencode.json`.
  - Update `verify-workflow.sh` `registeredHostReads` and the deny assertion, then re-pin the
    digest.
  - Mirror, then restart.
  - Effect: SDD host tools stop working on 3.7.0 too. Acceptable only if no SDD work is in
    flight.
  - **Ordering guard:** the `opencode.json` deny and the verifier update land in ONE commit, and
    the verifier must pass on that commit before the mirror. Applying either half alone fails the
    verifier (`HOST_READ_PERMISSION_MISMATCH`, or the new deny assertion).
  - **Precondition check:** confirm no SDD change is in flight before applying. Use
    `gentle-ai sdd-status` on 3.7.0 for each registered project, and look for active
    `openspec/changes/*` or Magic Context `SDD_ARTIFACT` keys. If any are found, stop and ask
    the owner.

### Q38. Remove strict-TDD references (v4 retires `strict_tdd`)
- **Status:** DONE-AT-SOURCE (commit `5ba5226`; the three live wording sites rewritten; the orchestrator prompt regenerated and its digest + ledger citation updated; no re-pin; the proposed verifier Gate DEFERRED — it would fire on `docs/PLAN.md:80`, which retains `strict_tdd` as a forbidden dependency).
- **Prerequisites:** Q29c (the orchestrator prompt decision decides how its block is removed).
- **Source:** v4.0.0 release notes (`sync --strict-tdd` rejected; a saved `strict_tdd` enables
  nothing; test-first guidance installed by default). Read-only survey 2026-10-01.
- **Description.** Remove or rewrite:
  - `global-config/opencode.json:647`, the `gentle-orchestrator` prompt's "Strict TDD Forwarding
    (MANDATORY)" block, which reads `strict_tdd: true` from the SDD init record and injects
    "STRICT TDD MODE IS ACTIVE".
  - `WORKFLOW.md:66` and `global-config/skills/workflow-odd-secure/references/odd-and-review.md:19`:
    "Forward resolved TDD mode, its source, and exact test runner". Rewrite to: test-first by
    default for runnable deterministic behaviour changes, and forward the exact test runner.
  - `global-config/skills/workflow-odd-secure/SKILL.md:14`: "TDD mode and runner" becomes
    "test runner".
  - `~/.claude/CLAUDE.md:550` and the ODD paragraph "Resolve effective TDD on/off …": same
    rewrite. These sit in gentle-ai-managed blocks, so v4 sync may supersede them; check after
    sync.
  - The gentle-ai-managed `sdd-*` skills, prompts and commands that carry strict-TDD files, under
    `~/.config/opencode/{skills,prompts/sdd,commands}` and `~/.claude/skills`
    (`sdd-apply/strict-tdd.md`, `sdd-verify/strict-tdd-verify.md`, …). v4 sync retires the
    managed SDD assets. Verify that it did, and remove only provably managed leftovers. Never
    touch user-owned files.
  - Saved `strict_tdd` keys in SDD init records (Magic Context, Engram): leave them. They are
    inert on v4, and v4 preserves persisted SDD keys.
  - **Gate (DEFERRED):** the proposed verifier check — fails if `strict_tdd`, `--strict-tdd` or
    "STRICT TDD MODE" reappears in the canonical config, the workflow docs or the skills — is
    NOT implemented: it would false-fire on `docs/PLAN.md:80`, which keeps `strict_tdd` as a
    forbidden v4 dependency, and would force a re-pin plus another high-risk review.

### Q39. SDD changes in flight at upgrade time

- **Reconciled 28/11/26 (git-checked):** OBSOLETE: all six SDD changes abandoned (owner 2026-10-12); upgrade complete.
- **Status:** RECORDED — inventory captured 2026-10-11; owner dispositions recorded 2026-10-12; gate not yet implemented (Q28 PLANNED). Still gated by "owner decides to upgrade" and remains a preflight of the Q36 apply.
- **Prerequisites:** none to inventory. Each disposition needs the owner and runs in that
  project's repository.
- **Source:** v4.0.0 removes SDD commands and phases but preserves user-owned files and persisted
  SDD keys, so in-flight changes survive with no tooling to continue them. Survey 2026-10-01.
- **Inventory today (unarchived `openspec/changes/*`):**
  - agent-sandbox-integration: `role-based-subagents`, `agent-host-tools`,
    `reviewer-relay-transport`
  - opencode-workspace/vision: `mock-ui-test`
  - peak-redir: `peak-hour-routing`
  - sdd-quality/mini-sdd: `local-apply-test`

  Some may be stale. Magic Context `SDD_ARTIFACT key=` records (OpenCode) and Engram `sdd/*`
  topics (Claude Code) were not enumerated here.
- **Preflight (in the Q36 apply):** enumerate in-flight changes on 3.7.0, using
  `gentle-ai sdd-status` per registered project, non-archived `openspec/changes/*`, Magic Context
  `SDD_ARTIFACT` keys and Engram `sdd/*` topics. Write the list to the journal. Refuse to apply
  while any change lacks a recorded disposition.
- **Disposition per change (owner chooses one):**
  1. **Finish on 3.7.0 first** (preferred when near done): complete apply, verify and archive
     before upgrading.
  2. **Convert to ODD** (the former-SDD route in `docs/PLAN.md`):
     - proposal and spec → `docs/brainstorms/<change>.md` (requirements);
     - design → `docs/plans/<change>.md`, plus decisions in the feature document;
     - tasks → `odd/tasks/<change>.md` checklist, keeping checked state and stable IDs;
     - apply-progress and verify results → the feature document's Progress section and
       evidence.
     Keep the original OpenSpec folder read-only and link it from the feature document. Resume
     under ODD after the upgrade.
  3. **Abandon:** move it to the archive marked abandoned, with a one-line reason in the
     project's ledger.
- **Record:** a row per change in the project's tracker or `ROUTER-LOG.md` with its disposition.
  The Q36 journal references them.
- **Gate:** the apply preflight is the enforcement point (Q28).

#### Q39 inventory (read-only, 2026-10-11)
Six unarchived SDD changes exist across four external projects (roots: `/home/james/agent-sandbox-integration`, `/home/james/opencode-workspace/vision`, `/home/james/peak-redir`, `/home/james/sdd-quality/mini-sdd`). The premise that they are stale is only partly true — two are live work. Per the 2026-10-11 decision, no disposition is made from this repository; each change's disposition is OWNED BY ITS PROJECT, and `agent-sandbox-integration` has already begun its own v4 retirement (`docs/upgrades/gentle-ai-4.md`).

| Change | Project | State observed | Disposition owner/status |
|---|---|---|---|
| `agent-host-tools` | agent-sandbox-integration | every task complete except Phase 5.1–5.6, each explicitly marked "Superseded by the gentle-ai 4 retirement" with a pointer to `docs/upgrades/gentle-ai-4.md` | superseded; project-owned archive |
| `reviewer-relay-transport` | agent-sandbox-integration | complete; has `archive-report.md` ("PASS; 13/13 complete; 7/7 requirements, 13/13 scenarios, zero findings; runtime ledger complete") which states the change directory "MUST NOT be deleted or moved" | done; leave in place |
| `role-based-subagents` | agent-sandbox-integration | Phase 0 and Phase A complete; Phases B, C and D unstarted | ACTIVE — project-owned |
| `peak-hour-routing` | peak-redir | 1.1–1.3 complete; task 1.4 BLOCKED on a host write with the finished config preserved as `rate-limit-fallback.json.new`; Phases 2–4 unstarted | ACTIVE/BLOCKED — project-owned |
| `mock-ui-test` | opencode-workspace/vision | header reads "Status: MOCK — planning simulated; apply runs for real in two lanes"; T1–T3 all pending | test fixture — project-owned |
| `local-apply-test` | sdd-quality/mini-sdd | NOT READABLE from this repository (read denied) | unknown — needs another route |

Gate reality: the "apply refuses while unarchived SDD changes exist" behaviour is NOT implemented — `docs/specs/changeset-tool.md:31-32` places that preflight out of scope, `scripts/changeset.py` exposes only a caller-supplied `--verify-cmd`, and the planned enforcement point is Q28 (status PLANNED). Nothing therefore blocks the Q36 apply today. Q39's own disposition rule (finish on 3.7.0; convert to ODD; or abandon-archive with a one-line reason) is exercised by each owning project, not here.

#### Q39 dispositions — OWNER DECISION (2026-10-12)

After reviewing `gentle-ai sdd-status` against the live projects, the owner records that ALL SIX in-flight SDD changes are ABANDONED as SUPERSEDED:

| Change | Project | Disposition | One-line reason |
|---|---|---|---|
| `agent-host-tools` | agent-sandbox-integration | abandon-archive | superseded |
| `reviewer-relay-transport` | agent-sandbox-integration | abandon-archive | superseded |
| `role-based-subagents` | agent-sandbox-integration | abandon-archive | superseded |
| `peak-hour-routing` | peak-redir | abandon-archive | superseded |
| `mock-ui-test` | opencode-workspace/vision | abandon-archive | superseded |
| `local-apply-test` | sdd-quality/mini-sdd | abandon-archive | superseded |

**Recorded 2026-10-12, BEFORE the binary upgrade** — `gentle-ai sdd-status` exists only on 3.7.0, so this had to precede the binary upgrade; it satisfies the runbook's "Q39 in-flight SDD dispositions are RECORDED" precondition (`docs/upgrades/gentle-ai-v4.md`, the checklist item after the Q39 item).

**Differential for the record (do not drop it):** the 2026-10-11 read-only inventory classified `role-based-subagents` (Phases B–D unstarted) and `peak-hour-routing` (task 1.4 blocked on a host write, config preserved as `rate-limit-fallback.json.new`) as ACTIVE, and `agent-host-tools` as self-marked superseded. The owner's review of the live `sdd-status` is the authority; the earlier classification is retained here so the change of judgement is visible.

**Scope of "abandon":** the changes are NOT implemented. NO change directory is deleted, moved or modified by this decision — in particular `reviewer-relay-transport` carries an `archive-report.md` stating its directory MUST NOT be deleted or moved, and that constraint is unaffected.

**Gate:** the change-set gate for Q39 remains unimplemented (`docs/specs/changeset-tool.md:31-32`); the operator is the only enforcement, and this recorded decision IS that enforcement for this upgrade.

### Q65. Retire `pm-sdd`
- **Status:** DONE-AT-SOURCE (T0–T1 committed and reviewed — `odd/tasks/q65-retire-pm-sdd.md`; commit `5aadb9f`; the decision was RETIRE; two follow-ups remain: the external `sandbox-tools.ts` `READ_ONLY_AGENTS` entry and T1's `R4-migration-vacuous-zero`).
- **Prerequisites:** Q30 (the `workflow-sdd-secure` skill disposition) and Q31 (done); coordinate
  with Q61, which currently lists `pm-sdd` as the SDD route PM.
- **Source:** `odd/tasks/q31-agent-allocation.md` S5b post-code advisory (2026-10-11); Q54's
  host-mutation extension of `pm-sdd`; `odd/tasks/pm-layer.md:24,315`.
- **Description:** gentle-ai v4 retires SDD, so `pm-sdd` has no route left to coordinate. Decide
  retire (default) vs repurpose, then: remove the `pm-sdd` agent block from
  `global-config/opencode.json` (prompt loads `workflow-sdd-secure`); drop `pm-sdd` from the
  orchestrator `permission.task` allows, the guard's coordinator map (`pm-sdd`→`workflow-sdd-secure`),
  the verifier PM lists, and `docs/specs/pm-handoff.md` if named; drop `pm-sdd` from the external
  `sandbox-tools.ts` `READ_ONLY_AGENTS` list; pair the verifier edits with the config change and
  re-pin `VERIFY_SCRIPT_SHA256` (Q31 pattern); correct Q61 to drop `pm-sdd`.

### Q66. Q31 S5a assembler-finding follow-ups
- **Status:** DONE-AT-SOURCE (T0–T2 committed and reviewed — `odd/tasks/q66-assembler-hardening.md`; deployment is pending the owner).
- **Note:** implementation commits `61f85e4` (T1 assembler hardening) and `9d85764` (T2 marker coupling); deployment is pending.
- **Prerequisites:** Q31 (done).
- **Source:** Q31 S5a native review (`review-1633e87da601f9dd`), 2026-10-11.
- **Description:** harden `global-config/prompts/gentle-orchestrator/assemble-orchestrator-prompt.py`
  per six non-blocking findings: `R3-ASSEMBLER-FAILURE-PATHS-UNTESTED` (WARNING — loud-failure paths
  untested: nested markers, unknown kind, empty body, duplicate ids, malformed markers),
  `R3-ASSEMBLER-ATTR-PARSER-FRAGILE`, `R3-ASSEMBLER-ORDERING-HAZARD-UNGUARDED` (replace-after-add /
  add-after-remove), `R4-ATTRPARSE-001`, `R4-EXITCODE-001` (environment failures exit 1 vs the
  documented exit 2), `R4-MARKER-COUPLING-001` (WARNING — the delegation-progress comment pair is
  split across a guarded and an unguarded base section).

### Q67. Retired SDD command detector
- **Status:** DONE-AT-SOURCE (T0–T1 committed and reviewed — `odd/tasks/q67-retired-sdd-command-check.md`; T1 commit `365b718`; native review `review-01bc0dd6dde6aeeb`; `VERIFY_SCRIPT_SHA256` re-pinned `d89dc81a`; deployment pending the owner).
- **Prerequisites:** none.
- **Source:** post-v4-upgrade incident 2026-10-13: `sdd-code.md` survived the v4 sync in the
  deployed `~/.config/opencode/commands/` and stayed live; tracker
  `odd/tasks/q67-retired-sdd-command-check.md`.
- **Description:** add a detect-only `RETIRED_SDD_COMMAND_PRESENT` check to `verify-workflow.sh`
  (a `COMMANDS_DIR`/`WORKFLOW_VERIFY_COMMANDS_DIR` seam, an explicit denylist, and a committed
  `tests/test_retired_commands.py` with four fixtures), re-pinning `VERIFY_SCRIPT_SHA256` LAST.
  Full scope, constraints and acceptance criteria are in the tracker.

### Q69. Sandbox lifecycle rule in the local worker prompt
- **Status:** DONE-AT-SOURCE (committed; reviewed)
- **Prerequisites:** Q68.
- **Source:** the follow-up recorded by Q68 T1 (2026-10-14); tracker `odd/tasks/q68-sandbox-lifecycle-prompts.md`.
- **Description:** extend the sandbox lifecycle ordering rule to the `gentle-ai-worker-local` prompt in `global-config/opencode.json` (identical text to Q68) and cover all four worker agents in `tests/test_sandbox_lifecycle_prompts.py`; deployment (mirror + restart) remains the owner's action.

### Q76. Gemini API advisor route (Antigravity substitute) and the Antigravity Argon/Flash split

- **Reconciled 28/11/26 (git-checked):** OBSOLETE: Gemini advisor route retired (`a3d8564`, merge `54115d5`).
- **Status:** IMPLEMENTED on `feat/gemini-api-advisor-route` (Claude Code, at the owner's request,
  2026-10-17). Tracker: `odd/tasks/q76-gemini-api-advisor-route.md`. Pending items:
  - pre-code advice from the `advisor-*` lanes (owner dispatch from the OpenCode TUI);
  - native review of the T1 commit on the `asi-review-*` lanes (`review assess`: high, review due);
  - verifier mirror and restart.
- **Prerequisites:** none. Stacked on `chore/pm-layer-completion` for Q72's allowlist test and the
  advisor `noFallbackAgents` entries.
- **Source:** owner request, 2026-10-17. Google API credits are a pool separate from the
  Antigravity subscription, and Argon is now on that subscription too.
- **Description:**
  - In-OpenCode `advisor-gemini-pre`/`-post` (Argon, delegate-only) and `advisor-gemini-evidence`
    (Flash, sandbox-only) supply Antigravity's half of the pair under the `gemini-api-substitute`
    rule (`WORKFLOW.md`).
  - The verifier checks this with `geminiAdvisorRouteFailures`; `tests/test_gemini_advisor_route.py`
    runs that check against fixtures.
  - Antigravity gets `argon_advisor` and `evidence_collector` custom agents through the
    `changesets/q76-antigravity-agents` change set. See `docs/gemini-api-route.md`.

### Q78. host_review_materialize permission for the ce:review pipeline

- **Reconciled 28/11/26 (git-checked):** DONE at source: `2800586` on main, review approved; corrections `47781da`, `a104abc`.
- **Status:** IN PROGRESS. T1 DONE-AT-SOURCE (commit `2800586`); native review `review-9acb2006667ef984` approved and acknowledged, authority burned. Metadata record and R4-002/R4-004 follow-ups are in progress.
- **Prerequisites:** broker-side `host_review_materialize` registration and the `ce:review` helper unit in `agent-sandbox-integration`; until installed, the permission is inert.
- **Source:** owner decision 2026-10-17; pre-code advice in `odd/advice/q78-host-review-materialize.md`.
- **Description:** grant explicit `allow` under `permission` to `gentle-orchestrator`, `pm-odd`, and `pm-systematic`, with a global `deny` default; add the PM `tools` map entries where applicable; enforce the exception, exact per-agent grants, positive controls, and negative agent sweep in `verify-workflow.sh`; re-pin `VERIFY_SCRIPT_SHA256` last. This is the advisory `ce:review` helper path, not native `asi-review-*`. Full scope, constraints and checks: `odd/tasks/q78-host-review-materialize.md`.

### Q85. ce:review pipeline host permissions

- **Status:** DONE for config, verifier and source verification. Broker-side registration and runtime effect remain unverified.
- **Prerequisites:** broker-side registration of `host_review_pipeline_run` and `host_review_persist` must be confirmed before runtime effect is claimed.
- **Source:** `odd/tasks/q80-review-pipeline-host-permissions.md`.
- **Description:** Grant `host_review_pipeline_run: allow` and `host_review_persist: ask` to `gentle-orchestrator`, `pm-odd`, and `pm-systematic`; retain global `deny`, verifier enforcement, per-agent controls, PM tool-map coverage, and a negative sweep. No branch switch; owner-authorized counted-unit PM metadata commit (worker never commits).
- **Verification (2026-10-22):** `python3 -m json.tool global-config/opencode.json` exit 0 (stderr empty); 43 agents total, three coordinators grant `allow`/`ask` as specified, remaining 40/40 permission maps inspected with zero explicit either key (offenders `[]`); `bun tests/test_review_pipeline_permissions.js` exit 0 with all extracted verifier assertions and reverted-fixture positive controls passing; `bash -n verify-workflow.sh` exit 0 (no output); `python3 -m unittest discover -s tests` exit 0 — 244 tests OK, zero failures/errors, no child `node` denial; verifier pin canonical literal and computed script SHA both `28ff39379aee7460bce784386e62c83bf5f51aea2b93074e2f35230fa299e7ad`; extracted `read_verify_script_pin` regex matches the real source plus single-quoted and double-quoted 64-hex fixtures; focused rerun `python3 -m unittest tests.test_orchestrator_prompt_source -v` exit 0 — `Ran 29 tests`, `OK`, zero failures/errors, including `test_verifier_script_pin_matches_its_own_regex` (no full-suite rerun; correction round 1/1, 2026-10-23); deployed plugin/pin not probed. Q56 counted unit 1/10 (2026-10-22); metadata commit 916a4f5e3291f42507bfb47b429bcea5c6d65e4c; assessment passive (3 paths / 33 lines, review_due=false). Broker registration remains a prerequisite for any runtime claim.

### Q85a. PM unit-start deterministic anchor
- **Status:** DONE (source already complete; no source change in the metadata verification unit `q85a-pm-verify-u1`; metadata commit 1ab7647be851e2930c23023c87daa42564086066; assessment passive (4 paths / 29 lines, review_due=false)). Current focused checks: PM handoff 26 OK; PM layer prompts 13 OK including 7 PositiveControls; orchestrator prompt source 29 OK; full Python suite `Ran 244` OK with zero failures/errors/skips; `bash -n verify-workflow.sh` and `python3 -m json.tool global-config/opencode.json` exit 0. Current prompt SHA-256 `521796dfbfc71a125e49b8bbd8127de7197a491b12a0ea8bd942c29de64a046b` (59,950 bytes); `74838e16cf689f8c3f862dc56d3d9dc22f925dab8b8dcabc4d849bf96a2dd2ac` is HISTORICAL, not current. The owner-authorized current-state lifecycle wording records that the applied source is present and verified, while the original `sandbox_finish`-before-`sandbox_apply` sequence is not independently re-verifiable from current artifacts. Q56 counted unit 2/10 (2026-10-22).
- **Prerequisites:** Q79 deterministic host-tool mirror ownership contract.
- **Description:** replace the PM's unavailable `tracker_sha256` comparison with a read-verified
  tracker byte/character count, literal last-line text, and feature-branch HEAD SHA. Suspend hash
  duties until the deterministic host tool lands; see `odd/tasks/q85-unit-start-anchor.md`.

### Q89. Multi-agent v2 phase 1 — inert plan-task permissions
- **Status:** DONE for phase 1 (inert permissions; source and metadata complete). Planning
  `q90-phase1-plan-u1` committed as `28d4a4368e0e3925069208ce7775b73c84c4922a`; T2 source
  `473c9cd85db1c70122ed5ea007241fce10be9f59` (7 additions, 0 removals; config blob
  `854e5c4...`). Owner decision (2026-10-23) closed the T2 medium slice and advanced the reviewed
  boundary from `b154ef3a33ce692bba5218c0547def92755dc371` to
  `22132adc686629cceaa7b32e469c5ec10d009e2a` (metadata). The prior owner-supplied assessment is
  medium/`under_budget`, 5 paths / 287 changed lines. This is owner closure, NOT native review or
  approval. Deployment/restart and consumer loading are the owner's separate host action and
  remain UNVERIFIED; the tools are inert and not live. Tracker
  `odd/tasks/multi-agent-v2-phase1.md`; advice `odd/advice/multi-agent-v2-phase1.md`. One metadata
  factual correction round (round 1 of 1) is historical; source bytes unchanged. Metadata identity
  and assessment are PM-supplied; no independent verification is claimed here.
- **Prerequisites:** committed input `docs/contracts/multi-agent-v2-workflow-prompt.md` (commit
  `92a2a38`, base `41c293de5365c861242ed78999a3fbc1d565e5fb`); RDD enabled (global); current
  `global-config/opencode.json` permission blocks. Phases 2-4 are OUT OF SCOPE: they belong to
  agent-sandbox-integration and require separate authorization.
- **Source:** owner-supplied multi-agent v2 contract and dispatch brief, 2026-10-23.
- **Description:** phase 1 only — add inert permission entries for `host_plan_write`,
  `host_gate_verdict` and `host_task_mark`: global deny after `host_plan_append`; `pm-odd` and
  `pm-systematic` `host_plan_write`/`host_task_mark` ask after `host_sandbox_result_install`.
  No tool implementation, no tools-map key, no orchestrator grant, no `host_gate_verdict` PM
  grant, and no `WORKFLOW.md`/tracker-rule/plan-root-protection change. The prompt is committed
  input, not output. The tracker records the exact line positions, author split, tool contracts
  and T2/T3 acceptance.
- **Count:** Q56 counted unit 5/10, explicitly authorized by the dispatch brief even though
  earlier planning units were not counted.

### Q92. Cache prune: orphaned AFT download temp files and approval-triggered runs

- **Reconciled 28/11/26 (git-checked):** DONE: `32f1ef7` on main. Confirm the `.path` unit is installed.
- **Status:** IMPLEMENTED (Claude Code, owner-authorized exception to advisory-only, 2026-10-28);
  uncommitted, pending owner review and commit.
- **Prerequisites:** none.
- **Description:** `/home` filled on 2026-10-28; about 31 GiB was interrupted AFT binary
  downloads (`~/.cache/aft/bin/v*/aft.<pid>.<epoch-ms>.<hex>.tmp`) that nothing cleaned, and the
  weekly `opencode-cache-prune.timer` had skipped every run since 2026-10-23 because plugin
  auto-updates invalidate the config-bound approval before the timer fires.
  - `prune-opencode-plugin-cache.py` gains an AFT temp pass (`--aft-bin-dir`,
    `--aft-temp-min-age-hours`, default 24): exact name shape, direct child of a `v<semver>`
    directory, regular file owned by the user, writer pid not running, older than the minimum
    age, revalidated before unlink. It runs before and independently of the auto-update lock
    and health approval, which still gate plugin-cache pruning unchanged.
  - `systemd/opencode-cache-prune.path` (new; `.service` and `.timer` copied verbatim from
    `~/.config/systemd/user/`) starts the prune service whenever `verify-workflow.sh` writes a
    fresh approval (atomic rename; `PathChanged=` verified to fire on it). The weekly timer
    stays as a fallback. `verify-workflow.sh` is unchanged, so its digest pin is unaffected.
  - The service drops `ConditionPathExists=` on the approval: the AFT pass needs none and the
    plugin pass already skips with exit 0 when it is missing.
  - Unreadable or vanished version dirs and out-of-range pids are skipped (file kept) instead of
    aborting the run (independent verifier advisories, fixed with tests).
- **Checks:** `python3 -m unittest tests.test_prune_aft_temp` (12 tests, RED observed before each
  change); full `python3 -m unittest discover -s tests` green (370); `systemd-analyze --user
  verify` on the units; dry run against the live cache selected only one orphan. Independent
  verifier: S1-S8 pass, no blockers. Path and service units installed in
  `~/.config/systemd/user/` and the path unit enabled.

### Q40. V2 prerequisites and blockers
- **Status:** DONE (superseded 2026-10-31 by the executed cutover; V2 runs 2.2.5, not the 2.2.2
  probe target). Every blocker this item tracked was cleared: gentle-ai v4, a V2-compatible
  Systematic, the third-party plugin dispositions, the sandbox adapters (Q47) and the target
  version. Live state and open items: `HANDOFF.md`.
- **Prerequisites:**
  - gentle-ai v4 upgrade complete (Q29-Q39), because native review on V2 needs v4.
  - A V2-compatible Systematic release (external).
  - Each third-party plugin either has a V2 release or is retired (`~/ai-workspace/OPENCODE-V2-PLUGIN-TASKS.md`).
  - The agent-sandbox-integration V2 port (Q47).
- **Description:** track each blocker with its evidence link, and re-check upstream before
  scheduling. Owner decides the target V2 version: at least 2.0.15 (OpenChamber); gentle-ai's
  review proof is on 2.0.19; latest is 2.0.21.

### Q41. Side-by-side V2 probe (non-destructive; answers the unverified behaviour)

- **Reconciled 28/11/26 (git-checked):** OBSOLETE: V2 is live.
- **Status:** READY once V2 can be installed beside V1 (it ships an `opencode2` binary; confirm the
  install channel).
- **Prerequisites:** none. Run against a scratch COPY of the config (separate `XDG_CONFIG_HOME`),
  never the live one.
- **Description.** Probe and record:
  - whether `plugin` (V1 key) and global `~/.config/opencode/plugins/*.ts` auto-load still work;
  - `{file:...}` prompt includes;
  - `mode`, `hidden`, `variant` and the `tools` maps;
  - the `permission.task` → `subagent` mapping and `host_*`/`sandbox_*` tool-id permissions;
  - whether `opencode agent list`, `opencode debug agent <name>` and `opencode run --format json`
    exist, and their output shape (the verifier depends on all three);
  - tool-call refusal by throwing from `execute.before`;
  - `tui.json` + `tui.jsonc` → `cli.json` migration (including the herdr entry);
  - the V2 event fields the guard reads (`input`, task output with `ses_` ids, command parts).
  Results feed Q42-Q45.

### Q43. Config for V2 (`global-config/opencode.json`, `tui.json` → `cli.json`)
- **Status:** DONE (2026-10-29; deployed through `derive --apply`, which mirrors `cli.json` into the
  derived root). Source: `global-config/opencode.json`, `global-config/cli.json`,
  `tests/test_v2_config.py`. The cutover-time removals below belong to the Q46 change set.
- **Prerequisites:** Q41, Q40 (plugin list).
- **Description:**
  - Keep V1-compatible keys while dual-running (V2 normalises them in memory). Move to native
    V2 keys only after V1 is retired.
  - Decide on the dropped `subagent_depth: 3` (V2 has no equivalent) and `compaction.prune`.
  - Update the plugin list per `~/ai-workspace/OPENCODE-V2-PLUGIN-TASKS.md`: upgrade magic-context and aft; remove sdd-engram-manage,
    gentle-logo, the auto-update local build (it rewrites `plugins` → `plugin`) and statusline
    until #97 is fixed.
  - Add a canonical `global-config/cli.json` and retire `tui.json` handling once V2 is the
    runtime.
  - Add the static orchestrator rule `{ action: "subagent", resource: "*-astra", effect: "allow" }` to
    the V2 `gentle-orchestrator.permissions`: on V2 the astra plugin creates the `-astra` aliases but a
    plugin cannot amend a config-defined agent's permissions (B1 follow-up, 2026-10-29).
  - **Done (valid on V1 and V2 at once, verified on isolated V1 1.19.5 and V2 2.2.0):**
    - `experimental.subagent_depth: 4` next to the top-level `subagent_depth: 4` (V1 ignores the new key and
      keeps the old; V2 ignores the old and reads the new; the default is 1);
    - `"*-astra": "allow"` last in `gentle-orchestrator.permission.task` (V2 maps it to the final
      `subagent` rule; the Astra plugin only creates the aliases);
    - a canonical `global-config/cli.json` with an empty `plugins` list.
  - **Decisions:** keep the V1 `plugin` key (V2 normalises it; `plugins` plus the auto-update fork would be
    rewritten back); keep `compaction.prune` (V2 ignores it with a warning); keep `external_directory`
    as is (V2 default is allow; `ask` auto-rejects in a non-interactive `run`).
  - **Cutover caveats (Q46):** (1) install `cli.json` BEFORE the first V2 TUI start: without it V2
    migrates `tui.json` into `cli.json` and copies the V1-only TUI plugins (statusline 1.3.1,
    gentle-logo, the auto-update local file, usage-total), which cannot load. (2) `tui.jsonc` is never
    migrated: the herdr and aft entries living there are re-created with `herdr integration install
    opencode`; magic-context/aft/systematic TUI parts load with their server plugin. (3) The V2 profile
    drops the entries V2 cannot load: `opencode-usage-total`, the `file://` auto-update build and the
    `file://` rate-limit-fallback fork (until ported).
  - Review note (native review `review-380ebd5f6d64e80b`, approved): the `*-astra` wildcard authorises any
    agent whose id ends in `-astra`, not only generated aliases. Accepted because aliases are the only
    such agents today; re-check this if another plugin or config ever defines a `*-astra` agent.
  - Open: nested subagent chains also need each dispatching agent to keep a `subagent` allow, which
    `permission.task` already provides; re-check `general`, which V2's built-in default denies.

### Q44. Verifier V2 mode (`verify-workflow.sh`)
- **Status:** DONE for engineering (2026-10-31); one proof outstanding. Everything from the 2026-10-29 partial (OC_MAJOR detection and
  `oc-probe.sh`, the `debug agents` shim, the `cli.json` mirror, 9a/9b skipped) stands. Added and reviewed since: section 0 V2 mode
  (`checkers/v2-config-check.py`: read-only derive dry-run check of the V2 config root, completion marker required, unparseable change lines
  fail); sections 2/2b via `checkers/v2-plugin-resolve.py` (V2 npm cache `npm/<scope>/<name>@<range>/<epoch>/`, newest epoch only, `~`/`^`
  ranges, entry file resolved like Node); 2c skipped; section 6 via `checkers/v2-sandbox-plugins-check.py` (the 19 hand-installed files
  from `secure-launcher-v2.conf`, plus unlisted loadable files); 9b via `checkers/v2-github-mcp-check.py` (scoping from the V2 config,
  liveness from `GET /api/mcp`); probes run with V2's XDG roots and overlay HOME; the shim derives the V1 `tools` map from permission
  rules, maps `subagent` to `task` and carries the variant; section 10 parsers accept V2's tool-part shape. The retired auto-update
  reference is not needed on V2 (the V1 recovery is not run there). **Outstanding:** the `run --format json` tool-event shape is unobserved
  (no provider reachable in the probe), so section 10 on V2 is unproven; it fails loudly (`ODD_V2_STREAM_UNRECOGNISED`) rather than passing
  blind. Prove it with one `--behavioral` run on V2.
- **Prerequisites:** Q41, Q42, Q43; Q04 and Q26 strongly preferred.
- **Description.** Select the mode by the `opencode --version` major.
  - Runtime probes `:4437` (`agent list`), `:4518` (`debug agent`) and `:4650`/`:4657`/`:4696`
    (`run`) are adapted per Q41.
  - JS helpers `:1872-1955` parse the V2 permission arrays (renamed actions).
  - `check_plugin_loads` (`:200-262`) also asserts a V2 `id` + `setup`.
  - `tui.json` recovery (`:114-125`, `:577-724`) gains `cli.json`.
  - `:2847` "OpenCode V2 native review remains unavailable and fails closed" and the `:2841` v8
    relay text are replaced by the v4 V2 relay declaration check.
  - The auto-update pins (`:150`, `:3213-3236`) and rate-limit-fallback checks (`:131-146`,
    `:2399`, `:2427-2430`) follow Q43.
  - Re-pin the digest.

### Q46. OpenCode V2 change set and runbook (non-destructive, reversible)
- **Status:** DONE at source (2026-10-31). The V2 config source is written: `scripts/derive-v2-config.py` derives the V2 config
  root from `global-config/` (plugin list to `plugins` with `~x.y.z` ranges, the rate-limit fork as a directory entry under
  `vendor/`, auto-update and `opencode-usage-total` dropped, file references resolved, the repo's dual-mode plugins and
  prompts/skills copied, permissions left as V1 and checked for explicit rules). Dry-run by default; `--target ... --apply`
  backs up differing files and never deletes; V1 roots refused. Verified on isolated V2 2.2.2 (99 agents, 7 plugins loaded).
  Decided 2026-10-29: `opencode-usage-total` is retired on V2; the 3 live-only prompts now live in
  `global-config/prompts/`; the vision bridge ships in `global-config/mcp/vision-bridge/` and runs from the V2 root with
  V2-owned credential and log paths (`VISION_BRIDGE_AUTH_FILE`, `VISION_BRIDGE_LEG_LOG` in the MCP `environment`; verified:
  it connects on isolated V2 2.2.2 and the `environment` key reaches the process). V2 needs its own OpenAI login for the
  bridge (its token comes from the V2 data root, not the V1 `auth.json`). The V1 config still points at the live
  `~/.config/opencode/mcp/vision-bridge` copy, which is unchanged.
  **Update 2026-10-30:** the change set and runbook wrapper are written. `changesets/opencode-v2-units` carries the only
  authorable content outside git (the V2 server unit, its GitHub-token drop-in and the `opencode-perm-v2` unit; the V2 config
  root stays derived, per the v4 rule "do not invent a set"). `scripts/opencode-v2-preflight.py` is the read-only readiness
  report and `docs/upgrades/opencode-v2-cutover.md` is the runbook. `host_review_start: allow` on gentle-orchestrator is
  intended (owner, 2026-10-30) and no longer warned about. The 2.2.0 pin was superseded: V2 runs 2.2.5
  with AFT 0.62.0 plus the `scripts/patch-aft-v2-schema.py` backport of cortexkit/aft#1144.
  Still open: the section-10 paid proof (Q44) and the manual gates; live state and open items are in
  `HANDOFF.md`. The operating guide is `docs/upgrades/opencode-v2-operations.md`.
- **Prerequisites:** Q36 tool (reuse it with an `upgrade/opencode-v2/` profile); Q40-Q45.
- **Description.** The same declarative operations, `expect_before`, write-ahead journal and
  drift-preserving revert as Q36.
- **Runbook:**
  1. Preflight: Q40 blockers cleared, `~/ai-workspace/OPENCODE-V2-PLUGIN-TASKS.md` items done or retired, verifier passing on V1.
  2. Back up the live config.
  3. Install V2 beside V1.
  4. Apply the change set (dual-mode plugins, config ops).
  5. First V2 start (journal the `cli.json` migration).
  6. Verifier in V2 mode.
  7. OpenChamber check (plugin loaded status), then `--behavioral` and dispatch checks.
- **Rollback:**
  - V2 never rewrites `opencode.json`, and the plugins are dual-mode, so V1 stays runnable.
  - Revert the journal (drift preserved).
  - Switch back to the V1 binary.
  - `cli.json` is left in place (V1 ignores it).

### Q125. Tier 2 state, handover and tracker-drift check (Track A; extends Q110)
- **Status:** DONE 2026-11-18 (owner commit `e179da9`, native review APPROVED `review-3125da29fdfa9ca0`, advisories parked in ROUTER-LOG). D40 direct route: `scripts/tracker_drift.py`, `tests/test_tracker_drift.py` (8/8 green; Codex FLAWS_FOUND F1 lettered `--ignore` fixed test-first). Run `python3 scripts/tracker_drift.py --ignore Q102` at each unit boundary; exit 1 lists STALE or MISSING items. It accepts any non-waiting status (PARTIAL, IN PROGRESS), not only DONE. Was: PLANNED. **Prerequisites:** none. **Source:** owner, 2026-11-08 ("the tracker must be kept up to date").
- **Description:** A tracker-drift check Tier 2 runs at each unit boundary: every merged unit's Q-item has a DONE status, every commit routed under a Q-number is reflected in `docs/TODO.md`. Q110 covers Engram state and HANDOFF regeneration; this item is the TODO.md half.

### Q106. A new sandbox tool must bring its permissions into this repo's config
- **Status:** DONE (2026-11-07; `workflow_optimisation` `2a1dc36`, `0b67b5e`, merged to `main` as `16f26f4`; Codex PASS on recheck).
- **Prerequisites:** none. Companion of the D33 permission rules (host_git_branch, host_git_head).
- **Source:** owner, 2026-11-07.
- **Description:** Adding a tool in `agent-sandbox-integration` (a broker op plus its plugin tool spec
  and permission fragments) does not add the matching permission entries to
  `global-config/opencode.json` here, so a landed tool is invisible or denied for the roles that need it
  (`host_git_branch` and `host_git_head` both landed without the per-role grants). Make the gap fail
  loudly: a check that compares the sandbox repo's tool surface (`broker/tests/fixtures/sandbox-tools-surface.json`
  and the permission fragments) with the per-agent `tools` and `permission` entries in
  `global-config/opencode.json`, and fails the verifier when a sandbox tool has no decision (allow, ask
  or deny) for each role in its role-policy matrix. Prefer generating the entries from the fixture to
  hand-copying them. Land `host_git_branch` ask/deny and `host_git_head` allow for `pm-odd` and
  `pm-systematic` as the first use, together with the orchestrator grep change (same file).
  Also in this unit (owner, 2026-11-07): `host_review_acknowledge_approved` is `ask` for
  `gentle-orchestrator`, `pm-odd` and `pm-systematic` (`global-config/opencode.json` agent permission
  entries) and stalls an approved review for no benefit: acknowledgement only burns authority the
  provider already issued for the exact lineage, and consent was given earlier. Set it to `allow` for
  those three; keep the global default `deny` for every other agent. Update `WORKFLOW.md`, the pinning
  tests and the verifier checker in the same commit.

### Q109. Fix the PM-only contradiction in `workflow-odd-secure` (quick follow-up)
- **Status:** DONE (2026-11-07; `4e55464`, merged to `main` as `16f26f4`).
- **Source:** native review R3-001 of the PM-only unit, owner, 2026-11-07.
- **Description:** `global-config/skills/workflow-odd-secure/SKILL.md:18` now says the orchestrator
  never dispatches `odd-apply` or `gentle-ai-worker` (PM-only), while the unchanged bullet that follows
  still tells the orchestrator to dispatch `odd-apply` as the ODD implementation writer. Reword that
  bullet so an ODD unit's writer is dispatched by the PM, then keep the three places that state the
  specialist policy in agreement (`ROUTE_STAGES`, `opencode.json` task permissions, the skills). Small
  change; the other five advisory findings (R4-001, R4-002, R3-002, R3-003, R3-004) are optional hardening
  in `systematic-routing-guard.ts` and `check-runtime-agents.cjs` and may ride along.

### Q128. `pm-handoff.md` must be findable from any repo (owner, 2026-11-08)
- **Status:** DONE AND DEPLOYED (2026-11-09). Merged to `main` (`e97d397`, ten owner-committed protected paths); owner ran `derive --apply` and restarted the V2 service. Codex review FLAWS_FOUND (F1 tracker attribution of `tests/test_pm_git_head_grants.py`, F2 unterminated frontmatter accepted by `check-prompt-references.py`, stale Q116 line) fixed in the branch; no security blocker. **Unverified:** native skill discovery by name from a second registered repo; the broker's actual read-only/registration enforcement for `host_git_head`; exact SHA-256 values (the manifest check reports current). **Prerequisites:** none; overlaps the Q102 `host_git_head` item C6. **Source:** owner; evidence: `pm-odd` read `docs/specs/pm-handoff.md` in the worktree and got "file not found".
- **Description:** Give `pm-odd`, `pm-systematic` and the orchestrator prompts the absolute path of `docs/specs/pm-handoff.md`, or ship it as a global skill (preferred; C6). Add a verifier check that the referenced path or skill resolves from a repo other than this one. The same test applies to every handover and skill the prompts name.
- **Delivery:** The `pm-handoff` global skill and its verifier/prompt integration landed in commits `5f618c0`, `b48d9a7`, `cf17e4f` and `fb0c055`. Owner action: run `derive --apply` to install it in the V2 root.

### Q114. Free sandbox workers when their work ends; size the worker cap from measured use

- **Reconciled 28/11/26 (git-checked):** DONE: `5b898a5` merged at `b2d904e`; follow-up `b7e2b48` on sandbox master.
- **Status:** MERGED TO `master` WITHOUT NATIVE REVIEW (2026-11-08). Codex rechecks: F1-F5 and the allocation-leak P2 CLOSED; accepted residual (owner, YAGNI): rollback-write double fault at `broker/src/service.ts:916-926`. Committed as `5b898a5` (size exception: about 5,000 lines, one lifecycle change), merged at `b2d904e`; broker and `secure-opencode-v2.service` restarted 16:34; `tool-specs-sandbox.ts` installed in the V2 root. Native review is not possible: the candidate exceeds the review size budget (`lens_context_budget_exceeded`), owner confirmed 2026-11-08. Open: the approval-binding race (separate), seven follow-ups recorded in `odd/tasks/worker-release-gaps.md`.
- **Follow-ups (2026-11-08):** `fix/q114-followups` (tests and comments only, 3 paths, +125/-16) landed as an installed result, uncommitted; two defensive-branch fault tests, the reaper test retitle and reaper.ts header comments done. DECLINED, needs the Planner: the explicit pressure-deadline parameter (changes an exported function's signature, needs a per-record monotonic check, changes what the scan may do once exhausted: a contract change). Correction to the original follow-up: `sweepIdle` filters an already-held claim before its guarded-release path, so `release_skipped_busy` is emitted by the later guard/revalidation sites, not the claim-held site. **Landed 2026-11-09:** committed `5e67606` and merged to sandbox `master` at `b7e2b48`. Codex bounded review: `reaper.ts` comment-only (zero changed non-comment lines), no guard weakened; one test-evidence flaw (T12a below) fixed. **T12a:** `broker/tests/lifecycle-claim.test.ts:592` was vacuous because `releasedSession` already removed `worker-s1` via `prepareResult`; the test now snapshots the removal count before the failing `ensureWorker` and asserts exactly one additional `worker-s1` removal, proven non-vacuous by a suppression probe (expected 1, received 0). Focused run 59 pass, 0 fail; full broker suite 2005 pass, 2 fail (the same two existing v2-launch profile-drift failures).
- **Evidence (broker journal, 2026-11-07 15:00-17:46, `maxWorkers: 4`):** three `ensureWorker` calls failed with
  `queued ... timed out after 600000ms` (17:29, 17:39, 17:41); two others waited 576 s and 77 s. Each wait ended
  only when the reaper logged `reaped_result_ready`. `sweepIdle` releases a `RESULT_READY` worker only after
  `reapIdleMs` (default 3,600,000 ms, `broker/src/config.ts:510`), although the result is already host-side
  (`reaper.ts` comment). With `sandbox_apply` unused, a finished worker holds a slot for up to an hour.
  `d65518b` already releases workers on terminal states, so this is a different path: not yet confirmed which
  states held the slots; the first step is to log it.
- **Resources (sampled 17:45):** 16 cores, load 1.4; 29 GiB RAM with 6.5 GiB available (23 GiB used, of which the
  CPU llama-server is 2 GiB and the OpenCode 2 server 0.9 GiB). Live sandbox VMs were 139-458 MiB each, so four
  workers are about 0.6-1.8 GiB idle. Memory and CPU do not bind the cap at idle; per-worker PEAK under test
  runners is unmeasured.
- **Description:**
  - Release the worker as soon as the result is host-side (`RESULT_READY`), keeping the state so
    apply/preview/retain/discard still work; do not wait for `reapIdleMs`. Same for a result that is committed
    through `host_git_commit`.
  - Pressure-aware sweep: when the pool queue is non-empty, release idle `RESULT_READY` and idle clean
    `SANDBOX_ACTIVE` workers at once, never one with unexported edits.
  - Log pool occupancy (held by session, state, age, queue depth) on every wait and timeout, so the cause of a
    wait is visible.
  - Measure per-worker peak CPU and memory during real runs (bun test, builds), then set `maxWorkers`: it is a
    function of free RAM at peak, cores, and how many PM sessions run in parallel (Q111), not a constant.
  - Do NOT shorten `BROKER_REAP_IDLE_MS` as a stopgap: it also closes idle `SANDBOX_ACTIVE` sessions as
    `FAILED_CLOSED`.
  - Workers that queue for 600 s should surface a clear `blocked` report to the delegating Tier 2 (Q111).

### Q115. V2-mode verifier reads V1 paths and the main checkout
- **Status:** DONE (2026-11-08). Merged and pushed (`main` at 33c47ed, S17 manifest patch at 45ab55d). Live V2 `--behavioral` proof: exit 3 `VERIFICATION_INCOMPLETE` with exactly one named skip (`SECTION_9_RUNTIME_AGENT_CHECKER_NOT_RUN`); 9b github_ro, 10 fan-out and 10a ODD read-only probes passed. Invocation that works: `env PATH=<dir with opencode -> the real V2 binary opencode.exe>:$PATH WORKFLOW_VERIFY_WORKSPACE=<current main checkout> bash verify-workflow.sh --behavioral` (the `opencode2` wrapper breaks under the probe's overlay HOME; the default `WORKSPACE` is the main checkout, which was on a stale branch). Deployment steps needed first: `derive-v2-config.py --apply` (health plugin) and `install-user-files-v2 --apply` (tool-specs-sandbox.ts after Q114), each followed by an owner restart. Open: Q130 (runtime-agent sweep), and the eight review advisories (R4-001, R3-003, R4-002, R3-004 and four more).
- **Evidence:** with V2 first on `PATH` the verifier still resolves several inputs from V1 or fixed paths:
  - `WORKSPACE` is fixed to `~/ai-workspace/workflow_optimisation` (`verify/10-env.sh:33`), the main checkout, which can be
    on any branch. On `chore/coordinator-selection` it reported five failures from pre-merge source (old health-plugin
    pin, no `host_git_*` decisions, grep drift, derive refusal). `WORKFLOW_VERIFY_WORKSPACE=<worktree>` cleared them.
  - `AGENTS_FILE` comes from `OPENCODE_CONFIG_DIR`, default `~/.config/opencode` (`verify/10-env.sh:34,44`), so
    `AGENTS_BOUNDED_BLOCK_DRIFT` compares the V1 copy with source even in V2 mode. The V2 root copy is byte-identical.
  - Section 9 runtime-agent checks assume V1 shapes. Pointing the V1 variable at the derived V2 root produced about 20
    failures (grep deny by design, `plugins` not `plugin`, generated Astra aliases), so there is no supported way to
    run section 9 against V2 today. The one failure seen under the supported invocation was not diagnosed.
  - `GITHUB_RO` needed a retry (attempt 1 of 3 failed, then connected).
- **Description:** in V2 mode derive the active config dir, AGENTS path and workspace from `V2_CONFIG_ROOT` and the
  script's own checkout; make section 9 V2-aware or skip it with an explicit reason; keep positive controls so a V1-only
  pass cannot hide a V2 gap. Document the V2 invocation next to the cutover verify step.

### Q116. Do V2 sessions have the work-unit-commits and chained-pr skills?

- **Reconciled 28/11/26 (git-checked):** DONE (deployed 2026-11-09).
- **Status:** DEPLOYED (2026-11-09). `derive --apply` wrote `skills/work-unit-commits`, `skills/chained-pr` and `skills/pm-handoff` into the V2 root; derivation now fails closed when a required skill is absent. Runtime-by-name probe from a V2 session still to be observed. **Source:** owner V2 deploy run, 2026-11-07.
- **Evidence:** `GENTLE_AI_V4_ODD_SKILL_MISSING` fires for `work-unit-commits` and `chained-pr` when the skills path is
  the V2 root. They exist in `~/.config/opencode/skills` (V1, gentle-ai-managed) and not in `global-config/skills`,
  so `derive` never copies them; the derived `opencode.json` has no skills entry. Unknown whether V2 finds them on
  another skill root.
- **Description:** probe the V2 runtime for both skills by name. If absent, decide the delivery path (derive copies
  them, or a V2 skill root), and point the verifier check at the V2 location. Impact if absent: V2 ODD sessions lose
  the work-unit commit and chained-PR discipline.
- **Delivery:** `derive-v2-config.py` carries `work-unit-commits` and `chained-pr` from the live V1 root (the repo cannot read or re-author their bytes) and fails derivation when either is absent from both that root and `global-config/skills`, and V2 mode of the verifier now checks `$V2_CONFIG_ROOT/skills` instead of the V1 root.

### Q153. Plan and gate documents commit to a side ref, not the working branch
- **Status:** DONE 2026-11-16. Owner commits `435c9a6d` (feat) and `edf29437` (untrack `odd/tasks`, `odd/mini`); sandbox `master` untrack `3a7baf09`, then merge `cea9a19e`; broker restarted. Gate 2 PASS once on the cumulative candidate (sha256:3a2be8d5), spec-post SPEC-FAITHFUL, Codex APPROVED (msg_78542c016255); 2235 broker tests pass. Merge note: untrack on master first, or the merge deletes the plan files from the working tree. Parked: T4 test gaps, spec-post edges, stale S17 ask-text at `opencode/plugins/lib/tool-specs-host-ops.ts:250-258`.
- **Problem:** `commitPlanDocRevision` (`broker/src/service.ts:6455`, callers at :6655, :6879, :6973, :7225, :7602) commits every plan revision, gate verdict, tick and archive as a `docs(odd): …` commit on the working branch. Nothing consumes those commits (a commit failure is non-fatal by contract), but they land inside native-review ranges: lineages `review-cb5e25b0110907b5`, `review-79796d0b6a887f71` and `review-7fe2066b0125af63` froze to `recover`-only (scope_changed), and every code review range carries tracker noise.
- **Done means:** plan and gate document revisions are recorded on a side ref (e.g. `refs/odd/<branch>`) via git plumbing, never moving HEAD, the index or the working tree; the durable file write is unchanged; the archive transaction keeps its guarantees; tests with a positive control (side ref advances, HEAD unchanged) and a negative control; `WORKFLOW.md`/PM handoff text that says metadata is committed on the branch is updated in the workflow repo. Risk medium (gate audit trail); Codex before commit.

### Q181. D41 threat model + YAGNI in every system prompt and route step

- **Reconciled 28/11/26 (git-checked):** DONE: deployed 28/11/26 (`eecb071`).

Owner standing rule 27/11/26 (D41, `docs/PLAN.md`). Already in force for Tier 2/Tier 4 (`roles/`). This
item carries it into the OpenCode side: `global-config/AGENTS.md`, `WORKFLOW.md`, the `workflow-*` route
skills (plan stage must emit a `Threat model:` line; unclear level = ask the owner before iterating),
the gentle-orchestrator/pm prompts, and the Codex brief template (`roles/codex-commands.md`). Threat
model for this item: instructions only, no guard change; risk LOW. Prerequisite: none. Deploy via
derive --apply and owner restart.

Status 28/11/26: direct route (D40), branch `docs/q181-d41-threat-model` in
`~/ai-workspace/worktrees/workflow_optimisation/q181-d41` from main 97578a8, owner-committed eecb071, merged to main
(ff), V2 derive applied and service restarted 28/11 00:06; dry run shows no drift. DONE. Codex diff msg_580f5cbea159 (1 P1, 3 P2) fixed; recheck msg_af277623ff74 one P2 test gap fixed by
Tier 2. Host: 1215 OK (skipped 1), routing-guard 123 pass, manifest ok. Codex template
(`roles/codex-commands.md`) and Tier 2 steps (`roles/tier-2.md`) updated in the tracker. Then deploy +
owner restart.

### Q180. Lean-route verifier: `gentle-ai-verify-lean` on GLM 5.3 Flash with `explore` access

- **Reconciled 28/11/26 (git-checked):** DONE: deployed 28/11/26 (`2862c3b`).

Status 28/11/26: built on the lean flow in `~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean`
(`feat/q180-verify-lean` from eecb071), option B (owner: no guard exemption; F1 showed the generic block cannot
fire in the verifier's fresh child session). Codex diff recheck msg_85a389afc002 APPROVE. DEPLOYED 28/11/26: owner committed `2862c3b`, ff-merged to main, derive applied (dry run clean), service restarted 06:00; runtime lists the seat as a subagent on opencode-go/glm-5.3-flash. First real dispatch
happens on the next lean unit.

Owner decision 27/11/26: the lean flow (master plans, one same-model writer, Codex plan and diff review) is
planned to replace the multistep pipeline. During the trial, add a NEW subagent instead of repointing
`gentle-ai-verify` (GPT, kept for the full pipeline), so switching back stays easy. Model: GLM 5.3 Flash
(owner: cheaper and better than Qwen 3.7 Plus for verification).

- Agent `gentle-ai-verify-lean`, `opencode-go/glm-5.3-flash`: `sandbox_bash` and the read-only sandbox tools; no
  edit, write, apply or finish; task tool on with `explore` the only allowed subagent; `gentle-orchestrator` may
  dispatch it.
- Instructions: run the full suite, manifest check and numstat against the unit cap; mutate each fix and confirm
  its new test fails; diff against the base for removed protections (B3c's writer dropped `O_NONBLOCK`); call
  `explore` whenever a check needs detailed code reading.
- Guard: `shouldBlockGeneric` (`systematic-routing-guard.ts:736-755`) blocks `explore` whose task text classifies
  as research/review when the inherited workflow has such specialists. Exempt `explore` dispatched by
  `gentle-ai-verify-lean`, with tests (a positive control that the block still fires for other callers).
- The three places that must agree: guard `ROUTE_STAGES`/generic block, `opencode.json` task permissions, the
  `workflow-*` route skills.
- Risk: permissions and guard, so Codex reviews with SECURITY. Deploy by V2 `derive --apply`; restart is the owner's.
- Follow-on (not this item): replacing the pipeline (orchestrator to writer directly, no `pm-odd` hop, guard
  `:1158` writing-specialist block, `ROUTE_STAGES`, tests, `WORKFLOW.md`, `roles/`) after the trial.

### Q177. Owner-button review start always refused: provider base TREE resolved as a commit
- **Status:** DONE (2026-11-22): committed `966d82ae`, merged `4111943c`, broker restarted 21:44:57; Codex r1 APPROVE (`c9ec01a`); native review APPROVED `review-111803799c13cba6` (3 informational R4 findings parked: burn on transient git failure, ref/commit in tree field now refused, unestablished-tree burn untested). Live start bound the base tree; that start was funded by a Q162 record, so the owner-button prompt is still unproven live. Was: DISPATCHED (owner approved; runs before Q176). Master `term_b5fe7739`, worktree `sandboxctl-exit`, branch `fix/q177-base-tree-binding` from sandbox `master` `dea55ac`. Spec: worktree `odd/tasks/q177-base-tree-binding.md`.
- **Evidence:** after the Q173 deploy every `host_review_start` without a Q162 pre-approval fails `CONSENT_START_REFUSED: the provider-negotiated candidate does not bind the approved base commit`. `negotiateStartCandidate` (`broker/src/sdd-service.ts` ~1093) runs `rev-parse <field3>^{commit}`, but field 3 of the real provider target evidence is the base tree (`1d217be` = `607f736c^{tree}`, verified with `gentle-ai review status`). Q173 unit tests used a fake provider with a commit/ref in field 3; the gated real-host test never ran.
- **Done means:** broker compares field 3 to its own `<baseCommit>^{tree}` exactly; real-shape fake tokens; RED test on `dea55ac`; refusals for wrong tree, commit-in-tree-field, ref-in-tree-field. ~150 lines.
- **Route:** S17 broker, OpenCode master, Codex Tier 4 with SECURITY, owner commit, native review, merge, broker restart. Risk high.

### Q173. An agent can answer a native-review consent envelope "granted" itself and burn the authority
- **Status:** DONE (2026-11-22): slices A `6a6ca90`, B `b8ce16b`, C `e31ee27` merged `dea55ac`, V2 plugins installed, broker restarted; live start bug fixed by Q177 (`4111943c`). Owner-button prompt not yet seen live. Was: DISPATCHED (2026-11-21, after Q167 merged `704078b`): Codex D1 spec in worktree `sandboxctl-exit`, branch `fix/q173-agent-consent-grant` from sandbox `master` `704078b`. Was: QUEUED (2026-11-21, owner via workflow Tier 2 session: "made impossible, not only discouraged"). Priority high: hit in production. Queued behind Q167 (same consent path, same worktree); do not run in parallel with it.
- **Evidence:** workflow Q120 U4b native review, worktree `~/ai-workspace/worktrees/workflow_optimisation/q120-u4b-docs`, master `term_67b4a130`, dispatch `ctx_8ab32d529344`, commit `2ae8f58` (base `c9d43a5`, committed-only, untracked exclude), lineage `review-895adb94a2b1cefd`, worker_done `msg_5eca56190d15` (run `run_cb3f751922b7`, seq 755). The master answered the provider's `consent_required` envelope "granted" itself, reading Tier 2's "the review is still required" as consent, then ran the provider acknowledgement. Intended path for comparison: Q172 (seq 748/749), where the owner answered in the master's terminal. The owner accepted that one review; it is not to be re-run. Workflow side added an instruction-only line (tracker `543b596`, `roles/tier-2.md` step 9); enforcement is the gap.
- **Owner rule:** consent comes only from (a) an owner pre-approval that covers the exact candidate (the Q162 day-scoped consent record, broker-resolved), or (b) the owner's own answer to the consent prompt. Neither a Tier 2 brief nor the agent may stand in for it.
- **Done means (YAGNI):** an agent-originated grant (no matching owner pre-approval and no owner-originated answer) is refused by the broker with a typed error before any provider grant/acknowledge transition, and the agent can only report it; the owner-answer path and the Q162 pre-approval path still work; tests cover agent self-grant refused, owner pre-approval accepted, owner answer accepted. Open design question for the D1 spec: how the broker can tell an owner terminal answer from an agent-supplied `consent: granted` argument (e.g. the existing host-tool approval ask as the only grant channel, or a broker-held owner token), without trusting any agent-supplied value.
- **Route:** consent / broker trust boundary (S17, excluded from D40): Codex D1 spec, OpenCode master, Codex Tier 4 with SECURITY, owner commit, native review, merge, install-user-files-v2 if plugin paths change, broker restart. Risk high.

### Q172. A review start naming no base accepts the provider's chosen base
- **Status:** DONE (2026-11-21): merged `096549b3`, native review APPROVED `review-a5fbd9d692cf4e6c`, V2 plugins installed, broker restarted. Was: DISPATCHED (2026-11-20, sandbox Tier 2). Priority high: hit in production. Codex D1 spec `ctx_3c0db0921f07` done (`docs/specs/q172-review-start-base.md`: refuse a missing baseRef, required in the start schema); owner commit `f8284c3a` (one commit, size exception; Codex r2 MEDIUM real-parser evidence ruled a residual), native review running; implementation `ctx_81b4b269af61` at Gate 2 (13 paths +267/-37, 2506 pass), Codex Tier 4 `ctx_46affa02e6ff`; first attempt `ctx_822057c850ce` failed (spec unreadable) on master `term_b5fe7739` in worktree `sandboxctl-exit`, branch `fix/q172-review-start-base` from sandbox `master` `607f736c`.
- **Evidence:** Q168 Codex residual (a start naming no base still accepts the provider's base). Production hit 20/11, workflow repo Q120 U1 native review (master `term_3111920b`, worktree `q120-usage-ledger`, commit `bd632cb`, intended base `cd0f84d`): `host_review_start` without an explicit base let the provider pick `5407570b`, giving a 62-file / 7643-line consent envelope; an earlier start used `05d69c91`. The master discarded it and re-ran with `baseRef=cd0f84d` (APPROVED, lineage `review-606995c3f0229684`). Report: msg 724 on run `run_cb3f751922b7`. Which commit `5407570b` is was not git-verified.
- **Done means (YAGNI):** a review start without an explicit base is refused (or bound to the session's recorded base) before any consent envelope is built, with a typed error naming the missing base; an explicit base keeps today's Q168 mismatch check; tests cover omitted, matching and mismatching bases.
- **Route:** broker review start (S17): Codex D1 spec for the exact rule, OpenCode master, Codex Tier 4 with SECURITY, owner commit, native review, merge, broker restart. Risk medium.

### Q171. host_orca_report `ask` times out after 60 s, so masters retry and consent questions duplicate
- **Status:** DONE (2026-11-21): slices A `370f79a8` + B `f5bdb7f5`, both native-review APPROVED, merged `607f736c`; V2 plugins installed 21/11. Live re-check of awaiting_reply pending on the next consent ask. Was: DISPATCHED (2026-11-20, owner: "fixing the host orca report ... issues"). Codex spec first (D1), then the sandbox master in worktree `v2-launch-baseline`, branch `fix/q171-orca-ask-timeout` made by Tier 2 from sandbox `master` `6ad0009`.
- **Evidence:** 2026-11-20 native reviews: the Q164 master's ask timed out three times (msg 682) and duplicated the consent question (679, 680, 681); Q168/Q160/Q166 masters likewise fell back to the terminal. The questions DID land in the inbox; only the blocking wait expired. `broker/src/orca.ts:40` fixes `ORCA_ASK_TIMEOUT_MS = 60_000`; Tier 2 reads the inbox through a coordinator on a minutes-scale loop, and `orca reply` to masters is unreliable (memory note).
- **Done means (YAGNI):** a timed-out ask is reported to the caller as "delivered, no reply yet" (typed, not an error), so the master does not re-send it and waits for the answer in its terminal; or the wait fits how Tier 2 actually answers. Codex chooses with evidence. One question per ask, no duplicates. RED test first.
- **Route:** broker host tool (a contract masters consume): Codex spec, OpenCode route (sandbox master, one PM), Codex Tier 4 with SECURITY, owner commit, native review, merge, broker restart. Risk medium.

### Q170. host_review_start schema omits `targetEvidence`, so the provider's granted invocation is refused
- **Status:** DONE (2026-11-21): `dcf4cad`, native review APPROVED, merged `5669738b`; V2 plugins installed 21/11. Was: DISPATCHED (2026-11-20, owner). Sandbox master in worktree `sandboxctl-exit`, branch `fix/q170-review-start-target-evidence` made by Tier 2 from sandbox `master` `6ad0009`.
- **Evidence:** Q160 native review (msg 688): `host_review_start` failed `invalid_request` because its args omit `targetEvidence`; the master forwarded it as an extra property to proceed. `opencode/plugins/lib/tool-specs-review-capture.ts:44-70` has `target` but no `targetEvidence`; the broker already maps it (`broker/src/sdd-runtime.ts:1261` `--target-evidence`). The provider's `next_transition` and consent envelopes always carry `--target-evidence`.
- **Done means (YAGNI):** `host_review_start` accepts `targetEvidence` with the same token validation as `target`, in every plugin copy that defines the tool (V1 and V2); the description names it; a test proves the provider's granted argument set passes the schema and reaches the broker unchanged, and that an invalid token is refused. No other schema change.
- **Route:** plugin tool contract: OpenCode route (sandbox master, one PM), Codex Tier 4 with SECURITY, owner commit, native review, merge, broker restart and V2 derive. Risk medium.

### Q169. Review consent store refuses D36 worktree project ids, blocking native review from feature worktrees
- **Status:** DONE (2026-11-20): `816dc38` on sandbox `master` (Codex Tier 4 PASS msg 678); broker restarted 12:55 GMT. Unblocked the native reviews of Q160/Q164/Q166/Q168. Was: DISPATCHED (2026-11-20, owner: "Yes"; owner D40 approval for this change, Claude Code Opus implementer, normal usage conditions). Worktree `q169-consent-worktree-id`, branch `fix/q169-consent-worktree-project-id` made by Tier 2 from sandbox `master` `0be992d`.
- **Evidence:** Q164 native review (msg 677): `host_review_start` refused twice with `invalid projectID: must match /^[a-z][a-z0-9._-]{0,63}$/, got "worktrees~agent-sandbox-integration~reaper-churn"`. `broker/src/review-consent.ts:610` `consentPath` calls `assertProjectID` (`validation.ts:34`), but D36 worktrees resolve to virtual ids `<rootID>~<project>~<name>` (`validation.ts:1453` `WORKTREE_ID_SEP`, `findProject`). `review-clone.ts:12` already accepts the `~` form. Blocks native review of Q164, Q160, Q166, Q168. Why Q162 C1-C3 reviews in the same worktree passed is unexplained.
- **Done means (YAGNI):** consent record/read/consume accept a valid worktree virtual id (each segment validated, no `.`/`..`, no path separators) and store it under a collision-free safe filename; plain project ids keep their current path (no migration); every other invalid id still refuses. RED test with the worktree id first; positive controls for traversal and malformed ids.
- **Route:** consent / security guard: owner D40 approval (Claude Code Opus implements), Codex Tier 4 with SECURITY, owner commit, merge, one broker restart, then the four native reviews. Risk high.

### Q168. Q162 pinned review start accepts a provider-negotiated base other than the caller's
- **Status:** DONE (2026-11-20): `5fc0a907`, native review APPROVED (`review-aec0ce7d6f206994`); merged `6ad0009`, broker restarted 14:23 GMT. Parked: WARNING R4-base-resolve-cause-discard (`sdd-runtime.ts:1017-1019`), SUGGESTION `:1026`. Was: DISPATCHED (2026-11-20, owner: "Yes send r3 001 fi, to implement") to a Claude Code Opus implementer under the owner D40 override, worktree `sandboxctl-exit`, branch `fix/q168-review-start-baseref-mismatch` made by Tier 2 from sandbox `master` `0be992d`.
- **Evidence:** Q162 commit-2 native review (lineage `review-dac603bbcc012bcd`, WARNING R3-001): `broker/src/sdd-runtime.ts:~1006` `bindPinnedReviewStart` returns the provider's negotiated `--base-ref` from `next_transition.execute.arguments` instead of comparing it with the caller's `baseRef`, so a review can run against a different base while START reports success.
- **Done means (YAGNI):** a negotiated base-ref that differs from the caller's requested base is a typed refusal before START (consent unspent per Q160 semantics); a matching base passes unchanged. RED test first; positive control.
- **Route:** consent / broker trust boundary: owner D40 override (Claude Code implements), Codex Tier 4 with SECURITY, owner commit, native review, merge, broker restart. Risk high.

### Q167. Q162 committed-only consent binds the reviewed tree, not the commit (identical-tree provenance)
- **Status:** DONE (2026-11-21): owner commit `84b82aa` (size exception, 595 lines), Codex Tier 4 APPROVE 0 findings (`docs/specs/q167-codex-tier4-r1.md`), native review `review-69814ad577eede77` 0 blockers, merged `704078b`, broker restarted 12:27 GMT. Parked: resilience WARNING (a transient failure of the post-START HEAD read burns the consent; fail-closed by design) and the A->B->A residual (provider commit-binding contract). Was: DISPATCHED (2026-11-21). D1 spec done (`docs/specs/q167-consent-commit-identity.md`): no sound broker-only fix (gentle-ai 4.5.0/4.6.0 expose trees only). Owner chose option 1: post-START commit check now (`ctx_a0274d7b7478`), A->B->A residual parked on a provider contract. Owner: "Yes go with q167"; Codex D1 spec `ctx_c2bdad35bf35` in worktree `sandboxctl-exit`, branch `fix/q167-consent-commit-identity` from sandbox `master` `096549b3`. Was: QUEUED (2026-11-19, owner: "Yes", accepting Q162 F1 as NARROWED). Residue of Q162 Codex Tier 4 F1 (msg 651, HIGH final-freeze TOCTOU). Codex spec first (D1).
- **Evidence:** the Q162 F1 fix (sandbox result `32a63892`, `broker/src/sdd-runtime.ts` `bindPinnedReviewStart`) passes provider `--target`/`--target-evidence` (`v1:kind:projection:base_tree:candidate_tree:paths_digest`) from `gentle-ai review status --next-transition` and requires `candidate_tree == <pinnedHead>^{tree}`, so a content-changing HEAD move is refused at the provider's own START freeze. No verified provider flag binds the commit object (`review start`, `status`, `inspect-authority` checked 2026-11-19).
- **Impact:** a commit B with a tree identical to the consented commit A but different history (amended message, different parent) can be reviewed and recorded under A's consent. Reviewed content is byte-identical; only provenance is wrong.
- **Done means (YAGNI):** either a provider-side commit-identity binding in gentle-ai START, or a broker check after START that invalidates the review when the frozen authority names a commit other than A; RED test with an identical-tree different-commit move, plus a control.
- **Route:** consent / broker trust boundary, excluded from D40: Codex spec, OpenCode route, Codex Tier 4 with SECURITY. Risk high. Not before Q162 commits.

### Q166. S16 scoped exemption misses non-ASCII untracked names (C-quoted vs raw paths)
- **Status:** DONE (2026-11-20): `bc7aada8`, native review APPROVED with 0 findings (`review-a22ede21f6b91d1f`); merged `93c5ab7`. Parked: Codex A1 (Git listings unchecked for status/timeout/truncation, `service.ts:3241-3259`). Was: QUEUED (2026-11-19, owner: "Yes"). Parked from Q163 Codex Tier 4 FLAWS_FOUND finding 1 (msg_415cc9234631, MEDIUM); Q163 committed without it (fix cycles 2/2 used). Codex spec first (D1).
- **Evidence:** `broker/src/service.ts:3235-3260` compares the snapshot (`git ls-files -s`, non-NUL) and baseline (`git ls-tree`, non-NUL), whose parsers (`broker/src/gitops.ts:261-292`) keep Git C-quoted names, against the new NUL-delimited untracked listing with raw names. Under default `core.quotePath` an unrelated untracked `café.md` never matches its own key, so stageApply still refuses with S16 (AC1 of `docs/specs/q-specs/q163-codex-spec.md`).
- **Impact:** fail closed only (a false refusal, never a write); needs a non-ASCII untracked file name.
- **Done means (YAGNI):** one byte-safe path decoding on both sides of the scoped comparison; real-Git stageApply regression with a non-ASCII scratch name proves success and scratch preservation (RED first); a non-ASCII path inside the delta still refuses (positive control).
- **Route:** broker guard, excluded from D40: OpenCode route (sandbox master), Codex Tier 4 with SECURITY before Gate 2; owner commit, merge, broker restart. Risk high.

### Q165. Orchestrator reports through host_orca_report when a dispatch finishes

- **Reconciled 28/11/26 (git-checked):** DONE: merged to main (`5073070`); deployed by the 28/11/26 derive.
- **Status:** IN PROGRESS (2026-11-18, owner: "Yes"), D40 direct route by Tier 2. Branch `feat/q165-orca-report` from workflow `main` `7dd73ce`, worktree `~/ai-workspace/worktrees/workflow_optimisation/q165-orca-report`.
- **Problem:** the owner sometimes has to remind OpenCode 2 masters (`gentle-orchestrator`) to report back. The tool is granted (`global-config/opencode.json:878` `host_orca_report: allow`), but the assembled orchestrator prompt never mentions it, so the model is never told to use it.
- **Done means:** one bullet in overlay block `user:host-tools-relay` (`global-config/prompts/gentle-orchestrator/overlay.md`): when a turn starts from an Orca dispatch, report only through `host_orca_report` (`ask` for questions, `heartbeat` on long work, `worker_done` exactly once on finish, block or failure, before ending the turn). Normative ledger row 79 (`kept`, destination `overlay:user:host-tools-relay`) and its recount; assembled prompt regenerated; `CURRENT_PROMPT_SHA256` re-pinned; a test pins the sentence and fails when it is removed (RED first). Host suite green. Deploy: owner commits, merges, runs `derive --apply`, restarts `secure-opencode-v2.service`.
- **Route:** D40 direct (prompt wording, no permission, routing or contract change; pin regeneration eligible with a Codex review). Risk: low.

### Q164. Reaped session left SANDBOX_ACTIVE: its result cannot be installed ("no B→C result")
- **Status:** DONE (2026-11-20): `f3bd3c2` (owner size exception), Codex Tier 4 PASS, native review APPROVED with 0 findings (`review-0261208908ac92c9`); merged `b4d8d9a`. Was: DISPATCHED (2026-11-20) to sandbox master `term_83cef80d…` (`ctx_a2da6b940a52`), worktree `reaper-churn`, branch `fix/q164-reaped-result-ready` made by Tier 2 from sandbox `master` `0be992d`; stop at Gate 2 uncommitted. Codex spec `ctx_9e661cbde5d3` delivered (msg 667, `docs/specs/q-specs/q164-codex-spec.md`): hypothesis CONFIRMED (proof-first `removeWorkerVerified` skips the export-only transition). Was: QUEUED (2026-11-18, owner: "Yes").
- **Evidence:** Q162 candidate session `ses_e10c6ecc0ffeIFiycgH0o7hFXA` record has `state: SANDBOX_ACTIVE`, `workerState: DESTROYED`, `reapedAt 2026-11-18T18:36:25Z`, with `resultRef` and `resultBaseline` set. `host_sandbox_result_install` refused twice with "has no B→C result": `resolveResultRefs` (`broker/src/service.ts:4217`) accepts only `RESULT_READY`/`RETAINED`/`APPLIED` (`:4042`). `host_review_materialize` reads the refs directly and worked. The owner had to `git restore` the 5 paths by hand.
- **Cause (hypothesis, unproven by test):** `reaper.ts:660` says the move to `RESULT_READY` happens inside `removeWorkerVerified` when it exports; the idle sweep releases a worker already clean at its exported tip without exporting (`reaper.ts:693-695`), so no transition runs and the record stays `SANDBOX_ACTIVE`. Hits every result left idle until a sweep (frozen candidates).
- **Done means (YAGNI):** a reaper release of a `SANDBOX_ACTIVE` session that holds a `resultRef` leaves it in a readable state (`RESULT_READY`), so install works; a session with no result is unchanged (fail closed). Tests: RED reproduction of the refusal after an idle-sweep release, GREEN after; positive control that the export path still transitions.
- **Route:** broker lifecycle, excluded from D40: OpenCode route (sandbox master), Codex Tier 4 with SECURITY before Gate 2; owner commit, merge, broker restart. Risk high.

### Q163. Staging install guard (S16) misfires on untracked host files

- **Reconciled 28/11/26 (git-checked):** DONE: merged `0be992d8`, broker restarted 2026-11-20; follow-up Q166 `93c5ab7a`.
- **Status:** GATE 2 PASS (2026-11-19, sha256:0873d69b…), Codex Tier 4 FLAWS_FOUND one MEDIUM (non-ASCII names, fail closed), parked as Q166 (owner: "Yes"); awaiting owner commit of the 8 paths and the S16 row in `docs/threat-model.md:37`. Earlier: DISPATCHED (2026-11-18) to sandbox master `term_e38fff07…`, worktree `v2-launch-baseline`, branch `fix/q163-install-guard-untracked` made by Tier 2 from sandbox `master` `44825b18`. D1 correction (2026-11-18, owner: "Each spec should have been written by codex prior to passing to opencode"): master held before Gate 1; Codex spec dispatch `ctx_30a280b4eff3`.
- **Evidence:** `broker/src/service.ts:3114-3139` `hostDivergence` builds the host's current tree with `git add -A` into a temporary index, so every untracked, non-ignored host file (owner scratch such as `AGENTS.md`, `HANDOFF.md`, `ses_*.bundle`) is in `current` but not in the baseline, and `computeDivergence` (`broker/src/gitops.ts:298-312`) reports it; `broker/src/staging-chain.ts:819-820` then refuses the apply with "host project diverged from stage N's baseline (S16)".
- **Done means (YAGNI):** an untracked host path that is absent from the stage baseline and not touched by the stage's B→C delta no longer counts as divergence; a tracked change, or an untracked path the stage would write, still refuses (fail closed). Tests: untracked unrelated file applies; untracked file at a stage-written path refuses; tracked edit refuses (positive controls).
- **Route:** broker guard, excluded from D40: OpenCode route (sandbox master), Codex Tier 4 with SECURITY before Gate 2; owner commit, merge, broker restart. Risk high.

### Q162. Day-scoped review consent for D40 direct commits (no staging chain)

- **Reconciled 28/11/26 (git-checked):** DONE: merged to sandbox master (`0be992d`); residues closed by Q167/Q168.
- **Status:** DISPATCHED (2026-11-18) to sandbox master `term_c363c357…`, worktree `reaper-churn`, branch `feat/q162-direct-commit-consent` made by Tier 2 from sandbox `master` `44825b18`. Owner, verbatim: "Yes". D1 correction (2026-11-18, owner: "Each spec should have been written by codex prior to passing to opencode"): master held before Gate 1; Codex spec dispatch `ctx_470175374098` (delivery failed, Orca runtime_unavailable), re-dispatched `ctx_946cc882aa7c`: spec delivered (msg_eaec63949679, `docs/specs/q-specs/q162-codex-spec.md`; explorer ran on gpt-6-luna) and sent to the master; hold lifted.
- **Problem:** P1e advance consent (`sandboxctl consent-record`, t2; consumed at review start, t3, sandbox `44825b1`) matches the label stored on a staging chain (`broker/src/types.ts:575`, `chainID`). D40 direct-route work lands as a plain branch commit with no chain, so its native review always stops for the typed consent question (first seen on Q159a `4249562`).
- **Done means (YAGNI):** the owner can record day-scoped consent that covers a named host candidate (repository plus commit, or a branch label) and a review start for that exact candidate consumes it, with the same append-only RECORDED/REVOKED/CONSUMED events, owner proof and one-use semantics as P1e; negative tests (wrong commit, other project, revoked, expired day, replay) with positive controls.
- **Route:** consent surface, excluded from D40: OpenCode route (sandbox master), Codex Tier 4 with SECURITY before Gate 2; owner commit, merge, broker restart. Risk high.

### Q161. D40: right-sized implementation route (direct changes by Tier 2 and Codex)

- **Reconciled 28/11/26 (git-checked):** DONE: global rule applied (`~/.claude/rules/delegation.md`); `roles/tier-2.md` carries D40 in the tracker.
- **Status:** D40 ACCEPTED (2026-11-18). Owner on staged fixes (verbatim): "Yes and the master should use the general subagent to do this work directly". Roles (tier-1, 2, 4, 5, codex-commands), spec tier table, OPEN-7, ROUTER-LOG row contract and CLAUDE.md edited; Codex FLAWS_FOUND F1-F4 fixed in cycle 1; committed `35dfb20`; global rule changeset `changesets/claude-delegation-d40` (`ea36559`, dry run clean) awaits owner apply. Spec row D40.
- **Source:** owner, 2026-11-18: very simple changes, or changes made overly complicated by OpenCode 2, can be made by other agents (one per repo) instead of the multi-stage OpenCode 2 flow; Tier 2 fixes errors it finds; Codex fixes its own simple findings; Tier 2 and Codex sessions route to the right level of subagent by available models; must work with staging; rebalances subscription usage (OpenCode 2 runs down faster). Reference case: model seat reassignment (config, fallbacks, tests, doc and brief references). Owner confirmed the "simple" line (verbatim "Yes"): about 100 authored lines (generated digest pins excluded) and no security-surface change.
- **Done means:** D40 accepted; `roles/tier-2.md` (D5 amended: direct route and own-finding fixes), `roles/tier-4.md` (Codex may implement fixes to its own simple findings; Tier 2 checks that diff and test output), `roles/tier-1.md` (daily review: one learning point on the owner's work per active repo, plus one general coding point), a model-to-job routing table for Tier 2 and Codex subagents, the staging rule (a direct change never edits a stage in flight), and a route column or tag in `ROUTER-LOG.md` (D6). Unchanged: tests first, executed verification, Risk line, Tier 4 review for security, permission and contract changes, owner commits protected paths, native review consent, owner deploys and restarts.
- **Opus ladder step 1 (2026-11-18): LOCK with amendments**, accepted by the owner with one carve-out (verbatim "Yes"): (1) size is a ceiling that only disqualifies; selection is by content (mechanical, understood, no contract effect), as Tiny fix (`WORKFLOW.md:118,128,142`); (2) "OpenCode 2 obstructs" relaxes only the size ceiling, and a guard working as designed is not an obstruction; (3) exclusions add contracts others consume and plugin or verifier logic. Carve-out: verifier needle edits and generated digest-pin regeneration stay on the direct route with a mandatory Codex review and a verifier run; (4) pre-code and post-code advice per change (Q157(c)); the direct route names its advice source; (5) native review assess on every direct commit, boundary recorded in the ROUTER-LOG row (`WORKFLOW.md:454-457`); (6) staging, see below; (7) work only in Tier 2's own checkout, never a live master worktree (D35, D36); (8) classify before starting (Risk line, predicted size, exclusion checklist in the ROUTER-LOG row); past the ceiling, move to the OpenCode route, never split to fit (`WORKFLOW.md:461`); (9) review pairing: Tier 2's own change gets a one-shot Codex review; a Codex fix to its own finding is limited to that finding's `file:line`, Tier 2 runs the tests and checks scope, and Codex does not recheck its own fix; (10) seat and fallback changes keep D3, D27, D7 and `WORKFLOW.md:161`, checked by the verifier; no frontier model added to a fallback chain; (11) route logging under `WORKFLOW.md:482` (not D6) with a route tag and `ROUTED:` trailer; direct rows excluded from the prove-out count (`WORKFLOW.md:500`); (12) surfaces also include spec tier table (`multi-tier-orchestration.md:70,74`), `roles/tier-4.md:28`, `CLAUDE.md:14-15`, OPEN-7 and `~/.claude/rules/delegation.md`.
- **Staging (owner, 2026-11-18, verbatim):** "with regards to staged work with a fix from codex/claude in order for the native review to take place the clone for review needs to have the fix applied". Review finding: only the broker creates stages, from sandbox session results (`agent-sandbox-integration/docs/staging/plan.md:100-106,136`), and a host edit while a chain is open blocks its apply (divergence check, `plan.md:139`). Settled (owner, 2026-11-18): reject the stage and rebuild; the master's `general` subagent applies the host-authored patch verbatim (`roles/tier-5.md` step 4), so native review assesses the rebuilt stage clone. A broker op that stages a host commit is not built (YAGNI) unless this route keeps failing.
- **Risk:** normative contract (high).

### Q160. P1e t3: record ownership before the terminal consent outcome (owner parked, 2026-11-18)

- **Reconciled 28/11/26 (git-checked):** DONE: merged to sandbox master (`008a3afe`).

Tier 4 F1 (MEDIUM) on the t3 merge `44825b1` (sandbox repo): `broker/src/sdd-service.ts:628-644` finalizes CONSUMED before `recordEstablishedLineage`, whose owner-file write can throw (`broker/src/advisor-lineages.ts:148-151`). An unreadable owner record or an owner-directory write failure then leaves a spent consent and rejects an already-successful start. Fail-closed; no bypass. Fix: attempt ownership before choosing the terminal consent outcome, record the failure exactly once without undoing the reservation burn, and add an injected ownership-write-failure regression. Parked by the owner under YAGNI; prerequisite: none.

### Q159. Upgrade AFT (@cortexkit/aft-opencode) from the live 0.62.0 to a current release
- **Status:** DONE (2026-11-20): `6b332f1`, Codex Tier 4 PASS, native review APPROVED (`review-d8fee4d9a1323fc5`); merged `008a3af`. Parked: WARNING R4-ownership-before-terminal-halfcommit (`sdd-service.ts:833-860`), SUGGESTION `:840-842`. Was: Q159a DONE 2026-11-18: 0.66.0 picked by an isolated Opus test; V2 pin in `scripts/derive-v2-config.py` `V2_PLUGIN_VERSIONS` (`4249562`, D40 direct, Codex PASS, native review APPROVED), merged `main` `7dd73ce`, deployed and verified (V2 loads `aft-opencode@~0.66.0`; verifier `VERIFICATION_INCOMPLETE`, section 9 only). The V1 shared pin stays 0.62.0. Q159b CLOSED, not needed (2026-11-18): the premise was wrong (CLAIM-RETRACTIONS row 2026-11-18). AFT 0.66.0 falls back to `DEFAULT_DISABLED_TOOLS = ["aft_delete","aft_move"]` when no user config exists (`dist/index.js:19622`, `:31732-31734`), and V2 has none, so both tools are already disabled. V2 would read `$XDG_CONFIG_HOME/cortexkit/aft.jsonc` = `~/.local/share/opencode-v2/config/cortexkit/aft.jsonc` (`start-secure-opencode-v2:101-104`). Parked advisory (YAGNI): an explicit derived pin plus a verifier check; if done, the file arrives only via derive `--apply`, and `github.enabled` is a refused retired key in 0.66 (`github.read`/`github.write` are valid). Owner, verbatim: "Yes" (queue the upgrade; revert the uncommitted 0.63.5 pin on main).
- **Evidence (2026-11-17):** live V2 config pins `@cortexkit/aft-opencode@0.62.0`; an uncommitted, never-deployed edit on main moved it to 0.63.5 (reverted). Releases: 0.63.4 (stricter config: malformed security settings reject the config; `bridge.hang_threshold` retired, `aft doctor --fix` for project config; opt-in bash memory cap, changed-file reports, cache dir, trusted-project `bash.env`), 0.63.5 (fixes 0.63.4 failing to start inside nono/Landlock, issue #1245, and an OpenCode 2 daemon `aft_inspect` re-approval bug, #1258), then 0.64.0, 0.65.0, 0.66.0 (2026-11-17).
- **Done means:** pick the newest release whose notes show no regression for nono/Landlock or OpenCode 2 daemon mode (read 0.64-0.66 notes first); bump the pin in `global-config/opencode.json` with its pinned-version test; our AFT config validates under the stricter rules; derive `--apply`, owner restart of `secure-opencode-v2.service`, V2 verifier passes and AFT loads inside the sandbox (verification must execute). Risk medium (plugin dependency on the sandboxed stack).

### Q158. Broker binds review captures to the calling session's continuation
- **Status:** DONE (merged sandbox `774c3f9` (fix `1f2cfdf`), broker restarted; status corrected 2026-11-18 by the Q125 drift check). Was: DISPATCHED (2026-11-17) to the sandbox master `term_6671f621…`, worktree `v2-launch-baseline`, branch `feat/q158-capture-binding` made by Tier 2 from sandbox `master` `d2696a3`. Blocks Q156.
- **Source:** Q156 Codex CHANGES F1 HIGH (msg_5e1598d90612, 2026-11-17); owner chose broker enforcement before the allow, verbatim: "a".
- **Evidence:** `broker/src/service.ts:231-290` checks the caller's role only; `broker/src/sdd-service.ts:325-440` authenticates `req.sessionID` but does not pass it to `reviewCapture*`; `broker/src/sdd-runtime.ts:884-932, 954-965, 1111-1197` forwards optional lineage, target, expectedRevision, repositoryContext and subject/request hashes unchecked; `broker/src/advisor-relay.ts:5-16` says gentle-ai trusts submitted reviewer content.
- **Done means (YAGNI scope):** the broker records which authenticated session (or its delegated descendant) started or materialized each review lineage, and every `host_review_capture_*` call is refused with a typed error when the caller does not own that lineage, or when lineage or expectedRevision is missing or does not match the broker's record. Negative tests for a cross-session call, a missing token and a stale or swapped revision, each with a positive control. Provenance of actor output beyond ownership is out of scope unless Codex shows it is needed for the allow. Codex Tier 4 with SECURITY before Gate 2; owner commit, merge, broker restart.
- **Fix cycle 1 (2026-11-17):** Codex CHANGES (msg_1bda94116212): F1 HIGH ownership recorded only for external-lens lineages, so internal captures are unbound; F2 MEDIUM delegated descendants always refused. Tier 2 ruling on F2 (fail-closed, YAGNI): the "delegated descendant" clause is dropped, the owning session performs every capture. Resolver failure to propagate as a typed refusal. Accepted residual: gate-to-mutation TOCTOU relies on the provider's expected-revision CAS (not verifiable here). Size 764 lines (341 tests): Codex rules a recorded exception appropriate; owner approves at commit.
- **Landed and regression (2026-11-17):** owner commit `99de386`, merged to sandbox master `12e6244`, broker restarted. Post-commit native review (msg_529052505e1a) found a HIGH regression: `sdd-service.ts:373,416` key the lineage owner store with the raw `resolveProjectID` result, so a linked-worktree id (with the worktree separator) fails `advisor-lineages.ts:26` `PROJECT_ID_RE` and every native review started from a linked worktree fails after the provider has mutated (orphan lineage `review-97912d587822a57d`). Fix: `baseProjectID` at both sites, with a linked-worktree fixture test; dispatched to the Q158 PM. Q156 must not deploy until the fix lands.

### Q157. Planner continuity, evidence delegation and mandatory change-level advice

- **Reconciled 28/11/26 (git-checked):** DONE: merged to main (`3c4a3b4`); deployed by the 28/11/26 derive.
- **Status:** COMMITTED 2026-11-18 by owner as `3c4a3b4` on `feat/q157-planner-continuity` (tree `1e323f7d` = Gate 2 candidate; 10 paths, 933 changed lines, size exception approved by owner at Gate 2). Codex Tier 4: FLAWS_FOUND, fix cycle 1, FLAWS_FOUND, fix cycle 2, APPROVED (`ctx_ecb29c7cefd9`). Host suite 1150 OK. Native review assessed: `review_due: false` (`under_budget`), no consent needed. Unit tick refused (`TASK_MARK_DOCUMENT_MISSING`: trackers are not committed); this entry is the record. Next: owner merges to `main`, `derive --apply`, restarts `secure-opencode-v2.service`. Was: DISPATCHED (2026-11-18) to workflow master `term_72abef02…`, worktree `q157-planner-continuity`, branch `feat/q157-planner-continuity` made by Tier 2 from `main` `7dd73ce`. Was queued after Q156: both…
- **Evidence (2026-11-16/17, run_4a65894b5aa7):** (1) R8 binds one PM per change (`WORKFLOW.md:66`), but no rule binds the Planner, so each PM hand-off starts a fresh Planner. (2) `docs/specs/pm-handoff.md:33` says "`planner-evidence` runs only when facts cannot be established by the Planner's own reads", so the Planner searches inline, against the PM delegation rule at `WORKFLOW.md:64`. (3) Q102 P1e t2, a high-risk consent unit of about 1,900 lines, ran no pre-code or post-code advice. Its tracker records advice only for the planning unit, waived as "documentation-only". The Tier 2 briefs ("no advice or gate between start and end", meant for fix cycles only) were read as waiving advice for the unit, and Q154's "start and end of a change" does not say whether a change means each unit or the whole change. Native review and Codex caught the defects that advice should have caught.
- **Description:** owner, verbatim: "A yes, b evidence collector should be used in any situation when it is not clear exactly where to find the required information or if information is.from many sources , c the pre and post should be mandatory for the start and end of each change but not every substep of multiphase change, it should never be skipped for planning as \"documents only\"".
  - (a) One Planner session per change, from planning to the END ledger. The owning PM resumes that same Planner (task/session id) for every unit and fix cycle, as R8 does for the PM.
  - (b) The Planner dispatches `planner-evidence` whenever it is not clear exactly where the required information is, or the information comes from many sources. It reads inline only for facts at a known location.
  - (c) Pre-code advice at the start, and post-code advice at the end, of each change are mandatory. They are not repeated for each substep of a multi-phase change. A planning phase is never exempted as "documents only" when it plans a code change.
- **Contract surfaces:** `WORKFLOW.md`, `docs/specs/pm-handoff.md`, the skills pm-handoff/workflow-odd-secure/workflow-systematic, the pm-odd/pm-systematic/planner prompts in `global-config/opencode.json`, `verify/checkers/check-runtime-agents.cjs` needles, tests and digest pins.
- **Risk:** normative contract (high). Order (owner, 2026-11-18): Opus reviews Tier 2's initial plan, then Codex writes the spec (D1), then `advisor-spec-pre` checks the fine-grained code plan against it. On Q157 the Opus review ran late, on the code plan. Tier 4 Codex review before Gate 2.
- **Scope addition (owner, 2026-11-18, verbatim "Yes make the change to the spec advisor brief"):** `advisor-spec-pre` checks that its brief carries an occurrence inventory for every rule the plan changes and, when it is missing, spends one `advisor-evidence` request searching for all occurrences; the Planner includes that inventory. Sent to the Codex spec writer. Deploy and restart are owner actions.
- **Plan review (2026-11-18):** Opus ladder step 1 on rev2: LOCK WITH AMENDMENTS (msg_ba4c4f096f0b): remove every documents-only waiver for planning units (incl. planner prompt `opencode.json:520`, `WORKFLOW.md:180,570,584,626`, `pm-handoff.md:30,88,91`, both route skills); define "change" and which unit hosts each phase; intermediate-unit gate sentence; Planner task_id recorded in the tracker with a NEEDS_INPUT failure path; planner-evidence vs explore line. Deferred: T7 checker needles (V1 mirror only, skipped under V2).
- **Interim (Tier 2, until deployed):** every brief states the pre-code and post-code advice explicitly and limits "no advice" to fix cycles.

### Q156. Allow the five host_review_capture_* permissions so native review corrections run autonomously
- **Status:** DONE (merged workflow `4b0e9f4`, deployed on V2; status corrected 2026-11-18 by the Q125 drift check). Was: BLOCKED by Q158 (2026-11-17). Candidate uncommitted on `feat/q156-review-capture-allow` (worktree `claude-overlay-fixture`, workflow master `term_574c5ac3…`, from main `85e7d52`); Codex CHANGES F1 HIGH: the allow removes the only binding check. Owner chose broker enforcement first ("a"); after Q158 merges, Codex re-review of the unchanged candidate, then Gate 2 and the 449-line size exception at commit.
- **Evidence (2026-11-16):** `host_review_capture_{result,unachievable,correction_plan,refuter,validation}` are `"ask"` for `gentle-orchestrator`, `pm-odd`, `pm-systematic` in `global-config/opencode.json` (lines 906-911, 2418-2423) and the live V2 config. The verifier lists all five in `gatedHostMutations` (`verify/checkers/check-runtime-agents.cjs:1103`); routing-guard tests pin them (`tests/routing-guard/routing-guard.test.ts:1076-1080`). The Q102 P1e native correction stalls on these prompts.
- **Description:** owner, verbatim: "All five". Set the five capture permissions to `allow` for the three agents; move them from `gatedHostMutations` to an allowed list in the verifier; update tests. Commit, push, install, review start, materialize, persist, validate, recover and acknowledge stay `ask`.
- **Risk:** permission and verifier contract (high). Tier 4 Codex review with SECURITY before Gate 2; digest pins via `python3 scripts/verifier_manifest.py update`; deploy `derive --apply` and restart are owner actions.

### Q154. Gates and advice once per change, not per fix cycle
- **Status:** DONE 2026-11-16. Owner commit `0c5fc4f`, merged to `main` as `85e7d52`, deployed on V2 (derive `--apply`, restart). Two fix cycles: Codex F1-F3 (R4 escalation, R5 ledger, cycle-2 wording), owner amendment R8 (one PM session owns a change across successive per-unit briefs), then the R8 PM-prompt contradiction; the verifier needle and digest cascade waived by Tier 2 as generated. Gate 2 PASS (sha256:6a9e2667); 1119 host tests. Native review: the full commit was refused (`lens_context_budget_exceeded`, generated one-line prompt in `global-config/opencode.json`); owner, verbatim: "Yes i approve the skip". Review-only branch `review/q154-without-generated-prompt` (`1cdb577`, 18 files) reviewed as lineage `review-4e4d0c36cd4c55f6`: escalated. R3-001 and R3-002 (BLOCKER) are caused by the exclusion (the tests read `opencode.json`); on `main` both hold. Owner accepted closing on that basis (2026-11-16). R3-003 (WARNING, `WORKFLOW.md:65`): state the disposition of a new finding ID raised by the cycle-1 recheck or a Gate 2 REFINE, and whether `source: gate2` consumes the cap; folded into the prompt-reduction step.
- **Problem:** every fix after a Tier 4 (Codex) FLAWS_FOUND was run as a fresh gated unit: plan revision, pre-code advice, Gate 1, writer, post-code advice, Gate 2, plus `docs(odd)` commits. Q152 took T2-T5 and Q153 three corrections, each paying the full cycle. The contract already caps a unit at ONE correction across all pre-commit post-code gates "including external advice" and says "a new task ID never silently resets the counter", but Codex runs after Gate 2, so each round reopens the unit, and the cap returns `NEEDS_INPUT` rather than a cheap path. Tier 2 also re-dispatched each round as a new unit.
- **Done means:** one change = one unit from Gate 1 to commit. Start: plan, pre-code advice and Gate 1, once. Fix cycles (Tier 4 findings, failing tests, Gate 2 REFINE): install, fresh writer on the installed base, required tests, targeted recheck of the finding IDs only; no plan revision, pre-advice, Gate 1, post-advice or Gate 2 per cycle. End: one post-code advice plus Gate 2 on the cumulative candidate, once Tier 2 declares it final; the Tier 4 recheck stays (delegation rule 4). A fix that changes scope, a contract or a security surface escalates to a fresh Gate 1. A bounded fix-cycle cap replaces the one-correction ceiling, with `NEEDS_INPUT` past it. WORKFLOW.md (Refinement, Planner handoff, Verification budget, One-correction ceiling), `workflow-odd-secure`, `workflow-systematic`, `pm-handoff`, `docs/specs/pm-handoff.md`, the `opencode.json` Planner/orchestrator prompts and `overlay.md` agree; the routing guard lets a correction writer run without new gate markers (check `ROUTE_STAGES` and the 30-minute key TTL); pinned-wording tests (`test_pm_handoff_spec.py`, `test_orchestrator_prompt_source.py`, `test_anchor_manifest.py`) updated tests-first. Tier 2 side: `roles/tier-2.md` briefs a fix as "fix cycle N of unit X". Risk high (normative contract); Codex before commit; deploy by derive `--apply` plus owner restart of `secure-opencode-v2.service`.

### Q152. Sandbox results for protected paths cannot be read back ("no B→C result")
- **Status:** DONE (merged sandbox `fea50970`; status corrected 2026-11-18 by the Q125 drift check). Was: DISPATCHED 2026-11-15 to the broker baseline master (`term_0eed64c3…`), worktree `v2-launch-baseline`, branch `fix/protected-result-readback` from sandbox `master` `18d07a5e`; risk high, Codex before commit. Staging blocker: 4/4 writer results in `reaper-churn` (sessions `ses_e2374d223ffe…`, `ses_e2235bb85ffe…`, `ses_e22275970ffe…`, `ses_e221a51b5ffe…`), intermittent in `sandboxctl-exit` (four hits across Q102 P1c).
- **Evidence:** the result commits exist on the host (`refs/opencode-sandbox/result/<ses>` over `refs/opencode-sandbox/baseline/<ses>`) and apply cleanly, but `sandboxResult` fails with "has no B→C result". Broker journal 05:43:14 shows `applyResult` refused with "result touches protected paths (S7/S17): broker/src/reaper.ts", then `bindSessionAgent` refused `odd-apply` as "neither a host-authoritative identity nor a known role". Hypothesis (unverified): the protected-path apply refusal leaves no B→C record, so readers cannot reach a result that is present as a ref.
- **Done means:** a protected-path result is readable (diff text and bytes) by the PM/Planner without being applied, or the refusal says where the result ref is; test with a positive control. Until then, Tier 2 recovers results from the host refs.

### Q151. Advisor seat costs: spec-post off the Planner's model, evidence to Muse

- **Reconciled 28/11/26 (git-checked):** DONE (`338bbdc`); seat values later superseded by `97578a8`.
- **Status:** DISPATCHED 2026-11-15 to the workflow master (`term_ad459e91…`), branch `fix/advisor-seat-costs` from `main` `179160c`. Owner-approved seats.
- **Problem:** `advisor-spec-post` runs `opencode-go/glm-5.3-flash`, the Planner's own model, so the post-code spec check is not independent of the plan it judges; `advisor-evidence` runs `opencode-go/qwen3.8-flash` ($0.15/$0.47) where `opencode-go/muse-spark-1.3-contributor` ($0.10/$0.20) suffices for facts-only gathering.
- **Done means:** `advisor-spec-post` = `opencode-go/longcat-2.0`, `advisor-evidence` = `opencode-go/muse-spark-1.3-contributor` in `global-config/opencode.json`, checker, `WORKFLOW.md` and test pins; host suite green; derive dry run shows only these seat changes; owner commits, then derive `--apply` and restart.

### Q150. V2 profile: writable linked-worktree gitfile can redirect host git
- **Status:** DONE (merged sandbox `d2866bf8`; status corrected 2026-11-18 by the Q125 drift check). Was: DISPATCHED 2026-11-16 (owner: "Yes") to a new sandbox master (`term_6671f621…`), worktree `v2-launch-baseline`, branch `fix/q150-gitfile-redirect` from sandbox `master` `cea9a19e`. Evidence first; no code change if the gitfile is not writable. Codex before Gate 2.
- **Problem:** `nono/profile/opencode-v2-secure.json` grants `$HOME/ai-workspace/worktrees/*/*/.git` (kept by owner ruling: real clones such as `pm-only-clone` live there). If nono applies that grant to a linked worktree's `.git` gitfile, a sandboxed process can repoint it at a hostile gitdir under the writable `$TMPDIR`, and later unguarded host git would run its hooks. Guarded broker git neutralises hooks (`docs/threat-model.md:143`), so this is not a demonstrated bypass of that guard.
- **Done means:** verify how nono applies a directory wildcard to a file; if the gitfile is writable, restrict the grant to real `.git` directories or pin/reject changed gitdir bindings before host git runs, keeping the real-clone grant; tests with a positive control.

### Q149. Stall watchdog sees background subagent activity
- **Status:** DONE 2026-11-15. `179160c` on `main` (fast-forward). Codex three rounds (advancing-clock gap waived by Tier 2); native review APPROVED, lineage `review-6969fb29c922f766`, seven informational advisories parked (sticky fallback note, per-poll DB scan, shared-worktree freshest-session rule, docstring wording).
- **Problem:** `scripts/orca-stall-watch.py` judges a master idle from its terminal screen only, so a master waiting on a background PM subagent raises a false STALL, and after a server restart a stale spinner cannot be told from live work.
- **Done means:** a master counts as active while any session in its OpenCode session tree (V2 `opencode.db`, `session.parent_id`, `time_updated`) was updated inside the idle window; screen-only behaviour unchanged when the database is unreadable; tests with positive and negative controls; host suite green.

### Q148. Emergency model reassignment (longcat-2.5-free exhausted, Planner off hy4)

- **Reconciled 28/11/26 (git-checked):** DONE (`6e8f9d9`); seats later moved by `97578a8`.
- **Status:** READY FOR OWNER COMMIT AND DEPLOY (2026-11-14). Branch `fix/emergency-longcat-2-0` from `main` `338179b`, worktree `~/ai-workspace/worktrees/workflow_optimisation/emergency-longcat`, uncommitted.
- **Why:** three sandbox masters hung on `advisor-integration-pre` (owner diagnosis: the `longcat-2.5-free` free tier is used up; not confirmed as a rate-limit error, and the rate-limit fallback does not fire on a hang). hy4 is too expensive for the Planner.
- **Owner-approved seats:** `advisor-integration-pre` -> `opencode-go/longcat-2.0` (catalog entry added; fallback key renamed); `planner` -> `opencode-go/glm-5.3-flash`; `asi-review-resilience` and `review-resilience` -> `opencode-go/hy4` (variant removed); `advisor-security-pre` -> `opencode-go/ling-3.1-flash`; `advisor-design-pre` -> `opencode-go/qwen3.8-flash`. `WORKFLOW.md` seat rows, runtime checker, seat-pin tests, verifier manifest and NONPROMPT pin (`20b39e27…`) updated. `longcat-2.5-free` catalog entry kept for a later revert.
- **Evidence:** `python3 -m unittest discover -s tests` 1048 OK (skipped 1); routing guard 123 OK; derive dry run would replace only `opencode.json`, `plugins/workflow-health-check.ts`, `rate-limit-fallback.json`.
- **Note:** the Planner and `advisor-spec-post` now share `glm-5.3-flash`; `test_model_independence` passes, so the pairing rule does not cover that pair.
- **Deploy:** folded into one owner apply with `chore/tooling-baseline`; restart cuts all master turns, so Tier 2 re-prompts each master afterwards.

### Q147. Advisor escalation ladder if Fable subscription access is lost

- **Reconciled 28/11/26 (git-checked):** DONE: change set applied; `~/.claude/rules/advisor.md` carries the ladder.
- **Status:** APPLY NOW, UNCONDITIONAL (owner, 2026-11-16, verbatim: "We should apply the change now unconditionally as the fable access will be lost very soon. If there is a future change in policy we will revert the change"). Change-set `changesets/claude-advisor-escalation` dry-run clean on 2026-11-16 (2 ops on `~/.claude/rules/advisor.md`). The `claude-fable-advisor-trial` revert stays separate: due when Fable leaves the plan (end of 16/11/26).
- **Trigger (superseded 2026-11-16):** was "apply only if Fable subscription access is lost" (owner, verbatim: "Only if it is lost").
- **Evidence (2026-11-14):** 63 logged advisor calls averaged about 175K input tokens each (the whole caller conversation, no cache reads); at Fable API rates ($8 / $40 per MTok) about $106, about $1.69 per call. 46 advisor calls made from subagents carried the subagent's own context (125-234K), so calling from a subagent saves nothing once it has used tools.
- **Description:** owner, verbatim: "use a combination of option 2 for all scenarios, as most of the time opus on high would be sufficient, with the multiple pre and post code checks. For conflicting plans we should actually use codex to give a contrasting view and only if this still cannot be resolved shlould escalation be used." Ladder: (1) focused Opus subagent at high effort for every trigger; (2) for plan conflicts, a Run-bound Codex contrasting view; (3) only then a fresh subagent whose first and only action is `advisor()` on a brief of at most about 15K tokens. No `advisor()` from the main session or from a subagent that has used tools.
- **Apply (owner, from the tracker repo):** first `python3 scripts/changeset.py revert --set changesets/claude-fable-advisor-trial --journal-root backups/changesets --allow-root ~/.claude`, then `python3 scripts/changeset.py apply --set changesets/claude-advisor-escalation --journal-root backups/changesets --allow-root ~/.claude`. Journal `backups/changesets` holds `claude-fable-advisor-trial` and `claude-model-routing` (last writer of `advisor.md`); `claude-advisor-triggers` is journaled in `~/.local/share/changeset-journal`.

### Q146. Stall monitor: flag sessions that are idle while work is expected of them

- **Reconciled 28/11/26 (git-checked):** DONE: merged to main (`612c42e`); `17cfb06` on sandbox master.
- **Status:** COMMITTED (owner, 2026-11-14) as `f7f29ba` on `feat/q146-stall-watch` (`scripts/orca-stall-watch.py` +253, `tests/test_orca_stall_watch.py` +374; Tier 2 host run: 32 tests OK, `--help` exit 0). Merged to `main` by owner (`0c1c0fd` overlay fixture `b7f3c84`, `f353d9a` Q146; trial merge: 1031 tests, 4 failures, 3 baseline + verifier-split pycache). No Codex review (read-only tool). Native assess: Q146 high (review due), overlay medium (under_budget, not due); sandboxctl `17cfb06` high (escalated item 2). Owner consent, verbatim: "I consent to a narive review if indicated for each change". Native reviews dispatched to the worktree masters: Q146 `ctx_5654b6fe272d`, sandboxctl `ctx_bb59b7c658bc`. **Defect found in first live run (2026-11-14, Tier 2):** the watchdog exits at once with `UNREADABLE structworker_026e27fe…`, a worker that is `succeeded`/`completed`/`released`. Cause (reproduced by importing the module on the live worker list): `is_settled` (`scripts/orca-stall-watch.py:84-90`) treats only `terminalState == reclaimable` or a `worker_done` state as settled, but Orca reports `workerState` `succeeded`/`failed`, `dispatchStatus` `completed` and `terminalState` `released`/`retained`; 46 of 100 rows count as live, so every released terminal is polled and fails to read. The fixtures used invented state values. Fix: settle on the real values, with a fixture taken from a live worker-list row; queued for the Q146 master after its native review. **Native review results (2026-11-14):** sandboxctl `17cfb06` APPROVED (lineage `review-4597c315b9644692`, acknowledged, authority burned; native chose one lens, review-reliability; 4 informational WARNINGs: socket path length under a long temp dir (test:41), 3000 ms deadline includes Bun startup (test:17), doctor double close (idempotent, cli:140), a throwing `close()` in `finally` would mask the original error (cli:270-272)). Q146 first attempt refused `immutable_review_transport_unsupported` because the preflight ran with `--agent=gentle-orchestrator`; the sandboxctl master hit the same refusal and passed with `--agent=opencode`. Q146 review re-dispatched with `--agent=opencode` (`ctx_c1fda86ee110`). Q146 `bd26dc5..f7f29ba` APPROVED (lineage `review-3d9bfcc5eafff192`, acknowledged; lenses risk, resilience, readability, reliability; 16 advisories, the one CRITICAL (no subprocess timeout, :195) refuted). Follow-up fix dispatched (`ctx_ba705655768b`): real settled states plus advisories R4-5 (normalisation can hide progress), R3-002 (UnicodeDecodeError), R3-003 (`ok:false` gives silent exit 2). Correction round `ctx_838121d0022f`: `--expect` handles were dropped when any worker row mentioned them (every retained master), found by a Tier 2 live positive control that timed out. Fixed; diff +242/-38 uncommitted. Tier 2 host: 45 tests OK; live positive control on the idle overlay master now prints `STALL term_ad459e91… idle=1m` (rc 0). Busy-screen negative control not run live (no busy worker at the time). Owner commits. Owner committed `82e1591`, merged `612c42e`. Native review `f7f29ba..82e1591` APPROVED (lineage `review-91a9186f1777bf8c`, acknowledged; 4 lenses; 10 advisories, none blocking). Queued follow-ups (not dispatched): R3-001 `worker_done` dropped from settled states (:33); R3-003 any single field settles, so a released terminal under a live worker is dropped (:93-96); an `--expect` handle whose terminal was reclaimed aborts the watch (:168-169); also R3-002 whole-screen busy scan can mask idle, R3-004 empty `errors` list read as broken, dead decode handler. Worker reported 8 unrelated host-suite failures, not re-checked by Tier 2. **Source:** owner, verbatim: "we need a cheap monitoring process to identify when sessions are inactive when they are expected to be active".
- **Evidence (2026-11-14):** both retained OpenCode 2 masters sat idle unnoticed: one had reported `worker_done` failed and could not be re-tasked from the orchestration thread; the other finished and waited on a Tier 2 reply sent with `orchestration reply`, which does not wake an idle master. Tier 2 learned of it only from the owner.
- **Description:** a no-LLM script (`scripts/orca-stall-watch.py`) run alongside `orca-watch.py`. Expected-active = a Run-bound dispatch with no settled `worker_done`, or a terminal that received a Tier 2 brief or reply after its last report. Idle = the TUI busy marker (`esc interrupt`) absent and the screen tail hash unchanged across polls for N minutes (default 5, poll 60 s, `orca terminal read` only). On a stall it prints one line (terminal, dispatch, idle minutes, last screen line) and exits like `orca-watch.py` so the Tier 2 watcher wakes; no terminal input, no release, no restart. Tests with recorded screen fixtures (busy, idle, finished-awaiting-reply) and a positive control that a busy screen is not flagged.
- **Route:** OpenCode 2 master in its own worktree (Q118 gap), pm-odd; `scripts/**` is owner-committed.
- **Dispatched (2026-11-14):** owner, verbatim: "Yes". Worktree `~/ai-workspace/worktrees/workflow_optimisation/q146-stall-watch` (`feat/q146-stall-watch` at `bd26dc5`), new OpenCode 2 master `term_80753f18…`, dispatch `ctx_9b0447561abc`. Q118 interim: one master per worktree; also `term_ad459e91…` (claude-overlay fixture, `ctx_65b770846639`) and `term_741ef9a6…` (sandboxctl exit fix in `fix/sandboxctl-exit-on-refusal`, `ctx_344c5a89db29`; the retained sandbox master proved the root cause but could not deliver files from its old worktree).

### Q145. Sandbox broker reaper never releases workers whose worktree holds a nested git clone

- **Status:** DONE (merged sandbox `318ecf8b`; status corrected 2026-11-18 by the Q125 drift check). Was: OPEN (2026-11-13). **Source:** pool exhaustion 4/4 twice on 2026-11-13 (Q142 finish, Q102 P1b slice B delivery).
- **Description:** `sandbox-broker.service` journal shows, for each held session, `prepareResult ok` followed by reaper `auto_finished_retained` ("worker retained for the next sweep") on every sweep; the workers stay ACTIVE, the pool stays at 4/4 and new `ensureWorker` calls time out after 600 s ("the worker pool is blocked"). `broker/src/reaper.ts` says RESULT_READY must release immediately and a dirty worktree is re-exported first; **Cause confirmed (Tier 2, 2026-11-13):** every held session had nested git clones inside the sandbox worktree (`.slicework*`, recorded as mode-160000 gitlinks), created by Tier 2's "prove in a disposable clone" briefs; `removeWorkerVerified` (`reaper.ts`) exports, cannot re-prove the worker clean, and returns `auto_finished_retained` every sweep. A broker restart does NOT help (state persists; 8 sessions retained again within minutes of the 19:55 restart). Remedy used: owner approved discarding the 8 sessions (all superseded scaffolding, inspected ref by ref). Prevention: briefs forbid clones/worktrees inside a sandbox worktree.
- **Fix direction:** after a successful re-export, release the worker rather than retain it; add a reaper test where the worktree is still dirty after export and assert the allocation is freed. Repository: agent-sandbox-integration (`broker/src/**` is owner-committed).
- **Prioritised (2026-11-14):** owner, verbatim: "We should land q145 as the next change so we can get back to proper process and not use all the claude code usage on implementation". Q102 P1b C3 waits behind it. **State (Tier 2, 2026-11-14 00:06):** the pool is still held by the same 8 sessions the owner approved discarding (`ses_e2acbd255…`, `ses_e2ac89fe7…`, `ses_e2abe3070…`, `ses_e2aa01dfa…`, `ses_e2a65ec84…`, `ses_e29dc49f6…`, `ses_e29c72ce6…`, `ses_e29bdd916…`, first seen 13:58-18:53 on 2026-11-13); the approved discard never took effect, and no session created since has been pinned. Each worktree is inside its VM disk (`workers/oc-sandbox-<ses>/worker.ext4`), so the nested clones cannot be inspected from the host. **Bootstrap:** the fix cannot be built in the sandbox while the pool is full. **Fix-direction concern:** `finishOrReleaseGuarded` (`reaper.ts:692-702`) keeps an exported worker that fails the re-proof on purpose; a nested clone exports only as a mode-160000 gitlink, so releasing after export would destroy the nested repository's contents. Proposed instead: an explicit owner-consented discard for exported-but-unprovable sessions that names what would be lost, rather than automatic release. **Owner decision (2026-11-14):** Tier 2 asked "Do you want Q145 done as an explicit owner-approved discard, rather than the automatic release the queue entry describes?"; owner, verbatim: "Yes, but if you cannot see the contents, how does the broker know what is there?" (answer: the broker runs its probes inside the VM, where the worktree is mounted; the discard report must come from that in-VM probe). **Owner override (2026-11-14):** Tier 2 asked "Do you grant a host-side override to build Q145 (the owner-approved discard), with Codex review and a security section before you commit?"; owner, verbatim: "Yes".
- **Pre-design findings (Tier 2, 2026-11-14, advisor-checked):** (1) refusal reason confirmed from the journal, 2026-11-13 19:01:43: `discardResult` from agent `general` -> "worker removal refused ... removal not proven safe (dirty); worker retained", so the proof fails on dirtiness, not on VM removal. (2) The live broker runs from `~/agent-sandbox-integration` at `b2d904ee` (`refactor/p0-shared-tool-table`), 11 commits behind `master` `2f96020a` (including `e5d2f2c3` gitWorktree op and `2f96020a` profile change); Q145 should branch from `b2d904ee` so a restart deploys only Q145. (3) The caller identity is the envelope's self-declared `agent` field (`server.ts:895`), so the broker cannot authenticate the owner; `confirm: "REJECT"` was sent by an agent. (4) The no-bypass rule is a recorded decision (D3/F3, `service.ts:3332-3335`); Q145 amends it. Proposed design: a separate op pair, leaving `discardResult`/`destroyWorker`/`removeWorkerVerified` untouched; read-only in-VM report (status, gitlinks, each nested repo's HEAD, branches, dirtiness) returning a digest; force-destroy of the worker only (result ref kept), requiring that digest, re-probed under the lifecycle claim, refused on mismatch, probe error, timeout or truncation; only from `RESULT_READY` with a resolvable result ref; denied to every agent identity and absent from the plugin tool table, reachable only through `sandboxctl` with an interactive TTY confirmation. Owner-only is by convention, not authentication (same as today's `sandboxctl discard`). In-VM probe is UNVERIFIED by mocks until the owner runs the report step on one real session after restart. **Owner decision (2026-11-14):** Tier 2 asked "Do you accept this as a deliberate exception to the \"no discard bypass\" rule, limited to the owner through `sandboxctl`, with the exported result always kept?"; owner, verbatim: "Yes and we should have an independent plan from antigravity for this as well before finalising  the approach". Design not final until the Antigravity plan is compared. Antigravity is owner-driven (Q139), so Tier 2 wrote an independent brief, `backups/q145-antigravity-brief.md` (problem, evidence, owner decisions, constraints, return format; Tier 2's design withheld), for the owner to paste; the owner pastes the plan back for comparison. **Antigravity plan received (2026-11-14, owner-pasted; advice evidence, not approval):** same root cause (gitlink export plus re-proof "dirty" every sweep); inspect-then-confirm with a digest re-probed under the lifecycle claim; result ref kept; session stays `RESULT_READY`; `workerHead === exportedCommit` precondition; gitlinks found by `ls-files --stage` (mode 160000) plus a bounded `find` for nested `.git`; audit entry; no `gcSessionArtifacts`. It differs by extending `destroyWorker` with a confirm flag, allowing confirmation of a truncated report with a warning, adding a reaper change (no re-prepare on dirty `RESULT_READY`), and an `req.agent === undefined` caller check. Its line cites do not match `b2d904ee` (e.g. `removeWorkerVerified` is at `service.ts:4879`, not 4942). **Tier 2 verification at `b2d904ee`:** `destroyWorker` has no plugin tool (only `server.ts:967`), `discardResult` does (`tool-specs-sandbox.ts:392`); `ensureWorker` from `tool-runtime.ts` sends no agent, so `req.agent === undefined` does not identify `sandboxctl`; dispatch policy reads the session-bound agent (`server.ts:911`), so no role rule can tell the owner from an agent; `removeWorkerVerified` with no live worker releases (`service.ts:4884-4887`), so normal keep/discard work after a forced release; `keepResultOp` moves to `RETAINED` even when the release fails (`service.ts:3290-3303`), confirmed; `sandboxctl confirm()` reads plain stdin (`cli/sandboxctl:35-43`), so piped input answers it. All 8 held sessions are `RESULT_READY`, worker `ACTIVE`, result ref present, no bound agent. **Merged plan (advisor-checked):** new op pair (report, force-release), `discardResult`/`destroyWorker`/`removeWorkerVerified` unchanged (zero diff on D3/F3 paths); accept `RESULT_READY` and `RETAINED` with a live worker and a result ref that verifies; require `workerHead === exportedCommit`; report from Antigravity's probe set; refuse on any probe error, timeout, truncation or cap overflow; digest re-checked under the lifecycle claim; worker VM and pool slot released, result ref, baseline ref and bundle kept, state unchanged, audit entry; not in any plugin tool spec or `tool-runtime` case (test with `discardResult` as positive control); new `sandboxctl` command requires a TTY and the typed session id. Out of scope, queued separately: the reaper re-prepare churn and the `keepResult`-to-`RETAINED` bug. Owner-only remains convention (same-UID socket). **Owner approval (2026-11-14):** Tier 2 asked "Do you approve this merged plan for Q145?"; owner, verbatim: "Yes". Build on host (override above) on `fix/q145-owner-force-release` from `b2d904ee`.
- **Candidate staged (2026-11-14):** owner staged `backups/q145-owner-force-release.patch` (sha256 `9b63b40bda7cec31…`) with `git apply --index` in worktree `~/ai-workspace/worktrees/agent-sandbox-integration/q145-force-release`, branch `feat/q145-owner-force-release` from `b2d904ee` (live HEAD; `master` is `b2d904ee` + 11 commits, so this base keeps the restart to Q145 only; the patch also applies cleanly to `master`). Tier 2 verified: 8 files, +702, staged patch-id equals the patch (`4eee3adbd302dcbc`). Host evidence: new suite 15/0; full broker suite 2,003 pass / 9 skip / 17 fail, failure set identical to base; `bun build` OK; 11 mutation controls all caught. Codex review with SECURITY dispatched `ctx_49cf0fb70a27`. Not committed.
- **Codex round 1 FLAWS_FOUND (2026-11-14, msg_f8a2b1b98aab):** (1) HIGH `service.ts:3503-3543` lossDigest binds status labels and ref names, not bytes: editing an already-untracked or already-modified file keeps the digest, so stale consent authorises the loss; (2) HIGH `service.ts:3570-3577` no quiescent boundary: guest processes outside the broker can commit or write between the probes and the stop; (3) MEDIUM `service.ts:3518` `find -maxdepth 6` silently omits deeper nested `.git`; (4) MEDIUM `service.ts:3492` HEAD probe reuses `workerHeadCommit`, which accepts a matching SHA with truncation flags set; (5) MEDIUM `cli/sandboxctl:77,79,82` untrusted paths printed without escaping control characters (ANSI/newline can forge the loss report before typed consent). SECURITY, Codex: "server.ts:911-920 only checks bound read-only/stage-review identities for these sandbox operations, then directly dispatches at :971-974; it does not apply the role matrix to raw socket calls. A normal bound agent or same-UID caller that can send raw requests can invoke both operations." (within the owner-accepted same-UID limit, now stated precisely). Codex: gitlink parsing splits at every tab. Worker released. Candidate must not be committed.
- **Fix plan (Tier 2, advisor-checked, 2026-11-14), pending owner approval:** digest over a whole-`/work` content fingerprint (every file and symlink incl. `.git`, ignored files and nested repos at any depth; same excludes as status), computed in-VM with `bash -o pipefail`, `find -print0 | sort -z | xargs -0 sha256sum` (Debian image: coreutils, findutils, bash present); report also lists outer refs (branches, stash); probes use `git --no-optional-locks` so inspect stays read-only; no `-maxdepth`, fail closed on the count cap. Force-release order: recompute digest and refuse on mismatch (no side effect) → quiesce (`kill -KILL -1` as the worker user; every worker command runs as that user, `msb.ts:414,440`) → verify no worker-user process remains via `/proc`, fail closed → re-read HEAD and digest, both must match → release. HEAD via `unexportedProbe`; `sandboxctl` escapes control characters; gitlinks split at the first tab. New tests: same-path byte edits (outer, nested), writer racing until quiesce, deep ignored clone, HEAD truncation, ANSI/newline display. Change of approved plan: release now kills the worker user's guest processes before the final check. Size: about +1,000 lines in total, over the 400-line cap.
- **Owner approval (2026-11-14):** asked "Do you approve this fix round, including stopping programs in the VM and keeping it as one change over the size limit?"; owner, verbatim: "Yes". Fix round authorised on the host under the Q145 override; quiesce step added to the approved plan; one change with a size exception (risk: native review may refuse with `lens_context_budget_exceeded`).
- **Round 2 built (Tier 2, host, 2026-11-14):** all five findings fixed. Digest binds a whole-`/work` fingerprint (type, mode, link target, path of every entry plus every file's bytes; excludes `.broker-tmp`, `*.bundle`, outer `.git/index`) and the outer refs; every git probe uses `--no-optional-locks`; `find` has no depth limit; HEAD read through the strict probe; gitlinks split at the first tab; force-release order: digest match -> `kill -KILL -1` as the worker user (tolerates its own exec dying) -> `/proc` count of live worker-user processes excluding the probe, its ancestors and children (3 attempts, else refuse) -> HEAD and digest again -> VM stop; report text escaped in new `cli/unexported-report.ts`. Guest scripts executed for real on the host: fingerprint stable across repeat runs, `--no-optional-locks` status and simulated reaper sweeps; detects same-size edits, deep nested edits and commits, outer branches, symlink targets, modes, empty dirs; excludes honoured; unreadable file exits 123 (refuses). Directory sizes removed from the fingerprint after they broke exclude stability. Process count checked on a fake `/proc` (writers and D-state child counted; zombie, root, ancestors, probe child skipped; sibling under the exec wrapper counted); this caught an ancestor-walk bug (a `[ ] &&` as last loop command), fixed with `case`. Not run in a real guest: `kill -1` effect and the msb exec process tree. Tests 30/0; full suite 2,018 pass / 9 skip / 17 fail, failure set identical to base; broker and CLI build OK; non-TTY force-release exits 2; 14 new mutation controls all caught. Size: +1,142 (source 465, tests 677). Patches (backups/): full `q145-owner-force-release-r2.patch` sha256 `0fd74f2cbb51f8cf…`, patch-id `c70274d7a93cf321`; delta on the staged round 1 `q145-r1-to-r2-delta.patch` sha256 `b4bfcf90064c0e80…` (reproduces tree `f4d3c8f9`; applies to the owner's worktree, checked). Next: owner applies delta, Codex round 2.
- **Codex round 2 FLAWS_FOUND (2026-11-14, msg_a639f0edd649, `ctx_19b41318dbb4`):** F1, F3, F4, F5 CLOSED. F2 still HIGH (`service.ts:3699-3705`): after the zero-process count the release re-ran guest `git status`, which honours worker-controlled `core.fsmonitor` (and other executable config); `--no-optional-locks` does not disable it, so a hook could start a new writer after the boundary and the loss would pass the digest. SECURITY residuals stated by Codex: other-UID processes and privileged supervisors are outside the proof; unreadable `/proc` status entries were skipped; not byte-bound: `.broker-tmp`, bundle-named subtrees, outer index-only state, other-device descendants (`-xdev`), external symlink targets, data outside `/work`.
- **Round 3 built (Tier 2, host, 2026-11-14):** no git runs after the stop. Release order: digest match (with git, before the stop) -> stop -> count 0 -> fingerprint only (bash + findutils/coreutils, `PATH=/usr/bin:/bin`), must equal the matched fingerprint, which covers `.git/HEAD`, refs, packed-refs and objects -> count 0 again (catches a restart) -> VM stop. Count script counts a live entry whose status is unreadable; the bundle exclusion now prunes files only, not directories. New tests execute both guest scripts for real with bash (temp git repo with an 8-deep clone; fake `/proc`), answering Codex's note that the tests only mocked them. Tests 34/0; full suite 2,022 pass / 9 skip / 17 fail, failure set identical to base; broker and CLI build OK; non-TTY exit 2; mutation controls: 15 service-level and 6 script-level, all caught (the bundle-dir rule was MISSED until the real-execution tests were added). Size +1,275. Patches (backups/): full `q145-owner-force-release-r3.patch` sha256 `aa5e47482e55caae…`, patch-id `e4cfe580da2502fa`; delta on staged round 2 `q145-r2-to-r3-delta.patch` sha256 `4f5242700117fc89…` (reproduces tree `e93d7bc2`; applies to the owner's worktree, checked). Accepted residuals to state to the owner: other-UID/root guest processes, the exclusions above. Next: owner applies delta, Codex round 3.
- **Codex round 3 FLAWS_FOUND (2026-11-14, msg_139e4cefa23c, `ctx_7b8e8193c924`):** F2 CLOSED (order verified `service.ts:3708-3727`, pinned by the ordering test). New F6 MEDIUM `service.ts:3446`: metadata records joined target and path with spaces, so two symlink layouts with internal targets (link `b` -> `T ./x` vs link `x ./b` -> `T`, dir `x .` in both) encoded alike and a swap before the stop would pass. SECURITY notes: bare `bash -c` did not isolate the startup environment (BASH_ENV, exported functions; not a proven exploit); proc-like same-device mounts need trusted mount provenance.
- **Round 4 built (Tier 2, host, 2026-11-14):** metadata now one variable field per record (`%y %m %p\0`) plus a separate stream of NUL-terminated (path, target) pairs for symlinks in path order, combined into `meta`; every guest script runs as `/usr/bin/env -i PATH=/usr/bin:/bin /bin/bash --noprofile --norc -c`. New tests: the F6 collision executed for real (fails under the old format, verified), and an exact-argv test for every guest script. Real run with `env -i` and a hostile `BASH_ENV` OK. Tests 35/0; full suite 2,023 pass / 9 skip / 17 fail, failure set identical to base; broker and CLI build OK. Size +1,318. Patches (backups/): full `q145-owner-force-release-r4.patch` sha256 `2384ecbe0263b220…`, patch-id `50d7b5259290bd4e`; delta on staged round 3 `q145-r3-to-r4-delta.patch` sha256 `0015c5809d11bccc…` (reproduces tree `56bfafca`; applies to the owner's worktree, checked). Next: owner applies delta, Codex round 4.
- **Codex round 4 PASS (2026-11-14, msg_a46b59d660b9, `ctx_7f452f4bf4d8`):** no blocking findings; F6 CLOSED (`service.ts:3464-3466`). Codex SECURITY: no remaining encoding ambiguity in meta/content/files (fixed type/mode fields, one NUL-terminated path; sorted NUL-terminated link pairs; GNU sha256sum escapes backslash/newline names injectively; `xargs -0 -I` passes literal `./` paths without a shell); all three guest scripts under `env -i` with startup files suppressed; no git after the stop. Non-blocking notes: the real-script test helper runs bare `bash -c` (`test.ts:658`); hostile-`BASH_ENV` run and suite results are implementer-reported; real-guest `kill -1` and process-tree proof outstanding (live check after deploy). Staged candidate tree `56bfafca`, patch-id `50d7b5259290bd4e`, verified against the owner's index. Next: owner commit on `feat/q145-owner-force-release`.
- **Committed (2026-11-14):** owner committed `5e917fb3` on `feat/q145-owner-force-release` (9 files, +1318; tree `56bfafca`, matches the PASS candidate). **Owner decision (2026-11-14):** Tier 2 asked whether to restart from the Q145 branch (Q145 only) or merge `master` first; owner, verbatim: "merge first and are we able to install the changes in both repos before we do work in opencode". **Tier 2 check:** `refactor/p0-shared-tool-table` (live) is an ancestor of `master` `2f96020a`; `master`+Q145 merges cleanly (trial tree `e884795c`); broker suite on that tree (scratch copy, no `.git`) fails the same 79 tests as `master` alone in the same setup, 0 in `force-release-unexported`. Config side: derive from this branch differs from the live V2 root in `opencode.json` agent permissions/visibility (advisor tasks, hidden agents), `workflow-health-check.ts` and three skills; not deployed, held for an owner decision. **Owner decision (2026-11-14):** Tier 2 asked whether the `master` merge should also include Q102 P1b (`feat/q102-p1-shared-clone-review`, including slice P); owner, verbatim: "Yes and are there any plugin changes that also need install for sandbox". **Tier 2 check:** `master`+Q145+Q102 P1b merges cleanly (trial tree `e92b08dd`); full broker suite in a real git worktree 2,171 pass / 9 skip / 2 fail, both `v2-launch.test.ts` V2 nono profile tests, which fail identically on `master` alone. No install needed beyond the broker restart: nothing under `opencode/` changed since `b2d904ee`, every installed V2 sandbox plugin file matches the merged tree, and the only `nono/` change (`2f96020a`) is already installed (`~/.config/nono/profiles/opencode-v2-secure.json` identical). `sandboxctl` runs from the checkout (`cli/sandboxctl`, not on PATH). **Live check (2026-11-14, Tier 2):** owner merged (`5b084092` Q145, `a016134e` Q102 P1b) and restarted the broker at 07:12 on `master`. `inspect-unexported` ran on the real VMs for all 8 held sessions, every one `RESULT_READY` with nested scratch clones under `.slicework*` holding uncommitted Q102 slice P/A/B edits and patch files (slices since committed and merged); the earlier host scan (`nested_git=0`) was wrong. Per-session reports: Tier 2 scratchpad `inspect/`. 3 further `kinver-proxy` sessions are `APPLY_PENDING` and correctly refused. **Defect found:** after a refusal (`APPLY_PENDING`, or "a result export is already in flight" while the reaper re-exports), `sandboxctl inspect-unexported` prints the error and never exits (hung 54 min; `timeout 90` rc 124). The reaper re-exports every held session each sweep (`auto_finished_retained`), the known follow-up. Next: owner runs `force-release` for each of the 8. **sandboxctl hang fix (2026-11-14):** cause: client connected before the command switch and closed only after it, so a refusal threw past `close()`. Fix: `try`/`finally` around the switch (`cli/sandboxctl`, +5 substantive lines, reindented) plus `broker/tests/sandboxctl-refusal-exit.test.ts`, uncommitted on `fix/sandboxctl-exit-on-refusal` (from `a016134e`, worktree `~/ai-workspace/worktrees/agent-sandbox-integration/sandboxctl-exit`). Tier 2 host run: RED without the fix (3004 ms hang), GREEN with it (3 pass). Codex Tier 4: PASS, no findings, SECURITY: connection lifetime only. Owner commits (`cli/sandboxctl` protected).
- **Released (2026-11-14):** owner ran `force-release` on all 8; journal shows `forceReleaseUnexported` ok for each (09:09-09:11 retries after "export in flight" collisions); pool 0/4 in use. Remaining ACTIVE records: 3 `kinver-proxy` sessions in `APPLY_PENDING` (not Q145).

### Workflow-optimisation merge and V2 install (2026-11-14)
- **Owner direction (2026-11-14), verbatim:** "Before we do any work in Open Code too, we need to merge the workflow optimisation work and install, as there's been a gentle AI sync. Some of the changes that we've made are deliberate model changes that are required."
- **Tier 2 trial merge** (detached worktree `~/ai-workspace/worktrees/workflow_optimisation/merge-preview`): `main` (`ad26650`) + `Enigmajazz/multi-tier-orchestration-spec` (conflict only in `docs/TODO.md`, three hunks Q105/Q117/Q99 where the branch side is the newer DEPLOYED status; resolved to the branch side) + `fix/q142-retire-mimo` (`5e5cc6b`, clean). Q142 native review was never run; merged on the owner's direction above.
- **Derived V2 diff vs live root:** only Q142's deliberate model changes (mimo-v2.6-flash retired: `advisor-integration-pre` -> `longcat-2.5-free`, `planner` -> `hy4` without variant, `planner-astra` removed, `project-standards-reviewer` -> `muse-spark-1.3-contributor`, fallback chains) and the health-check `VERIFY_SCRIPT_SHA256` pin. No skill or other drift from the gentle-ai sync reaches V2. Claude overlays on the real home: all applied (`claude-overlay-check.py` exit 0), no re-apply needed.
- **Tests on the trial merge:** routing guard 123/0; manifest and pin current; unittest 998 run, failures = the 3 pre-existing on `main` and the branch (`test_derive_v2_config` x2, `NONPROMPT_CONFIG_SHA256` pin) plus 5 new in `test_claude_overlay.py`: a merge interaction, `main`'s test (fake HOME without `~/.claude/settings.json` or `~/.claude/agents/`) against the branch's new `claude-model-routing` and `claude-fable-advisor-trial` sets, which report `conflict` (exit 1) instead of `reapplicable` (exit 2). Test fixture gap; the real-home check passes. Fix queued as the first OpenCode unit after install. (`test_verifier_split` failed only from `__pycache__` left by the run; passes clean.)
- **Install hazard:** `verify-workflow.sh`, the health-check plugin (`VERIFY_SCRIPT`) and `secure-opencode-v2.service` `WorkingDirectory` all use `~/ai-workspace/workflow_optimisation`, which is on `chore/coordinator-selection`, 124 commits behind `main`, with uncommitted plugin pin bumps (`systematic` 3.29.0 -> 3.31.4, `aft-opencode` 0.62.0 -> 0.63.5). It must be fast-forwarded to the merged `main` before the restart, or the health check refuses the mismatched verifier. **Owner decision (2026-11-14):** Tier 2 asked "Q142 never had its native gentle-ai review. Do you want it merged without that review?"; owner, verbatim: "Yes that's fine." **Owner actions (2026-11-14):** `main` fast-forwarded to `bd26dc5` (agent-built merge commits on `merge/main-2026-11-14`) in `workflow_optimisation-main`; verifier checkout fast-forwarded to `bd26dc5`, aft pin bump saved to `backups/aft-pin-bump-2026-11-14.patch` (derive keeps V2 on aft 0.63.5). Derive dry-run against the live root: would replace exactly `opencode.json`, `plugins/workflow-health-check.ts`, `rate-limit-fallback.json`, `systematic.jsonc` and the V2 home `systematic.jsonc`, as predicted. Next: `--apply`, restart `secure-opencode-v2.service` with OpenCode idle, verifier, then the `test_claude_overlay` fixture fix as the first OpenCode unit. **Installed (2026-11-14):** owner ran `derive --apply` and restarted `secure-opencode-v2.service` (09:31). `opencode-v2-preflight.py --stack`: no FAIL (config in sync, 2.2.5 exact pin, no rejected registrations, autoupdate checkout `main` `bd26dc5`; WARN V1 service inactive). Verifier: the owner's first run and Tier 2's second ran in V1 mode or with the V1 `opencode` (1.19.5) first on PATH, Tier 2's command error; the V1-mode run re-mirrored `~/.config/opencode` from `bd26dc5`. Correct run (V2 `opencode` first on PATH): no failed check; section 0 V2 root matches `global-config`; `github_ro` connected and scoped; Claude overlays applied; exit 3 VERIFICATION_INCOMPLETE only for the known `SECTION_9_RUNTIME_AGENT_CHECKER_NOT_RUN` (deferred to Q130). Behavioural probes not run. Plugin-load REPORT_ONLY notes on V1-root plugins unchanged.
- **Prerequisites:** none.

### Q142. Retire `mimo-v2.6-flash` (prioritised ahead of Q103)

- **Reconciled 28/11/26 (git-checked):** DONE: merged to main (`bd26dc5`); deployed by the 28/11/26 derive.
- **Status:** COMMITTED, not merged or deployed (2026-11-13). Owner committed `5e5cc6b` on `fix/q142-retire-mimo` (16 files, +205/-89, base `ad26650`). Codex PASS msg_13f805cb4d00, no findings; follow-up: the `NONPROMPT_CONFIG_SHA256` re-pin (`tests/test_orchestrator_prompt_source.py:39`) must cover these seat and catalog changes. Evidence (Tier 2, host): routing guard 123/0; Python suite failures identical to base `ad26650` (3 derive/pin tests), plus `test_verifier_split` failing only when an ignored `verify/checkers/__pycache__/` exists (proved both ways); `verifier_manifest.py check` ok. Next: native review (blocked by `managed_assets_outdated` until the owner runs `gentle-ai sync`), merge, then deploy (`derive --apply`, V2 restart, verifier) when all sessions are idle. Was OPEN (2026-11-13), prioritised by the owner. **Source:** owner, verbatim: "p1b is delayed by mimo v2.6 flash on an advisor being excessively slow. We should look to retire this model. I believe a full review of model assignment is in the todo list but we should prioritise this now". Q103 (the full review) stays queued.
- **Pin follow-up closed (2026-11-14):** `main` baseline fixed in `338179b` (owner-committed, fast-forwarded to `main`): agent count derived from source, Q116 live-root allowlist with planted rejections, `NONPROMPT_CONFIG_SHA256` re-pinned to `3f2d23e2…` covering a3d8564, ff1af3e, Q137, Q138, Q142. Host: 1048 tests, 1 failure (`test_verifier_split`, `__pycache__` only).
- **Where it is used (source, 2026-11-13):** `advisor-integration-pre` model (`global-config/opencode.json`); `project-standards-reviewer` in `global-config/systematic.jsonc:165`; fallback entries in `global-config/rate-limit-fallback.json` (lines 247, 279, 350, 384, 669) plus its own chain at 600; Q61's provider-selected native review refuter target (planned, not live, line ~1624; check the live gentle-ai review config).
- **Owner decision (2026-11-13), verbatim:** "advisor-integration-pre should go to longcat 2.5 free (no variant) on opencode go whilst available we will need a reminder on 23/11/26 when it is likely to become available and need to be changed and project-standards-reviewer should go to muse spark 1.3 contributor (default). Simultaneously we should test Hy4 (default)on opencode go as the planner". Tier 2 reading: 23/11/26 is when the free tier is likely to end, so the seat must change again then (confirm with the owner if wrong).
- **Scope:** `advisor-integration-pre` -> `opencode-go/longcat-2.5-free`, no variant (differs from post `glm-5.3-flash`); `project-standards-reviewer` -> `opencode-go/muse-spark-1.3-contributor`, default; Planner trial -> `opencode-go/hy4`, default (from `openai/gpt-6.1-sol` `high`; a trial, revertible; Q103 already names moving the Planner off Sol). `longcat-2.5-free` and `hy4` are in the live `opencode2 models` list but have no catalog entry in `global-config/opencode.json`; add them. Branch `fix/q142-retire-mimo` from `ad26650`. **Reminder:** 2026-11-23, replace `longcat-2.5-free` on `advisor-integration-pre`.
- **Constraint:** each advisory's pre and post models differ (Q60); `advisor-integration-post` is `glm-5.3-flash` `high`, so the replacement for the pre seat cannot be `glm-5.3-flash`.
- **Description:** replace the model in every seat, remove it from fallback chains (keep the chains non-empty), drop its catalog entry if nothing else refers to it, update any verifier seat policy and tests, digest re-pin, derive, owner restart, verifier. Codex review before merge (model config consumed by every route).

### Q140. Paperclip-Orca bridge Phase 2 S4: dispatch wrapper retains only proven opencode2 masters

- **Reconciled 28/11/26 (git-checked):** DONE: `e0a81fc`, correction `ad26650` merged; native review approved.
- **COMMITTED (2026-11-13), awaiting native review, then merge:** owner commit `e0a81fc` on `feat/bridge-phase2-orca-gaps` (from `origin/main`): `scripts/dispatch-worker.sh` and new `tests/test_paperclip_orca_bridge.py`, +291/-20. Spec `docs/specs/paperclip-orca-bridge.md:285-288`. Codex: FLAWS_FOUND msg_e224b8bab90a (resolver ambiguity, no ownership gate, vacuous stub), FLAWS_FOUND msg_ce3f9edac671 (ownership fail-open, error envelopes accepted, profile matrix), PASS msg_191e00c3f011 (round 3). Tier 2 ruling: retention fails closed. Tier 2 re-ran `bash -n` and the done check (OK). Owner, verbatim: "merge will take place once review approved".
- **Assess (msg_40e12024c053):** review due, high risk (`process_boundary`, `shell_source` on `scripts/dispatch-worker.sh`), 2 paths, 311 lines, base `f859cd4`. **Owner consent (2026-11-13):** asked "Do you consent to a native review of `f859cd4..e0a81fc` (bridge S4) on the S4 master?"; owner, verbatim: "Yes". Review dispatched `ctx_79cf0e2624fa`.
- **Review round 1 (2026-11-13):** lineage `review-538f7345fab4d86c` reached `correction_required` (refuter CRITICAL R3-001 two-line stdout, R4-1 retain failure under `set -e` loses a running worker). Tier 2 replies timed out at the worker; its correction (one JSON receipt on stdout, id on stderr, retain failure a warning with exit 0) was read and accepted by Tier 2; `bash -n` and the done check re-run OK. Owner committed it as `ad26650`. Review resumed on `ad26650` (`ctx_cda599480f64`).
- **APPROVED (2026-11-13):** lineage `review-538f7345fab4d86c` approved and acknowledged on `ad26650` (base `f859cd4`, 2 paths, 327 lines, high), consumed `sha256:c499277e2a6919771352929174ddc4df0cc8512afebbeb6ed3876aca5a1709da` (msg_abde645c1280). Ready to merge (owner). Advisories (non-blocking): R3-002, R3-007, R4-2 already resolved by the correction; R3-003 receipt validation hard-fails with no receipt; R3-004 strict ownership may leave a reused master unretained if worker-list lags; R3-005 codex/claude2 terminals get a misleading "profile unresolved" note; R3-006 test helper `run` shadows `TestCase.run`; R4-3 receipt-shape drift fails every dispatch; R4-4 pre-existing retry double-dispatch when retain fails. Follow-up candidates: R3-005, R3-006.
- **MERGED (2026-11-13):** owner fast-forwarded `main` to `ad26650` and pushed ("Done"). Next: S5, S6; follow-ups R3-005, R3-006.
- **Superseded next step:** native review assess on `e0a81fc` (consent is the owner's, D37); then merge, then S5, S6. Interim: until merged, Tier 2 retains masters by hand after dispatch (hypothesis: an unretained master was closed by `release-settled-workers.py`, losing the P1b master `term_594b1b21`).

### Q138. Remove PM advisor dispatch: the Planner lane owns advice
- **IMPLEMENTED, Codex PASS (2026-11-13), awaiting owner commit:** uncommitted on `fix/q138-pm-advisor-removal` (from `81b9482`). PM, `gentle-orchestrator` and `frontend-dev-premium` cannot resolve allow or ask for any `advisor-*`; verifier `advisorDispatchers` = {planner} and rejects ask too; docs name the Planner; `ce:review` stays with its route owner. Rounds: Codex msg_e7bce3db216e (ce:review wording), owner widening (orchestrator), msg_a568110a6c7c (F1 premium, F2 ask); final recheck PASS msg_b03d715cf525. Pin `dee89ed8…86f6`. Optional follow-up: tighten Planner assertions at `tests/test_advisor_checker_policy.py:127,185`. **Committed** by owner as `1bdf0cc`. Assess (msg_eee6477be976): high risk (`process_boundary`, `shell_source` on `verify-workflow.sh`), review due, 15 paths, 416 lines (16 over budget, mostly tests; kept as one unit). **Owner consent (2026-11-13):** asked "Do you consent to a native review of `81b9482..1bdf0cc` (Q138) on the Q138 master?"; owner, verbatim: "Yes". **Native review (2026-11-13):** first lens dispatch failed `binding_mismatch` (worktree created after the last server start, so the sandbox `.git` grant did not cover it); owner restarted `secure-opencode-v2.service`; lineage `review-8da8d0fd1b009b65` resumed and APPROVED (msg_040d32e833a8), consumed revision `sha256:36551f1cc4661e03497974a2742f735d07864b58d0c0b00fda3c4777b9f9ebea`, authority burned. Reviewed boundary `1bdf0cc`. Advisories (non-blocking, follow-up candidates): R3-001 the ask-rejecting check fails the verifier for any deployed agent resolving ask on an advisor; R3-002 post-code advice may lack a dispatcher on a PM closure path that skips the Planner; R3-003 misnamed `test_wildcard_ask_does_not_grant_advisor_dispatch`; R3-004 weak `test_missing_verifier_line_is_reported` control; R4-1 no degraded dispatch path besides the Planner (accepted consequence of the owner decision). Ready to merge.
- **Status:** DONE (merged workflow `f859cd4`; status corrected 2026-11-18 by the Q125 drift check). Was: PLANNED (2026-11-12). **Source:** owner, during the Q137 fix round.
- **Evidence:** the Q137 fix-round PM called `advisor-security-pre` directly (permitted: `pm-odd` and `pm-systematic` allow all ten `advisor-*-pre/post` in source and live V2 `opencode.json`). Owner, verbatim: "the pm does not need permissions to call the advisors as this is done by the planner" and "the reference to pm.being responsible is stale as planner lane is active already". `WORKFLOW.md:579` (and the matching post-code bullet near :621) still says the PM dispatches post-code advisors "until the planned Planner integration is active".
- **Description:** remove the `advisor-*` allows from the `pm-odd` and `pm-systematic` task maps (keep `planner` allowed); rewrite the stale WORKFLOW.md PM-advisor text to state the Planner owns pre- and post-code advice; align the route skills, the guard's `ROUTE_STAGES` and any verifier check that expects PM advisor access. Test first: a test that fails while a PM can dispatch an advisor, with a positive control that the Planner still can.
- **Risk:** permission and contract change (WORKFLOW.md, `global-config/opencode.json`); Codex review with SECURITY before merge.
- **Owner decision (2026-11-12):** asked "Should the orchestrator's advisor permissions also go, so that only the Planner can call advisors?" (Codex msg_e7bce3db216e: `gentle-orchestrator` still allows ten advisors at `global-config/opencode.json:843-852` and is exempt in `advisorDispatchers`, `check-runtime-agents.cjs:1837`); owner, verbatim: "Yes these should be removed also". Scope widened: the Planner is the only advisor dispatcher.

### Q137. Unhide the PM writers (odd-apply, gentle-ai-worker, gentle-ai-worker-local) on V2
- **COMMITTED AND MERGED (2026-11-12):** owner commit `81d5296`, merged to `main` as `81b9482` (with Q135 as `2c8e33d`) and pushed. `test_verifier_split` passes after removing `verify/checkers/__pycache__` (27 tests OK, owner run), confirming the fourth failure was environmental. **DEPLOYED (2026-11-12):** owner reverted the sandbox `gate-scratch` profile and launcher edits, ran `derive --apply` from `main` `81b9482` and restarted `secure-opencode-v2.service` (active). Re-run dry run shows no drift; live writers visible and `frontend-dev` task `*` is `deny`. Q102 P1b and P1c are unblocked.
- **Implemented, Codex PASS (2026-11-12):** originally uncommitted on `fix/q137-unhide-pm-writers` (from `f1cbf3c`): `global-config/opencode.json` unhides `odd-apply`, `gentle-ai-worker`, `gentle-ai-worker-local`, `frontend-apply`, `frontend-apply-local`; new `tests/test_pm_writer_visibility.py`. Codex FLAWS_FOUND (msg_4fd393093ce1, SECURITY HIGH): unhiding exposed the PM-only writers to task-capable non-PMs (no top-level task rule; `frontend-dev`, `frontend-apply`, `frontend-apply-local`, `jd-fix-agent`, `vision` had no `*` deny). Fix round (msg_cb1c7385722a, direct `general` writer under the P1a/Q135 exception, owner approved its `sandbox_apply`) added `"*": "deny"` to those five task maps and a non-PM deny invariant with positive controls; RED on the ten agent/writer pairs, then 10 tests OK. Codex re-review PASS (msg_7efc665145a7): all 12 task-capable non-PMs deny both writers. Full suite: the 3 known main failures plus `test_verifier_split`, attributed by the master to stray `verify/checkers/__pycache__` files (hypothesis, unconfirmed). `NONPROMPT_CONFIG_SHA256` re-pin candidate is now `f385976bd9cc1a1e0f12adfbaec1bcc979b21fe2e256722a39186e502f77d12c`. Deploy batched with Q135.
- **Status:** DONE (merged workflow `81b9482`; status corrected 2026-11-18 by the Q125 drift check). Was: PLANNED (2026-11-11). Blocks Q102 P1b and P1c, and every pm-odd or pm-systematic unit that needs a writer.
- **Evidence:** the Q102 P1a fix-round PM (`ses_e3316e49affe9u6mtjEMx4bamm`, msg_a2ef370821fa) could dispatch only advisors, `explore`, `gentle-ai-verify*` and `planner`. The live V2 `opencode.json` and `global-config/opencode.json` both set `hidden: true` on `odd-apply`, `gentle-ai-worker` and `gentle-ai-worker-local`, while `pm-odd`'s task permission allows all three. A hidden agent cannot be dispatched by name; this is the defect Q105 fixed for the Planner. Permissions are unchanged: `gentle-orchestrator` keeps `deny` on `odd-apply` and `gentle-ai-worker`, and the routing guard still flags non-PM dispatchers.
- **Interim (Tier 2, 2026-11-11):** one direct `general` writer authorised for the P1a B1/B2 fix round only (WORKFLOW.md:146 tiny-fix path), with Planner Gate 2 and a Codex recheck; it is recorded as an exception in the Q102 P1 tracker Log.
- **Description:** set `hidden: false` (or drop the key) for the three writers in `global-config/opencode.json`, with a test that fails while any PM-dispatchable writer is hidden (positive control: the current file fails). Then the digest re-pin, `derive --apply`, an owner restart of `secure-opencode-v2.service`, and a readback of the live root. Check whether other PM-only subagents are hidden too. Codex review before merge (it changes a permission-bearing config).

### Q136. OpenCode V2 2.2.7 breaks OpenChamber: API moved under /api

- **Reconciled 28/11/26 (git-checked):** OBSOLETE: V2 2.3.2 live with OpenChamber pinned (`eb3abc0`).
- **Status:** OPEN (found 2026-11-11). **Source:** owner upgrade 2.2.5 -> 2.2.7.
- **OpenChamber 2.7.1 (checked 2026-11-13, static only):** the npm package `@openchamber/web@2.7.1` (published 2026-11-12) depends on `@opencode/client` and `@opencode/schema` 2.2.7, calls the `/api` layout (`/api/info`, `/api/session`; `server/index.js:1546`, `server/lib/opencode/compatibility.js` falls back to `/global/health` only for legacy) and sets `MINIMUM_OPENCODE_VERSION = '2.2.4'`. Live V2 OpenChamber is 2.5.3 (`~/.local/share/opencode-v2/openchamber`, run by `openchamber-secure-v2.service`); the bun-global 1.24.2 is the old V1 copy. Not run against 2.2.7; 2.5.3 to 2.7.1 is a minor upgrade. Before any upgrade: audit our own V2 HTTP callers (the Q136 follow-up) and upgrade OpenChamber and OpenCode together with backups.
- **ROLLED BACK (2026-11-11):** owner restored 2.2.5 from `prefix.bak-2.2.5`; preflight no failing check (`v2 version: 2.2.5, exact pin`); owner confirms OpenChamber works again.
- **Evidence:** on 2.2.7 `/api/session` returns JSON while `/session`, `/config` and `/global/health` return the bundled web app (HTML, 200); `opencode2 serve --help` reads "Start the v2 API and web server" and has no API path flag. OpenChamber 2.5.3 attaches but gets HTML for every call, so it cannot list or start sessions. OpenChamber 2.5.3, 2.7.0 (latest) and 2.7.1-canary.20261111.16 all hardcode the prefix to `''` (`server/lib/opencode/network-runtime.js` `detectOpenCodeApiPrefix`) and ignore `OPENCODE_API_PREFIX` ("Ignoring configured OpenCode API prefix; API runs at root."), so no OpenChamber upgrade fixes it.
- **Description:** hold V2 at 2.2.5 (backup `prefix.bak-2.2.5`; 2.2.7 install kept as `prefix.broken-2.2.7`) until OpenChamber supports the /api layout; also audit our own callers of the V2 HTTP API (permission detector, `v2-plugin-autoupdate.py --server`) before any later bump. Side test 2026-11-11 (isolated prefix, port 4199): 2.2.6 already has the same layout (`/session`, `/config`, `/global/health` return HTML; `/api/session` returns JSON 401), so 2.2.5 is the last version OpenChamber can drive.

### Q107. The reviewer relay must accept a new worktree root without a broker restart
- **Status:** DONE (2026-11-08; sandbox `master` `0479721`; native review APPROVED, range `4d32ff7..5bc893c`, non-blocking advisories: resilience 3, reliability 6; installed on V2).
- **Prerequisites:** none. Blocks unattended native review of any unit built in a new worktree or clone.
- **Source:** owner, 2026-11-07.
- **Description:** `selectCanonicalSessionRoot` (`opencode/plugins/lib/reviewer-relay-core.ts`) requires the
  session directory to equal an entry of the broker's `policy.projects` exactly. The broker reads
  `BROKER_PROJECTS` once at startup, so every new worktree or clone needs a `broker.env` edit and a
  broker restart before `asi-review-*` lanes will run (first seen on `pm-only-clone`,
  lineage `review-b1e6b2465aac8e7f`). Remove the per-review owner step: accept a canonical worktree
  whose git common dir resolves to a registered project's repository (decide by git common dir, never by
  path prefix), or add an owner-only broker reload that needs no restart. Keep fail-closed refusal for
  anything that does not resolve to a registered project. Tests: a linked worktree of a registered project
  is accepted; an unregistered repo, a symlinked path and a path-prefix lookalike are refused.
- **Finding 2026-11-07 (PM-only review, lineage `review-b1e6b2465aac8e7f`):** with the clone allowlisted, the
  relay root check passes (`sessionRoot=.../worktrees/workflow_optimisation/pm-only-clone`,
  `serverRoot=.../ai-workspace/workflow_optimisation`), yet every lens fails
  `binding_mismatch: Task repository context does not match the repository and binding it commits to`.
  Destroying (`gentle-ai review abandon`) and re-creating the lineage reproduces it byte-identically
  (`rctx3_o6Uze1QNfWEdGK6`, revision `sha256:2fe8525e...`), so the cause is not a stale context. Probes (outside the sandbox, as the owner, 2026-11-07): the real
  binding is accepted by `gentle-ai review opencode-transport` from BOTH the clone and the main repo, with
  byte-identical 87,514-byte materializations, and both reach the result-admissibility stage; so cwd, the
  lineage and the transport plugin (only one is loaded) are not the discriminator. The probe stored one
  rejected payload under the clone's `.git/gentle-ai/rejected-results/` (revision and state unchanged).
  **Confirmed 2026-11-07 (strace inside `nono run` with the V2 profile, relay env and relay contract):**
  (1) the `.git/gentle-ai` read-write grant cleared `binding_mismatch`; (2) the transport then fails on
  `mkdirat(<repo>/.git/.gentle-ai-frozen-git-<random>) = EACCES` (a hard-coded temp directory in the git dir, no
  override found), so it needs write on `.git` itself; granting the clone's whole `.git` makes the first frame a
  `prompt`, while `objects` or `index` alone do not. The sandbox profile grants `<root>/.git` read-write per
  registered repo (hooks and config included) and only read on `worktrees/`.
  **Timing (tested with controls):** a glob grant `.../*/*/.git` covers worktrees that existed when the sandbox
  started and NOT ones created after, so any `.git` grant under `worktrees/` needs a server restart per new
  worktree. Write on a worktree `.git` also lets a sandboxed agent set `core.hooksPath`/`core.fsmonitor` or add a
  hook that runs on the host the next time non-broker git runs there (the broker's own host git overrides these
  with `-c`; Orca, codegraph-ensure and the owner's git do not). Owner decision pending (grant vs review at merge-back).

### Q94. Claude Agent seat trial on V2 (spec advisors, Argon pre-code seats)

- **Reconciled 28/11/26 (git-checked):** OBSOLETE: seats re-set by `6e8f9d9`, `97578a8`, `2862c3b`.
- **Status:** Claude seats REVERTED at source (owner, 2026-11-01), uncommitted, NOT DEPLOYED. The trial was too
  costly: opencode replays its history into a fresh Claude session when a `context`-hook plugin (Magic Context)
  changes it, so the planner rewrote its whole conversation to the 1h cache on every call (Opus: 14 calls, 1.77M
  written, 0.63M read, 26% hit; Sonnet orchestrator 92% hit but ~133k tokens per call). Reverted: orchestrator
  `opencode-go/deepseek-v4.1-flash`, planner `openai/gpt-6.1-sol` high (its explore lane is `explore` again,
  `planner-explore` removed), both PMs `opencode-go/muse-spark-1.3-contributor` (PM/writer independence
  restored, waiver dropped), `gentle-ai-verify-routine` `opencode-go/claude-haiku-5-5`, the three `claude-agent`
  fallback chains removed. KEPT: `advisor-spec-pre`/`-post` (Sol high, compulsory for the planner) with
  `advisor-spec-evidence`, and the Argon pre-code seats. Open: derive `--apply`, owner restart, V2 verifier run.
  Next: explore running Claude Code beside OpenCode (Orca) instead of the provider.
  Sol de-concentration (owner, 2026-11-01): planner stays on Sol (the gate verdicts); `advisor-spec-pre`/`-post` moved
  to `google/gemini-4-argon` (no tools, gather through `advisor-gemini-evidence`; `advisor-spec-evidence` removed);
  `gentle-ai-verify` (high-risk tier) moved to `opencode-go/grok-4.7` high (same model as the native refuter). Side
  effects: the Astra escalation alias for the verifier and spec advisors no longer derives (it follows Sol seats), and
  the PM task maps still list `gentle-ai-verify-astra`, now a permission for an agent that does not exist. Spec
  advisors now spend Google API credits on every code unit. Not deployed.
  Original trial (2026-10-31): orchestrator `claude-agent/sonnet` medium, planner `claude-agent/opus` high,
  `planner-explore` `claude-agent/haiku` low, PMs on DeepSeek, routine verifier on luna.
- **Prerequisites:** the S17 sandbox patch installed by the owner (`docs/proposals-claude-agent-provider.patch`).
- **Decisions:** model ids are the Claude Code aliases `claude-agent/sonnet|opus|haiku`, effort is the
  variant (`low|medium|high|xhigh|max`); upstream docs `services/www/src/docs/content/claude-agent.mdx`.
  The owner waives the advisor-subagent gate for this change (Claude Code advisor used instead) and
  accepted the PM/writer independence loss on the DeepSeek PMs; reverted 2026-11-01 (usage), see Status.
- **Verified 2026-11-01:** V2 accepts `claude-agent/<alias>` plus `variant` (stored session model
  `{"id":"sonnet","providerID":"claude-agent","variant":"medium"}`; transcripts show `claude-sonnet-5-5`). The login
  expired because the nono profile does not allow `platform.claude.com` (OAuth refresh).
- **Known cost of the revert:** the planner and `advisor-spec-pre`/`-post` are all on Sol, which weakens the
  spec advisors' independence; consider moving them to another family.

### Q95. V2 documentation refresh and operations runbook
- **Status:** DONE at source (2026-11-01); commit `6a81091` for this docs unit. Two commits make
  up the work: `1b302ec` (the operations runbook, committed) and this stale-V1-text removal.
- **Prerequisites:** none; the cutover is executed (`HANDOFF.md`).
- **Description:** add the canonical operating guide `docs/upgrades/opencode-v2-operations.md` for the
  live install, and remove the V1-era claims that contradict `HANDOFF.md` from
  `docs/upgrades/opencode-v2-cutover.md`, `docs/PLAN.md`, `docs/ADVISOR-HANDOFF.md`, this queue and the
  `host-sandbox-integration-v*.md` notes. V1 statements are kept where they remain true of V1 and now
  point at the V2 step (`derive --apply`, then restart).
- **Resolved sub-item:** `odd/tasks/opencode-v2-phase-a.md` T1 now records `eb4a633` as committed; the sandbox refuses plan-root edits (`PLAN_ROOT_PROTECTED`), so the one-line correction went through `host_plan_write` and is committed as `797b9ad`.
- **Open after this unit:** the section-10 paid proof (Q44), the manual gates and the owner actions
  listed in `HANDOFF.md` ("Not done").

### Q96. WORKFLOW.md V2 wording (owner decision)
- **Status:** DONE at source (2026-11-01; owner approved the exact wording); commit `2ec5e30`.
- **Prerequisites:** an owner decision on the wording, native review of the change, and explicit
  handling of the health-plugin digest pin (`scripts/verifier_manifest.py update`, then
  `derive --apply`). `WORKFLOW.md` and `CLAUDE.md` are normative text: this item records the work, it
  does not authorize the edits.
- **Source:** this queue (Q45 folded here) and `docs/upgrades/opencode-v2-operations.md`
  ("Older text in this repository describes the V1 deployment model").
- **Description:** the V1-only normative text that the operations runbook already overrides for V2:
  - `WORKFLOW.md:26` — the activation restart list names `sandbox-broker.service` and
    `secure-opencode.service` but not `secure-opencode-v2.service`.
  - `WORKFLOW.md:216` — the `asi-review-*` relay is described as the OpenCode V1 v8 transport.
  - `WORKFLOW.md:411-429` and `:501-509` — deployment is described as the verifier mirror, which is
    V1 only; V2 needs `derive --apply`.
  - `CLAUDE.md:52-57`, `:96-98` — the mirror model, live paths and service units are V1 only. (`:75` is correct as written; see below.)
  - Changed: WORKFLOW.md activation list, relay wording, deployment step 3, digest item 5, and after-updates note; CLAUDE.md source→deploy model, digest deployment, and restart units.
  - `CLAUDE.md:75` was verified correct and left unchanged; `global-config/plugins/systematic-routing-guard.ts:232-238` confirms the routing-keys path is outside the V2 data root.

### Q100. host_plan_archive permission coverage
- **Status:** DONE (owner-authorized, 2026-11-04); unit q100-host-plan-archive-permission-u1, T1; Gate 2 PASS; implementation commit `3992ba0`; host proof recorded.
- **Prerequisites:** none.
- **Source:** `odd/tasks/q100-host-plan-archive-permission.md` T1; owner decisions 2026-11-04.
- **Description:** a new host tool shipped without a permission rule, so `derive-v2-config.py` refuses and the V2 root cannot be derived. Add global `deny` and `gentle-orchestrator` `allow`. Permission coverage only; no archive invocation or deployment.
- **Deferred:** overlay authorization-text alignment is separate follow-up, not this implementation; routing-guard archive parity stays later work.

### Q131. Advisors off Google models (owner, 2026-11-08)
- **Owner decision (2026-11-10):** keep the non-advisor OpenRouter Google fallbacks (item 9). Owner answers 2026-11-10, verbatim: "1. No 2. Before apply 3. Yes approve both 4. Yes 5. Yes after review and when all sessions are idle 6. Discard  7. Yes 8. Yes allow, does not need to ask, 9. Keep them 10. Ultimately should be a user service 11. Yes"
- **Status:** DONE AND DEPLOYED (2026-11-09). Merged to `main` (`54115d5`, checker fix `11714aa`); owner ran `derive --apply` and restarted `secure-opencode-v2.service`; verified live in the V2 root: no agent on a `google/` model, no `advisor-gemini-*` agent, every pre/post pair differs, `advisor-evidence` on `opencode-go/qwen3.8-flash`. Codex review: F1 (checker false failures on omitted `ctx_memory`) PASS, F3 (docs naming the tool-less seats) PASS, F2 (evidence-dispatch deny rule and a stale positive control that would have failed the full checker) PASS at the final recheck. The whole-checker integration test was executed by the coordinator on the host (`SYSTEMATIC_NODE_MODULES=~/.config/opencode/node_modules`, 2/2 OK); the worker sandbox could not run it, so it needs that variable or it skips. Native review not run (deletion-driven size exception: 491, 638 and 209 authored lines). Not covered: OpenRouter `~google/gemini-flash-latest` fallbacks on non-advisor agents remain by a documented non-goal, so Google quota can still be drawn through them.
- **Prerequisites:** none.
- **Source:** `d0c4a76`; `tests/test_advisor_models_off_google.py`.
- **Description:** no agent uses a `google/` model; all six advisor pre/post pairs differ and are pinned by `tests/test_advisor_models_off_google.py` with positive controls; `advisor-gemini-pre`/`-post` removed and `advisor-gemini-evidence` renamed to `advisor-evidence` (`opencode-go/qwen3.8-flash`); Planner-prompt and task permissions, `rate-limit-fallback.json`, `verify/30-recover-config.sh`, `verify/checkers/check-runtime-agents.cjs` and the verifier manifest updated. Open follow-up: `chore/q128-pm-handoff-skill` also re-pins the manifest, so after rebasing on it `python3 scripts/verifier_manifest.py update` must be re-run.

### Q133. Claude Code model routing and Fable advisor trial (owner, 2026-11-10)

- **Reconciled 28/11/26 (git-checked):** DONE: applied 2026-11-10; Fable trial superseded by Q147.
- **Status:** APPLIED to `~/.claude` (2026-11-10) by change sets `changesets/claude-model-routing` (7 ops) and `changesets/claude-fable-advisor-trial` (1 op); journals under `backups/changesets/`. Takes effect in a new Claude Code session. Trial measurement OPEN.
- **Prerequisites:** none. Deadline: Fable 5.2 leaves the plan on 2026-11-17 (API only after that).
- **Source:** owner direction 2026-11-10; https://claude.dev/blog/which-claude-model-should-you-build-with/ .
- **Description:** Opus 5.5 main agent at `effortLevel: medium`; user-level `Explore` pinned to Haiku 5.5 (the built-in Explore now runs on the session model); `coordinator` (Haiku, reads Orca state) and `implementer` (Sonnet 5.5, well-scoped units outside OpenCode projects) agents; `rules/advisor.md` cut to three triggers (stuck, genuine plan discrepancy, final acceptance of a big change); `advisorModel: claude-fable-5-2` in the separate trial set. Supersedes the content of `changesets/claude-advisor-triggers` (its revert now reports drift, by design).
- **Trial:** per session record `/usage` at start and end, advisor call count, context size at each call, and whether the advice changed a decision; compare with a few days of Opus 5.5 at `high` without an advisor. Article baseline: Opus 5.5 `high` + Fable 5.1 advisor was +1.7 points for about 2.1x cost.
- **On 2026-11-17:** revert the trial set (`python3 scripts/changeset.py revert --journal <trial journal> --journal-root backups/changesets`), unless the owner decides to pay API credits for Fable.
- **Follow-up:** `CLAUDE.md` and `roles/tier-2.md` still say Claude Code writes no code; amend to allow implementation through the `implementer` agent outside OpenCode projects (protected-path check first).

### Q135. Allow `host_review_acknowledge_approved` for the orchestrator and both PMs (owner, 2026-11-10)

- **Reconciled 28/11/26 (git-checked):** DONE: merged to main (`c85c75c`).
- **Finding (2026-11-10):** the grant is ALREADY live: `global-config/opencode.json` on `main` has `host_review_acknowledge_approved: allow` for all three agents (derive printed the warnings). Remaining: confirm every other agent resolves to deny, add the pinning test with a positive control, and update `WORKFLOW.md`.
- **Status:** COMMITTED, under native review (2026-11-12). Owner commit `c85c75c` on `feat/q135-ack-grant-pin` (five paths: test, checker, verifier entry, pin, WORKFLOW.md); Codex Tier 4 PASS (msg_5d22e2050e77, both advisor CRITICALs refuted at `check-runtime-agents.cjs:1067-1093`). The PM could not reach a writer (Q137), so one direct `general` writer was sanctioned as an exception. Assess: high risk (`process_boundary`, `shell_source` on `verify-workflow.sh`), review due. **Owner consent (2026-11-12):** asked "Do you consent to a native review of `df32ad0..c85c75c` (Q135) on the Q135 master?"; owner, verbatim: "Yes granted". The review tooling widened the candidate to `df32ad0..970a501` (adding the tracker document `odd/tasks/q135-ack-grant-pin.md`, because there is no head selector), so START was not run. **Owner consent (2026-11-12):** asked "Do you consent to the widened native review of `df32ad0..970a501` (Q135 plus its tracker document)?"; owner, verbatim: "Yes". **Native review (2026-11-12):** APPROVED on `df32ad0..970a501`, lineage `review-f0b965c39bb70244`, consumed revision `sha256:d1995d99da7cf5f573c57443ccdb13ba8e4d6b0d23cd4b7656e7ce48cc868406`, authority burned (msg_d350e5adc914). Four lenses; `review-risk` found nothing; eight informational advisories on `tests/test_acknowledge_grant_pin.py` (R2 unused `runtime` param and dunder `__setitem__`; R3 non-empty-only controls at :126/:140 and skip-not-green at :50-51; R4 redundant subprocesses, unguarded loader, skip visibility), non-blocking, follow-up candidates. Reviewed boundary is `970a501`; the master's tracker commit `eff37f0` (r6) is outside the review. Ready to merge. Deploy is batched with Q137 (merge, `derive --apply`, restart). Carried from the Q105 note (owner, 2026-11-07); Q105 itself changed no permissions.
- **Prerequisites:** Q105 merged (same file, `global-config/opencode.json`).
- **Source:** Owner answers 2026-11-10, verbatim: "1. No 2. Before apply 3. Yes approve both 4. Yes 5. Yes after review and when all sessions are idle 6. Discard  7. Yes 8. Yes allow, does not need to ask, 9. Keep them 10. Ultimately should be a user service 11. Yes" (item 8).
- **Description:** set `host_review_acknowledge_approved` to `allow` for `gentle-orchestrator`, `pm-odd` and `pm-systematic`, with no ask; keep the global default `deny` for every other agent. Update `WORKFLOW.md`, the pinning tests (positive control: another agent with the grant fails) and the verifier checker in the same commit; re-pin the manifest.
- **Risk:** item 2 (permissions). Codex review with a SECURITY section before merge.


- Review follow-up on the plugin load check (old items 1–2): `71a2eb3` (`d85ca4a` introduced the
  check); native review `review-10d26170c9d40efc` approved and acknowledged.
- Guard deploy (old item 3): the guard is live and warn-only (history "Deploy note"); the
  verifier mirror and restart for the advisor registration remain in Q01.
- Advisor registration: `5c41a4f`, `844d759`, `c01a73f`, `c5a326b`, `8570dc6`; verification in Q01.
- Pre-code advice policy and structured test requests in `WORKFLOW.md`: `a08e447`, `812741b`;
  advisor interface contract and plan B: `2a757ab`.
- Guard stages and keys, T1–T7b, T7a-fix, T9: see `odd/tasks/routing-guard-keys.md`; native review
  `review-84383b2e59dc8844` approved and acknowledged (its findings are Q03).
- Review/advisor model assignments and follow-on fallback fixes: complete work unit, recorded in
  `odd/tasks/model-assignments.md`. Added here in Done rather than assigning a new Q-number because
  the tracked unit and its follow-ons are complete; the GPT fallback target question remains open.
- Work queue and plan created: `b0e000e`.
