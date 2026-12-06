# Q102 R1a: the stage-review agent (workflow side)

Repository: workflow repo. Change ID: q102-r1a-stage-review.
Worktree: /home/james/ai-workspace/worktrees/workflow_optimisation/tier3-impl-q102-r1a
Branch: feat/q102-r1a-stage-review. Base commit: 97330f4. Tier 2 made the branch.
Read CLAUDE.md in the worktree first.

## Context

The sandbox broker has staging chains. The owner reviews staged work with Tier 1 through a dedicated
OpenCode agent named `stage-review`. The broker accepts stage decisions only from that agent name.
The workflow config has no such agent today. Every `host_stage_*` tool is denied globally
(`global-config/opencode.json:1578-1583`). R1a adds the agent. The sandbox repo adds a diff field to
`host_stage_show` separately (R1b). The orchestrator read grant comes later (R1c). Do not add it now.

The review flow: Tier 1 starts a `stage-review` session. The agent walks through each stage diff and gives
a summary and an opinion. The owner and Tier 1 discuss it. Tier 1 tells the agent which decision tool to
call. The owner allows or refuses the prompt for that call.

## Unit spec

1. `global-config/opencode.json`, new agent `stage-review`:
   - `mode: "primary"`, model `opencode-go/muse-spark-1.3-contributor`, a short `description`;
   - `permission`: deny by default. Allow only `read`, `grep`, `glob` (project reads), `host_stage_list`,
     `host_stage_show`. Set `host_stage_approve`, `host_stage_reject`, `host_stage_apply`,
     `host_stage_reconcile` to `ask`. Deny `task`, `edit`, `write`, `bash`, every `sandbox_*`, every other
     `host_*` tool, webfetch and Engram writes. Copy the deny style of an existing read-only agent;
   - the prompt from item 2 (use the same prompt mechanism as other agents in the file).
2. New prompt file for the agent (for example `global-config/prompts/stage-review.md`). Content:
   - list waiting stages per project (`host_stage_list`), then walk one stage at a time with `host_stage_show`;
   - for each stage give a summary of the change and an opinion on whether it is valid, with reasons;
   - read surrounding project code when asked; never write code;
   - if the diff field is absent or says `truncated`, say so. Do not give an approve opinion. Advise reject and
     rebuild smaller;
   - call a decision tool only when Tier 1 or the owner asks for that exact tool in the session. On reject,
     write the revision note from the discussion;
   - S17 (protected path) stages are never applied here; say so;
   - if a decision call times out, read the stage again (`host_stage_show`) before any retry.
3. Every other agent's `permission.task` gets an explicit `"stage-review": "deny"`, after any wildcard rule,
   so it takes effect (V2 uses the last matching rule).
4. `global-config/rate-limit-fallback.json`: add `stage-review` to `noFallbackAgents` (line 888). Do not
   give it a fallback chain.
5. `scripts/derive-v2-config.py`: the derived V2 config must keep the agent, its permissions and the deny
   entries. No `stage-review-astra` alias may appear. Change derive only if a test proves a gap.
6. Verifier, in the V2 path (`verify/59-section-8-9-config-runtime.sh:165-185`, `verify/checkers/check-q182-v2.cjs`
   pattern, `check-runtime-agents.cjs`):
   - the `stage-review` deny is present and effective in every other agent's resolved Task map, plugin agents included;
   - `host_stage_*` are enabled for `stage-review` only; the four decision tools are effective `ask`, not `allow`;
   - `stage-review` has no worker, write, shell, sandbox or Task tool;
   - `stage-review` is in `noFallbackAgents`; no `stage-review-astra` exists.
   Each check needs a positive control (a planted violation fails).
7. Tests (Python, in `tests/`): config shape, the deny entries, the fallback opt-out, derive output, and the
   checker controls.

Do not change:
- `global-config/plugins/`, `verify-workflow.sh`, the verify manifest and pin (Tier 2 updates the pin);
- `roles/`, `WORKFLOW.md`, `CLAUDE.md` (R1d, Tier 2);
- `gentle-orchestrator` stage tool permissions (R1c).
If a file needs a change that this spec does not cover, do not make it. Report it.

Threat model: in scope are an agent other than `stage-review` that can call a decision tool, a decision
without the owner's prompt, another agent that can dispatch `stage-review` as a subagent, and `stage-review`
with a worker, write, shell or mutation tool. Out of scope are a hostile same-user process and compromised credentials.

Risk: medium (permissions). Codex reviews the diff with a SECURITY section after you finish.

## Dispatch

Test command (run it from the worktree, exact form):
/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/scripts/tier3-run-tests.sh py

Known sandbox failures on this base (not yours): test_opencode_v2_db_swap, test_codegraph_ensure,
test_cli_config_mirror. Manifest-pin failures from verify/ edits are expected until Tier 2 updates the pin.

When you finish, you must send `worker_done` with the orca command. Do not end your turn without it.
Report with `worker_done`:
- the output of `git --no-optional-locks --no-pager status --short`;
- the wrapper result (tests run, pass or fail, skips), with the failures that are not in the known list;
- each verifier check you added and its positive control;
- anything left open.
Write the report in ASD-STE100 Simplified Technical English.
