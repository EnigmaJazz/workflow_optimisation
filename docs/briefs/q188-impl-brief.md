# Q188 implementer brief (Claude Opus, owner-approved 05/12/26)

Spec: `docs/briefs/q188-plan.md` (r4) in the tracker checkout
`~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec`. Section order of precedence:
"Owner decision O1" > "r4 changes" > "r3 changes" > "r2 changes" > Design. Read the whole plan first.
Also read `docs/briefs/q188-opus-check.md` (A1-A13) and `docs/briefs/q188-plan-codex-r2.txt`.

Threat model (D41): in scope: an Antigravity implementer writes outside its worktree, commits, pushes, runs
derive/restart/live verifier, or a test run changes host files; routing sends work to a pool that is over pace.
Out of scope: a hostile owner account, kernel or bwrap escapes, supply-chain attacks.

## Units (one unit per dispatch; Tier 2 reviews each with Codex before the next)

| Unit | Worktree | Branch |
|---|---|---|
| U1 | `~/ai-workspace/worktrees/workflow_optimisation/q188-pace-route` | `feat/q188-pace-route` (from workflow `main` `d63780a`) |
| U2 | `~/ai-workspace/worktrees/workflow_optimisation/q188-tier3-impl` | `feat/q188-tier3-impl` (from tracker `fa03fd0`) |
| U3 | same as U2 | same as U2 |

## Rules

1. Tests first for each behaviour change. Each denial or absence test has a positive control.
2. One commit per unit, about 400 authored changed lines at most. If a unit is larger, split it into
   work-unit commits that each pass all checks.
3. Commit message: Conventional Commits, suffix `— ROUTED: global-tooling-change@claude-impl (05/12/26)`.
   No Co-Authored-By or AI attribution.
4. Do not push, merge, derive, restart, or run `verify-workflow.sh` (it mutates live config).
5. Draft mode of the Tier 3 hook stays byte-for-byte unchanged in behaviour.
6. Do not edit files outside the unit's worktree.

## Verification (run in the unit's worktree; report the output)

- Workflow repo (U1): `python3 -m unittest discover -s tests`; `python3 scripts/verifier_manifest.py check`;
  `HOME="$(mktemp -d)" bun test tests/routing-guard`.
- Tracker repo (U2, U3): `HOME="$(mktemp -d)" TMPDIR="$(mktemp -d)" python3 -m unittest discover -s tests`;
  `bash -n scripts/dispatch-worker.sh`.

## Report

Commits (sha, subject, changed lines), test output summary, any spec point you could not meet and why.
