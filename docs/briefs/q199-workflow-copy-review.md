# Codex review: Q199 WORKFLOW.md copy in the V2 config root

Review the uncommitted diff in this worktree against `main` 3c521925. Review only. Do not run tests and do not edit files.
Spec: `/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q199-workflow-copy-spec.md` (S1-S5).
Threat model: in scope: a master that reads an absent or stale recipe. Out of scope: secrets in the file (none by rule), a hostile
writer in the V2 config root (the sandbox has read access only). Put findings beyond this under OUT_OF_SCOPE; they do not block.

Give MET or NOT MET with file and line for S1 to S5. Also examine:
1. Can the derive publish a tree without `WORKFLOW.md`, or from a wrong source, for each supported `--source` value?
2. Does a deployed text still order a read of the old path?
3. Did a rule in the prompt, the skill or `AGENTS.md` change other than the path?
4. Does each new test fail when its behaviour is removed?
Include a SECURITY section. End with one line: `VERDICT: PASS` or `VERDICT: FLAWS_FOUND`.
