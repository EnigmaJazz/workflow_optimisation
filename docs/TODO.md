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
- **V1 removal:** Q184 (inventory first; absorbs Q143).
- **After Q120 thresholds:** Q183 (repo queries to the master, routed by subscription headroom).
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

- **Owner 28/11/26:** KEEP, PARKED until the paused unrelated projects resume. The two workflow repos are only the directly linked pair; other projects are paused while the workflow is set up, and Paperclip adds value (one board, budgets and cost across projects) once several run at once.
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

- **Owner 28/11/26:** KEEP, PARKED with Q119: cross-project prioritisation matters once the paused projects resume. The per-dispatch cost record and headroom routing land first in Q120/Q183.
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

### Q184. Remove V1-specific code and checks (owner, 28/11/26)

- **Status:** PLANNED. Owner 28/11/26: "V1 work is not required now V2 is proven stable. We should look to remove anything specific to V1 as we have a known safe V2 rollback point."
- **Scope:** V1-only verifier sections and modules (the V1 runtime-agent checker, V1 HTTP `/agent` and V1 config mirror and recovery into `~/.config/opencode`), V1 branches in the dual-mode plugins, `secure-opencode.service` and `ai-proxy.service` references, V1-only tests, and docs that describe V1 as the rollback. Absorbs Q143 (cancelled) and the V1 parts of Q42, Q52, Q126.
- **First step:** an inventory of every V1-only path with its consumer, so nothing V2 depends on is removed (for example shared helpers in `verify/10-env.sh`, digest pins, `derive-v2-config.py` inputs read from V1-era files).
- **Threat model:** to be set at plan time (D41). Risk: high (verifier and plugin logic, digest pins). Route: lean, sliced under ~400 lines per unit.

### Q183. Repo queries go to the master with evidence, routed by subscription headroom (owner, 28/11/26)

- **Status:** PLANNED. Prerequisite: Q120 thresholds (baseline week ends 29/11/26).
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

### Q182. Make the lean route the deployed default (owner, 28/11/26)

Owner decision 28/11/26: lean becomes the default route. Cheap step DONE the same day: Tier 2 briefing
rule in `roles/tier-2.md` "Lean route (default)"; masters are briefed lean and opt in to
`gentle-ai-verify-lean`. The target flow removes the PM layer completely (owner 27/11/26: master plans, Tier 2/Tier 4 check,
master delegates to the worker, verify, Tier 2/Tier 4 check; Tier 1, Tier 3 and native review unchanged).
This item is the full change, planned for later, including removing the `pm-*` seats, the pm-handoff
contract and the guard's writing-specialist block that forces the `pm-odd` hop today: `WORKFLOW.md` default tiers,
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

- **Owner 28/11/26:** CANCELLED. V1 work is no longer wanted now V2 is proven stable with a known safe V2 rollback point; V2 already derives the workspace from the entry path (`verify/21-opencode-major.sh:27-36`). Master plan (lean, ~80 lines) was ready; no worker dispatched. Folded into Q184.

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

- **Owner 28/11/26:** The Gemini review lens is already active. Keep it for now: review has been out of action, so measure its real use once native review works again (Q178), then decide whether a month of reviews justifies it.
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

Closed items live in [`docs/TODO-DONE.md`](TODO-DONE.md). When an item closes, move its whole
block there under its "Done" heading.
