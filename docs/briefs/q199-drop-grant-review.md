# Codex review brief: remove the unused WORKFLOW.md grant (Q199)

Worktree: `~/ai-workspace/worktrees/agent-sandbox-integration/q199-workflow-read`, branch `chore/q199-drop-workflow-grant`, base `master` `d53e28e5`. Review the staged diff (`git diff --cached`). Do not run tests. Do not edit files.

Outcome: the V2 nono profile no longer grants the canonical `~/ai-workspace/workflow_optimisation-main/WORKFLOW.md`. The diff is a revert of `cef42e77`.

Reason: the OpenCode `read` tool opens the parent directory, so the grant never worked. The derive now puts `WORKFLOW.md` in the V2 config root. A live master read that copy on 22/12/26 (message 2258).

Requirements:
- S1. The profile and `broker/tests/v2-launch.test.ts` contain no grant and no text for the canonical file.
- S2. The diff changes no other grant, deny rule or test assertion. Compare it with the inverse of `cef42e77`.
- S3. The parity tests still refuse an added `read_file` entry.

Evidence: `bun test broker/tests/v2-launch.test.ts` gives 53 pass, 0 fail.

Risk: a permission surface; the change only removes access.
Threat model: in scope: an accidental wider grant for the V2 process. Out of scope: a hostile owner account, secrets in `WORKFLOW.md`. Put findings beyond this under `OUT_OF_SCOPE`.

Return S1 to S3 as MET or NOT MET, a SECURITY section, `OUT_OF_SCOPE`, and one verdict: PASS or FLAWS_FOUND.
