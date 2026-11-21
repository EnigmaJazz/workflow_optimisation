# Q108 — Antigravity alternative plan (owner-pasted, 2026-11-21, argon_advisor; verbatim)

Its file reads timed out, so its claims about the code are unverified; see q108-judgement.md.

───

1. Recommended Binding Option vs. Rejected Options

Recommend: Hardened Option (b) — staged-repo-day consent[inferred].
• Binding:(repo, day, scope="staged-repo-day", max_reviews, optional note) recorded once per active repo each morning by the owner via sandboxctl consent-record, reusing Q162's append-only RECORDED/CONSUMED/REVOKED event log and day-end expiry [assumed from brief].
• Safety guardrails: (1) Matches staged reviews only (never Q162 direct host commits; never authorizes apply/commit); (2) pinned to one repo; (3) expires at day end (blocks cross-day replay); (4) finite max_reviews cap (e.g., default 10) decremented per review start, logging (consentId, chainID, stageRef, timestamp) on every CONSUMED event (bounds cost/loops); (5) revocable immediately via REVOKED; (6) broker enforces non-self-approval under Q173 [assumed from brief]. Exact-chainID P1e consent stays supported and matches first.
• Why chosen: Real security boundary is owner-gated host apply/commit (D37 #3 [assumed from brief]); staged native review is host-non-mutating. Because Tier 2 decomposes morning work into multiple <400-line chains and multiple stages [inferred], staged-repo-day avoids mid-day stalls with 1–2 morning commands.

Rejected:
• Option (a) — Morning per-change chainID label: Owner runs N commands pre-naming chains. Fails when: Tier 2 splits a morning item into 2+ chains, retries an abandoned chain, or runs multi-stage re-reviews against single-use P1e consent [inferred]. Offers weak defense against unscheduled work because agents choose stage contents/labels.
• Option (c) — repo + day + work-item prefix allowlist (e.g. Q108-*): Adds fragile naming contracts across Tiers 1/2/5 and broker (Q108 vs q108) without creating an adversarial boundary (a buggy/rogue agent can still attach unscheduled diffs under an approved prefix) [inferred].

───

2. Daily Flow Step by Step [inferred; commands/paths assumed from brief]

1. Morning (Owner + Tier 1 / Antigravity): Pick the day's work items per repo; Tier 1 outputs exact host commands for the owner.
2. Pre-approval (Owner on host): Runs sandboxctl consent-record --scope staged-repo-day --repo &lt;repo&gt; --max-reviews &lt;N&gt; --note "&lt;items&gt;" once per active repo. Broker appends RECORDED.
3. Dispatch (Tier 2 / Claude Code per repo): Checks consent availability (read-only status) before dispatching changes to Tier 5; decomposes items into <400-line work units.
4. Build & stage (Tier 5 master / pm-odd + sandbox writers): Creates staging chain and lands each stage.
5. Native review (Tier 5 PM → Broker / Tier 4): Triggers native review on each stage without pausing for the owner. Broker verifies matching chainID or active staged-repo-day grant (remaining &gt; 0, same repo, today, not revoked), appends CONSUMED(chainID, stageRef), and runs review. If missing/exhausted, broker rejects; PM stops and reports to Tier 2/owner.
6. Review result routing [inferred — verify in sdd-service.ts]: Broker persists the review artifact against the stage/chain record and returns it to pm-odd (for fix stages if needed) and Tier 2 (to compile the owner handoff).
7. Apply & commit (Owner + Tier 2): Owner inspects staged diff + review output (and can sandboxctl consent-revoke anytime), then explicitly approves host apply and commit.

───

3. Work Units in Order (each <400 authored lines) [inferred]

1. WU1 — Broker consent scope & matching (~/agent-sandbox-integration)
◦ Files ([observed via evidence_collector], internals [unverified]):broker/src/types.ts, broker/src/review-consent.ts, broker/src/sdd-service.ts (verify sdd-runtime.ts / staging-chain.ts before editing).
◦ Changes: Add staged-repo-day consent schema (repo, day, maxUses, note?); enforce staged-only predicate; precedence exact chainID → staged-repo-day; atomic budget check + CONSUMED(chainID, stageRef) append; day-expiry & REVOKED checks; reject non-owner/agent grant attempts (per Q173 [assumed from brief]).
◦ Tests (behaviour-first): (a) Multi-chain, multi-stage review consumes up to maxUses then denies; (b) cross-repo, expired-day, and revoked grants fail closed; (c) staged-repo-day denies direct-commit review (positive control: Q162 direct-commit grant succeeds on the same candidate); (d) absent consent denies and writes zero CONSUMED events (positive control: recorded grant appends CONSUMED).
2. WU2 — CLI, server wiring & docs (~/agent-sandbox-integration)
◦ Files ([observed via evidence_collector]):cli/sandboxctl, broker/src/server.ts, docs/staging/plan.md, docs/threat-model.md.
◦ Changes: Add --scope staged-repo-day --repo --max-reviews [--note] to consent-record; show remaining budget in list/status; verify consent-revoke handles new scope; document threat model.
◦ Tests: CLI-to-broker integration tests for record → consume → status → revoke → deny; invalid/missing flags rejected (positive control: valid flags record cleanly).
3. WU3 — Workflow spec, roles & deployed prompts (~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec)
◦ Files ([assumed from brief, unverified]):docs/specs/multi-tier-orchestration.md (D37/D38/D40, phase 6), docs/TODO.md (### Q108.), roles/tier-{1,2,5}.md, global-config/opencode.json.
◦ Changes: Align spec/queue/roles/prompts to staged-repo-day flow (Section 4).
◦ Tests: Contract test over global-config/opencode.json + roles/*.md asserting required stop-and-report / no-self-consent / owner-apply clauses and absence of per-stage owner-wait wording (positive control: mutated fixture with prohibited/missing clause fails the check).

───

4. Deployed Prompt & Role File Changes [unverified — inspect exact current text before editing]

• roles/tier-1.md: Replace any ad-hoc review-consent step with a mandatory morning checklist emitting sandboxctl consent-record --scope staged-repo-day --repo &lt;repo&gt; --max-reviews &lt;N> for the owner to run.
• roles/tier-2.md: Remove mid-day per-stage owner-consent pauses; add start-of-dispatch consent verification, stage review-result aggregation for owner apply/commit, and immediate escalation on missing/exhausted consent.
• roles/tier-5.md & global-config/opencode.json (gentle-orchestrator, pm-odd, pm-systematic): Remove any wording implying agents pause for owner review-consent per stage or may record/ack consent; replace with: "Run native review on each completed stage against pre-approved day consent. Never grant, record, or acknowledge consent yourself. If review is rejected for missing/exhausted consent, stop immediately and report. Never apply to host or commit."

───

5. Risks and YAGNI [inferred]

• Risks: (1) Unscheduled staged work reviewed within max_reviews (mitigated by owner gate at apply/commit + audit log + revoke); (2) mid-day budget exhaustion if max_reviews is set too low; (3) UTC vs. local-day boundary drift between owner and broker (pin explicitly to broker local date or explicit --day); (4) Q173 landing after WU1 leaving an enforcement gap (gate rollout on Q173).
• YAGNI (leave out): Mandatory cross-tier chain-prefix allowlists; multi-day or auto-renewing consent; token/dollar metering inside broker beyond max_reviews; per-file path globs; auto-apply on green review.

───

6. Contradictions with Existing Code or Docs

• Code/doc contradictions could not be verified because both evidence_collector runs hit 60s permission timeouts reading both repos.
• Two pre-implementation checks flagged from available evidence:
A. evidence_collector (ls -la) [observed]broker/src/staging-chain.ts (61 KB), sdd-runtime.ts (65 KB), server.ts (46 KB), service.ts (361 KB), and docs/threat-model.md — unmentioned in the brief; verify whether consent checks or review result storage live there.
B. [Inferred from brief] Verify whether P1e is currently single-use or multi-use per chain, and confirm roles/tier-4.md (if present) and sdd-service.ts review-artifact paths before executing WU1–WU3.
**
