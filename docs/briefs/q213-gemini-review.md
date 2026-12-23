# Diff review: removal of the systematic routing guard (Q213)

Review commit `31ce40923482b19a5b0f9894274a8255be24df2a` against its parent (`git show 31ce40923482b19a5b0f9894274a8255be24df2a`) in this worktree. Review only. Do not change code. Do not run tests.

Background: `global-config/plugins/systematic-routing-guard.ts` served the retired Systematic multi-agent layer. It wrote warnings, and it had one generic-task block. The permission layer in `global-config/opencode.json` refuses unauthorized writers. The owner approved the removal of the guard on 23/12/26. The sandbox plugin `routing-guard.ts` (deployed as `00-routing-guard.ts`) is a different plugin and stays.

Requirements:
- S1. No live file loads, imports, deploys, tests or requires the removed plugin, its helper file, its environment variables or its session state. Live files are `global-config/`, `verify/`, `scripts/`, `tests/`, `WORKFLOW.md` and `CLAUDE.md`. History in `docs/`, `odd/`, `ROUTER-LOG.md` and `CLAIM-RETRACTIONS.md` can keep the name.
- S2. `WORKFLOW.md` "Tiny-fix limits" keeps each limit of the removed constants: 20 lines, 2 files, added or deleted files, the eight denylist patterns and the executable file rule. Compare it with the removed file.
- S3. The orchestrator prompt source, its assembled file, the skills and the verifier anchors point to that section and agree.
- S4. The verifier keeps each check that does not concern the removed plugin.
- S5. The changed tests still fail if a limit changes. No unrelated test is removed.

Test evidence: `python3 -m unittest discover -s tests` gives 1742 tests, OK, 1 skipped. `scripts/verifier_manifest.py check` is OK.

Look first at:
1. The generic-task block. Find a dispatch that the guard refused and that no permission rule or prompt rule now covers.
2. `verify/57-section-6-plugin-mirrors.sh` and `verify/20-helpers.sh`.
3. The test for the writer inventory that was removed from `tests/test_model_independence.py`.

Risk: medium (warning plugin, verifier text and prompt text).
Threat model: in scope: a protection that is lost without a statement, a verifier check that stops, a stale instruction to an agent. Out of scope: a hostile local user, enterprise threats.

Give each finding with file, line, a concrete scenario and the wrong result. Give MET or NOT_MET for each requirement. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE. End with PASS or FLAWS_FOUND.
