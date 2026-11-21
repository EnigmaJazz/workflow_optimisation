# Q108 — Opus acceptance check (advisor ladder step 1, 2026-11-21; verbatim)

**Verdict: LOCK WITH AMENDMENTS.** The design itself holds up. The spec has to settle the eight points listed at the end. The judgement's facts were correct, apart from the refusal wording in Q2.

**Q1. Which consent-store invariants the budget breaks, and the least invasive fix**
- **One consumption per arm** (`review-consent.ts:777`, `consumedPerArm(...) <= 1`). The reload check treats a second CONSUMED in the same arm as corruption, and `appendConsumptionEvent` (1049-1062) finds a reservation by `(arm, chainID)` and allows one terminal event per arm. With a budget, a second start in the same arm fails that check. A correction re-review on the same chain would also match the wrong reservation. Fix: add a `slot` number (1..N) to RESERVED and its terminal event, and allow one terminal event per `(arm, slot)`. Old events with no slot count as slot 1.
- **Where the budget is stored.** Put `maxReviews` on the RECORDED event, so each arm carries its own budget; if it is absent the budget is 1 (today's behaviour). Keep `consumedAt` as the "spent" marker, but set it only when the last slot is reserved. Then `consentActive`, the duplicate-active refusal and re-arm all keep working unchanged.
- **Owner proof.** The proof is a signature over the operation and its payload (`consentProofFields`, 1117). The budget is not in it today, so it must be added. With no budget, the signed input must stay byte-identical to today.
- **Legacy versus Q162 records.** Only label-only (chain) records get a budget. `--max-reviews` together with `--commit` or `--branch` must be refused with a typed error, and the direct-commit path (`reserveDirectReviewConsent`) stays single-shot.
- **Command-line parsing.** The note is variadic, and every token except `--commit` and `--branch` becomes note text. Today `--max-reviews 5` would silently become part of the note and record a budget of 1. It must be parsed as a flag, checked against a ceiling, and shown in the confirmation prompt.

**Q2. Do the judgement's facts hold in the code?** Yes, with two corrections:
- **Labels and arms:** confirmed. `chainCreate` is an agent operation (`role-policy.ts:183`), the label is written once (`staging-chain.ts:82-88`), and one arm funds one start.
- **There is no "refusal" today.** When no consent matches, `reserveConsentForReviewStart` returns `undefined` and the review continues on the interactive prompt path (`sdd-service.ts:486-520`). So the planned test "an unlabelled chain is refused" is wrong unless Q173 turns this into a typed `CONSENT_*` refusal.
- **Agents can still self-grant.** A `consent` value supplied by the caller is forwarded as-is when there is no reservation (`sdd-service.ts:818-822`). That is why the unit must come after Q173.
- **Correction re-reviews:** confirmed that they spend consent. `reviewStart` accepts `--lineage` (`sdd-runtime.ts:1274`) and the reserve step ignores it, so every re-review costs a unit.
- **"Status" means `consent-list`**, which is owner-only. Agents cannot check how much budget is left.

**Q3. Is there a simpler route?** No. Re-recording an active record is refused (`CONSENT_DUPLICATE_ACTIVE`, 831-835), so one statement cannot pre-load several arms. Per-chain sub-labels (`q108-a`, `q108-b`) would solve split chains but not re-reviews on the same chain, because a chain's label is fixed at creation. The sandbox unit is needed.

**Q4. Amendments the Codex spec must settle**
1. **Race on the last unit:** the budget check and the slot assignment happen inside the existing synchronous reserve step, so exactly one start wins. The loser follows the Q173 outcome. Test this.
2. **No refunds:** CONSUME_FAILED and the moved-HEAD failure still use up a unit. Say so, so the owner sizes N with that in mind.
3. **Correction cycles:** every re-review start on the same lineage costs one unit. There is no free same-lineage continuation.
4. **Day boundary:** the day is the broker's local time zone (`localDayKey` / `endOfLocalDay`). Unused budget is lost at day end. A start reserved just before midnight finalizes under its reservation's day. The next morning's statement re-records the expired record as a new arm with a new N.
5. **Mid-day top-up:** recording again while budget remains is refused. The route is revoke then record, which opens a new arm with a full N. State whether that is intended.
6. **Default and ceiling:** no flag means 1 (byte-compatible). Set a hard maximum, for example 20. The budget is per label, not shared across the labels in one statement.
7. **Rollback:** an older broker cannot load a store with more than one consumption per arm. Document this the same way Q162 did.
8. **Visibility:** `consent-list` shows, per arm, the budget, the slots used and the chain id of each spend.

### Critical Files for Implementation
- /home/james/agent-sandbox-integration/broker/src/review-consent.ts
- /home/james/agent-sandbox-integration/broker/src/sdd-service.ts
- /home/james/agent-sandbox-integration/broker/src/owner-auth.ts
- /home/james/agent-sandbox-integration/cli/sandboxctl
- /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/specs-staging/q108-judgement.md
