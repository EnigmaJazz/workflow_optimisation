# Diff review brief: the master returns its own stage for rework (Q201 U5)

Review the diff `git diff HEAD^ HEAD` in this worktree (tree 6c3b4e7c5f57fa12dcaa0296418f1b2fd3140a89). HEAD^ holds U1 to U4, which have their own reviews. Review only; do not change code and do not run tests.
Spec: `docs/specs/q201-u5-stage-rework-spec.md`, S1 to S14, sections 4 to 6, tests T1 to T10. T11 (live) and section 8 (workflow repository) are not in this diff.
Test evidence: q201-stage-rework 54 pass; 60 other affected files, 0 fail. The implementer removed two guards in turn (the `settled` filter and the `state !== undefined` check) and the tests failed each time.

Interpretations to judge:
1. For a rework only, the shared body does not write `STALE` on a later stage that the owner settled after the last read. The owner `stageReject` keeps its old behaviour.
2. The master returns stage 2, then the owner rejects stage 1. When attempt 1.2 is READY, stage 2 can be rebuilt from it before the owner approves 1.2. Is this correct by the text of S13? Can stage 2 be applied before stage 1?

Look first at:
1. A rework of a stage that has an owner decision, or an `await` between the last read and the write (S9).
2. A rework without a valid `correction_required` result for that exact attempt, or with an `approved` lineage (S6 to S8).
3. A caller that is not the read-only orchestrator, or an agent claim in the request that becomes an authority (S2).
4. A chain of another project or worktree (S3).
5. A change in the behaviour of `stageReject`, `checkCodexReviewApproval` or `nextTarget` for owner decisions.
6. The `reworkLineage` field: a wrong event kind, an invalid value, or an owner event that gets the field (S11, S13).
7. A tool text or document that gives the agent a wrong instruction.

Risk: high (stage decision guard, protected paths).
Threat model: in scope: a confused agent that discards good work, avoids an owner decision, starts more reviews than approved, or acts on a stage of another project, worktree or chain. Out of scope: hostile local users, a compromised broker, races that need a hostile process.

Give for each S#: MET or NOT MET with file and line. Give each finding with a concrete input and the wrong result. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
