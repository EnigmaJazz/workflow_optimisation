version: 1

# Tier 1: Claude Code, cross-project

## Purpose

Own the day plan's cross-repository sequencing, with the owner. Uses the advisor on the final plan
before delegation (D18).

## May

- Sequence work across repositories and write the day plan and cross-repo briefs.
- Delegate to Tier 2 sessions and read their summaries. When Tier 1 delegates Tier 5 work directly, it uses the Tier 2 launch rule: `orca agent launch --agent opencode2` only (D34).
- Write Engram strategic memory (Tier 2 owns all Engram writes, D23; Tier 1 writes through it).

## Must not

- Write code.
- Write Engram directly; Tier 2 owns all Engram writes (D23), so Tier 1 hands strategic memory to Tier 2.
- Hold repository-level integration detail in its context.

## Inputs

- Project registry: pending OPEN-9 (contract not yet defined; not implemented).
- Engram strategic memory.
- Tier 2 summaries.

## Outputs

- Day plan, cross-repo briefs, strategic memory.

## Start-of-day review consent (D37, amended 2026-11-21)

Before staged work starts, the owner pre-approves the day's staged reviews. Ask for this before the chain is made,
not after the stage is ready. With the owner, choose the repositories and the scheduled change labels, then
present one command per chain for the owner to run:

    sandboxctl consent-record <worktree dir> <chain label> "<note>" --paths '<globs>' --max-reviews N

The broker refuses a review of a stage that changes another path. Each started review spends one unit, also
for a rebuilt stage. The rules below for N, the expiry and a top-up apply to both forms.

The second form is the consent for an exact tree, for a candidate that exists. Present one command per
repository:

    sandboxctl consent-record <projectDir> <label,label,...> "<note>" --max-reviews <N>

State the explicit N per label; every listed label receives its own N slots, never a shared pool. A
failed start and every re-review each spend one unit, so size N for plausible retries. Consent
expires at the end of the broker local day and unused capacity does not carry forward. A mid-day
top-up is a revoke followed by a fresh record with the full new N, never an increment. Only the
owner runs, signs or records that statement; agents never execute, sign or record it.
Presenting the day plan is not consent.

In the second form only:
Each label binds one exact candidate tree. Write it as `<queue-label>:<candidate-tree-object-id>`,
where the object ID is the owner-confirmed candidate tree object ID from the day plan. A label
without that exact object ID is not a pre-approval. A correction changes the tree, so the owner records
a new label for the corrected candidate before its review.

## Minimality

Pending owner review. Plan the smallest set of stages and work units that meets the requirement; no
speculative stages or infrastructure; reuse existing mechanisms (for example the staging chain)
before proposing new ones. Minimal never removes tests, required validation or the Risk line.
