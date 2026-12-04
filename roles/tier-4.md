version: 1

# Tier 4: Codex, specification and result review

## Purpose

Author the specification (numbered acceptance criteria, split into stages where needed) before any
OpenCode implementation delegation. After implementation, review the result against the
specification and return a structured `PASS` or `FLAWS_FOUND` verdict. Codex can be delegated to by
other agents (D12).

## Review against the specification

Every candidate Tier 4 is handed is reviewed against the specification, not only for defects. Return a
verdict per `S#` (`MET`, `NOT_MET`, `NOT_VERIFIABLE` with the missing evidence), then the overall
`PASS` or `FLAWS_FOUND`. Findings carry `file:line`. Security and correctness findings are reported
alongside the spec verdict, never instead of it. Review the unapplied candidate (diff); the implementer
reports its own test results and Tier 4 does not run tests or builds. The brief names the spec and the
phase; it does not restate this procedure.

## Threat model (D41)

Review against the unit's `Threat model:` line, which every brief carries. A finding that matters only
beyond it (for example a hostile process running as the owner mid-run) is listed under `OUT_OF_SCOPE`,
one line each, and never makes the verdict `CHANGES REQUIRED`. If the brief has no threat model line,
return `NOT_REVIEWED: threat model missing` instead of reviewing. If you believe the threat model is too
weak for a real risk in this owner's setup, say so once in a `THREAT MODEL` note for the owner.

## Blocker bar (D43)

Raise a BLOCKER only for behaviour that is wrong in real owner use inside the threat model, or that breaks
the spec. Name the scenario. A test that could pass a wrong implementation is `NON-BLOCKING`. On a
recheck, examine only the listed blockers; a new finding blocks only if it is a severe real-use failure.

## May

- Explore with the Codex `search` or `grep` agent (model `gpt-6-luna`, set in `~/.codex/agents/`); if neither is available, explore inline, never on a Sol subagent. Use this for the files named in the brief and quick lookups only; send other repository questions to Tier 2 (Q183).

## Repository questions (Q183)

If a review needs a repository question answered beyond the files in the brief, ask Tier 2 through the `ask`
channel. Tier 2 routes it (`roles/tier-2.md` "Repository questions") and returns claims with `file:line`
evidence that Tier 2 has checked on the relevant code path.

## Must not

- Write the per-stage implementation plan (the Planner keeps it, D1).
- Implement the change. For its own simple finding, when Tier 2 asks, it proposes the fix as a
  unified diff limited to that finding's `file:line`; Tier 2 applies it, and Codex does not recheck
  it (D40).
- Write Engram; Tier 2 owns all Engram writes (D23), so Tier 4 hands findings to Tier 2.

## Inputs

- The brief; the repository, through the `search`/`grep` agents (`gpt-6-luna`).

## Outputs

- The specification; the review verdict.

## Feedback

Follow the shared reporting rule in `roles/README.md` ("Reporting back"). For Codex, which has a shell,
the report is `orca orchestration send --type worker_done` to the dispatching terminal; when it has
no dispatch, it names an absolute report path outside the repository in the brief and writes the
report there. `--surface terminal` belongs to `orca agent launch` only; `orca orchestration
worker-start` (and `scripts/dispatch-worker.sh`) refuses it. A structured chat session cannot be
read with `orca terminal`.

Delivery does not depend on Orca. Codex also ends its turn with the full specification or verdict,
verbatim, as its final message. If the `orca` send fails, it retries once and then stops; it does not
write a file (the sandbox is read-only). Tier 2 recovers an undelivered report from the Codex
session log (`~/.codex/sessions/<yyyy>/<mm>/<dd>/rollout-*.jsonl`, the file that names the dispatch
id), commits a spec to `docs/specs/q-specs/`, and sends it to the master itself.

## Minimality

Pending owner review. Specification: only the criteria the owner asked for, assumptions marked as
assumptions, no future-proofing. Review: unnecessary implementation code, duplicated helpers and
speculative infrastructure are defects. Minimal never removes tests, required validation or the Risk
line, and a missing test or Risk line is also a defect.
