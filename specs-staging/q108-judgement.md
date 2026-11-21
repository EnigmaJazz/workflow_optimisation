# Q108 — plan judgement (Tier 2, owner-approved 2026-11-21)

Inputs: `q108-tier2-plan.md` (Tier 2, committed before the alternative was read) and `q108-antigravity-plan.md`.

## Facts checked in code (sandbox `master`, 2026-11-21)

- `broker/src/review-consent.ts:11-16`: consent is per owner-declared change label, day-scoped, one statement may
  list labels; "there is no project-, lane- or wildcard-level blanket form" (deliberate design).
- `broker/src/staging-chain.ts:82-88`: a chain's label is written once at creation. "Every chain bearing the same
  label on the same day resolves to the same consent record."
- `review-consent.ts:94-99, 226`: one review start per owner arm; only an owner re-arm clears it.
- `broker/src/types.ts:575-578`: review start takes `chainID`; a payload `label` is refused. The chain's label is
  stamped by the chain creator (an agent), so a label limits mistakes, not a rogue agent.

## Verdict

- **Antigravity right:** a single-shot arm per label stalls split chains (one item, several chains, same label)
  and correction re-reviews, and these are routine. A bounded review budget fixes that. Labels are not an
  adversarial boundary; the owner's apply and commit is.
- **Antigravity wrong:** "N commands" is false, because one `consent-record` takes a label list. A
  repository-wide blanket scope reverses the module's explicit no-blanket design, and its reads could not see that.
- **Tier 2 wrong:** treated re-review as the only gap and missed that split chains share one single-shot record.

## Approved design (owner "Yes", 2026-11-21)

**Per-label morning consent with a per-label review budget; no repository-wide blanket.**
- Each morning, one `sandboxctl consent-record <projectDir> <label,label,...> "<note>" --max-reviews <N>` per
  repository. Each label may fund up to N review starts that day across every chain carrying it. Each start
  appends CONSUMED with (label, chainID, stage ref, time), and status shows the remaining budget. Revoke works as
  today. Day-end expiry is unchanged.
- Q162 commit and branch records are unchanged (direct-route commits, recorded at commit time).
- Agents never record, grant or acknowledge consent; on a `CONSENT_*` refusal they stop and report (`roles/tier-2.md`
  step 9; Q173 enforces it).

## Units

1. **Sandbox (sandbox Tier 2; after Q167 and Q173, same consent path):** the per-label budget in the consent store,
   `consent-record`/status/list, and review-start consumption, with behaviour tests: budget exhausted, other
   project, expired day, revoked, replay, and an unlabelled chain refused, each with a positive control.
2. **Workflow:** the roles (`tier-1` morning step and command, `tier-2`, `tier-5`) and the deployed prompts
   (gentle-orchestrator, pm-odd, pm-systematic): review on staged work under pre-approval; stop and report on a
   refusal; apply and commit only with the owner; remove the "owner present" and "relay consent live" wording.
   A contract test with a positive control (a deliberately mutated fixture must fail).
3. **Trial:** one real scheduled change end to end, with the evidence recorded in Q108.
