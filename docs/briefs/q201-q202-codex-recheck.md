# Codex recheck: corrections of the Q201 and Q202 findings

Review `git diff HEAD^ HEAD` in this worktree (HEAD^ is d402579a, the candidate that you reviewed). Review only; do not change code and do not run tests. Do not review the full candidate again.

Corrections:
1. Q201 S9, S21: `broker/src/review-clone.ts` gives the `ls-files` call a limit of 64 MiB. The test makes a clone with 2800 paths of 200 characters. It failed before the correction (RED) and passes now.
2. Q201 U5 S8: `checkStageCorrection` in `broker/src/codex-review-approval.ts` examines the records of all sessions for the exact attempt. Only a record of this session proves a correction. An `approved` or unreadable record of any session refuses. The test failed before the correction and passes now.
3. Q201 S20: the spec now has the lowercase code. All other capture codes have this form.

Decisions of Tier 2:
- The same chain label shares one path consent. This is the literal S17 rule, and the review limit applies to both chains. No change.
- The two ordinary START branches without `pinnedHead` have the fault before this diff. It becomes a separate queue item.
- T11 and the live review need the owner and the installed broker. They occur after the deployment.
- Q202 S6: the owner built the candidate image with this script (boot test passed), and Tier 2 ran the workflow suite in it: 1745 run, 0 failures, 42 skipped, 78 s. After that build, only the cleanup lines of the script changed.
- Test evidence for this tree: review-clone 109, q201-stage-rework 55, codex-review-approval 16, codex-review-gate 9, codex-review 15, staging-stage-decisions 98, q201-staged-start 53; 0 fail. The full suite runs now.

Risk: high.
Threat model: in scope: a confused agent that discards approved work, or a clone that changed and passes the reuse check. Out of scope: hostile local users, a compromised broker, races that need a hostile process.

For each correction, write MET or NOT MET with file and line. Report a new fault that these lines cause. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE. End with PASS or FLAWS_FOUND.
