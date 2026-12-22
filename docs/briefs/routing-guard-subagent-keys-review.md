# Routing guard: a running subagent inherits its parent's workflow key. Codex review

Review commit `47185515` (base `11348aef`, branch `fix/routing-guard-subagent-keys`) in the worktree
`~/ai-workspace/worktrees/workflow_optimisation/routing-guard-subagent-keys`. Tier 2 (Claude Code) wrote it. There is no
Tier 5 report. The owner approved the correction on 22/12/26.

Cause: `afterTool("task")` wrote `.parent` and `inherited.key` only after the subagent finished. Each running subagent
thus had the key status `missing`, also when its parent had a valid key.

- S1: the V2 adapter links a session to its parent before the first tool check. The parent id comes from `ctx.session.get`.
- S2: parallel first calls share one lookup and all see the link. A failed lookup is tried again on the next call. A lookup
  that does not return delays the session once (`boxed`, 2 s) and never blocks or fails a tool call.
- S3: a child of a parent with no valid key is still warned. A child cannot mint its own key after the link: its skill load
  writes only `inherited.key`. The limit of three ancestors does not change.
- S4: a root session is not linked. An unsafe parent id, or a parent id equal to the session id, is not linked.
- S5: the tiny-fix permit, the stage markers, the task-result link and the generic-task block do not change.

Risk class: high effort, medium impact (warning-only guard; the generic-task block is the one enforcement and does not read the keys)
Threat model: in scope: a link that hides a correct warning, a wrong parent, a tool call that fails or waits without limit,
state that goes to a different session; out of scope: a hostile local user, forged key files, enterprise threats.

Known effects that Tier 2 accepts: activity in a running child refreshes the root key (this was the design for linked
children). A child with a valid inherited key now also gets the tracker-stage check on its writes. Masters that load only
`workflow-route` are still warned, because `workflow-route` step 4 orders `workflow-odd-secure` for each authorized change.

Evidence: RED before the change: 6 of the 9 new tests failed. GREEN: `bun test tests/routing-guard` 77 pass, 0 fail.
Not done: the full suite, a live V2 run.

Do not edit, commit, run tests or build. Return a verdict for each `S#`, then `PASS` or `FLAWS_FOUND`, findings with
`file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
