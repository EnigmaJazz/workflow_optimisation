# Q180 brief: gentle-ai-verify-lean, LEAN FLOW

Tier 2 sends this inline to a new OpenCode 2 master in the q180 worktree, 28/11/26. Owner: "We should continue
to use the lean route". Tier 2 created the worktree and branch.

---

TIER 2 BRIEF: Q180 lean-route verifier `gentle-ai-verify-lean`, LEAN FLOW.

LEAN FLOW:
1. YOU plan, using `explore` subagents only. No planner, no advisors, no Gate 1 or Gate 2, no gentle-ai-verify.
2. Put the plan on screen and STOP. Tier 2 and Codex review it. Do not write code before Tier 2 replies "plan approved".
3. After approval, hand the approved plan to ONE fresh `pm-odd` session. Tell it to dispatch exactly ONE
   `gentle-ai-worker` with the plan verbatim (no planner, advisors, gates or verify) and return the worker's result.
   The same PM and worker handle any fix rounds. The worker first confirms the host baseline is eecb071.
4. Tests first: write each new test, run it RED on eecb071, then implement and run GREEN. Report RED output.
5. Apply the result to the host worktree (sandbox_apply and host_sandbox_result_install prompts are expected), then
   report numstat, changed line ranges, test names and RED evidence. Tier 2 runs the host suites; Codex reviews.

Repository and branch: workflow repo, worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean,
branch feat/q180-verify-lean, HEAD eecb071 (main). Never commit. Never deploy, derive --apply or restart.

Threat model (D41): IN SCOPE - mistakes: a permission wider than stated, the guard exemption matching callers
other than gentle-ai-verify-lean, the three policy places disagreeing, the existing generic-task block weakened
for anyone else, gentle-ai-verify (GPT) changed. OUT OF SCOPE - a hostile process running as the owner, a
compromised account, a model deliberately forging its own agent name to the guard, multi-user attackers.

Risk class: MEDIUM-HIGH (permissions and the routing guard). Codex reviews plan and diff with SECURITY.

SIZE: forecast first. Cap 250 authored changed lines (numstat vs eecb071, generated prompt/digest pins excluded).
If the forecast is above, propose a split.

SCOPE (queue Q180, owner decision 27/11/26): add a NEW subagent; do NOT repoint or change `gentle-ai-verify`
(openai/gpt-6.2-sol), kept for the full pipeline so switching back stays easy.
- Agent `gentle-ai-verify-lean`, model `opencode-go/glm-5.3-flash`, in global-config/opencode.json. Permissions
  mirror gentle-ai-verify's read-only set (sandbox_read/list/grep/diff/bash allow, ctx_memory allow; edit, write,
  sandbox_edit/write/apply_patch/apply/copy_in/copy_out/discard/finish, bash, grep deny), plus the task tool ON
  with `explore` the ONLY allowed subagent ("*": deny).
- `gentle-orchestrator` (and pm-odd if the lean flow dispatches from there; say which in the plan) may dispatch it:
  add to the relevant `permission.task` maps.
- Instructions (its prompt): run the full suite, manifest check and numstat against the unit cap; mutate each fix
  and confirm its new test fails; diff against the base for removed protections (example: a B3c writer once
  dropped `O_NONBLOCK`); call `explore` whenever a check needs detailed code reading; report evidence, never fix.
- Guard: `shouldBlockGeneric` (global-config/plugins/systematic-routing-guard.ts:736, used at :1216) blocks
  `explore` whose task text classifies as research/review when the inherited workflow has such specialists.
  Exempt `explore` dispatched BY `gentle-ai-verify-lean` only. Tests in tests/routing-guard: exemption RED then
  GREEN, plus a positive control that the block still fires for the same task text from any other caller.
- The three places that must agree: guard ROUTE_STAGES / generic block, opencode.json task permissions, the
  workflow-* route skills. State in the plan whether the skills need a line; keep any change minimal.
- Regenerate whatever pins the opencode.json change requires (tests/test_orchestrator_prompt_source.py
  NONPROMPT_CONFIG_SHA256 etc.); if a plugin pin or verifier manifest changes, say so.
- Follow-on, NOT this item: replacing the pipeline (no pm-odd hop, guard :1158 writing-specialist block).

PLAN CHECKLIST (one or two lines each): files and functions changed; exact permission map for the new agent and
the task-map entries; how the guard learns the dispatching agent (which field, and that it is not taken from task
text); tests with RED expectation; pins to regenerate; size forecast per file; Threat model line restated.
