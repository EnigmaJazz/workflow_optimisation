# Q184 S0a brief: derive stops depending on V1 config, LEAN FLOW

Tier 2 sends this inline to the retained workflow master (terminal `term_742165ae-…`), 28/11/26.
Tier 2 created branch `feat/q184-s0a-derive` from main `2862c3b` in the master's worktree.

---

TIER 2 BRIEF: Q184 S0a, derive stops depending on V1 config, LEAN FLOW. (Q143 is cancelled; this replaces it.)

LEAN FLOW:
1. YOU plan, using `explore` subagents only. No planner, no advisors, no Gate 1 or Gate 2.
2. Put the plan on screen and STOP. Tier 2 and Codex review it. Do not write code before Tier 2 replies "plan approved".
3. After approval, hand the approved plan to ONE fresh `pm-odd` session. Tell it to dispatch exactly ONE
   `gentle-ai-worker` with the plan verbatim (no planner, advisors or gates) and, after the worker, ONE
   `gentle-ai-verify-lean` on the result. The same PM, worker and verifier handle any fix rounds. The worker
   first confirms the host baseline is 2862c3b.
4. Tests first: write each new test, run it RED on 2862c3b, then implement and run GREEN. Report RED output.
5. Apply the result to the host worktree (sandbox_apply and host_sandbox_result_install prompts are expected), then
   report numstat, changed line ranges, test names, RED evidence and the verifier's report. Tier 2 runs the host
   suites; Codex reviews the diff.

Repository and branch: workflow repo, worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean,
branch feat/q184-s0a-derive, HEAD 2862c3b (main). Never commit. Never deploy, derive --apply or restart.

Threat model (D41, owner accepted): IN SCOPE - accidental breakage of the live V2 stack (derive output changes,
a required input silently dropped, a refusal weakened) and loss of a working V1 rollback. OUT OF SCOPE - hostile
actors, a compromised account, multi-user or enterprise concerns.

Risk class: HIGH (derive inputs feed the live V2 config). Codex reviews plan and diff.

SIZE: forecast first. Cap 200 authored changed lines (numstat vs 2862c3b, tests included). Above that, propose a split.

CONTEXT: V1 OpenCode is being retired (owner 28/11/26). This unit removes no V1 code. It makes
scripts/derive-v2-config.py stop needing the V1 config root (~/.config/opencode) except for two named assets
that stay there for now: the gentle-ai skills dir and the rate-limit fork.

SCOPE (scripts/derive-v2-config.py and tests/test_derive_v2_config.py only, unless the plan says why):
1. gentle-ai skills `work-unit-commits`, `chained-pr` (carry_gentle_ai_skills, :134-162; live_root default :437).
   Do NOT vendor them into global-config (a repo copy wins at :145-146 and would freeze V2 against gentle-ai
   updates). New order: gentle-ai skills dir (today ~/.config/opencode/skills, one named setting) -> the copy
   already in the V2 target root (`<target>/skills/<name>`), with a note -> refuse as today when neither has it.
2. `{file:./x}` refs (:168-183, :438): resolve from global-config only; a ref found only in the V1 root is a
   derive error. (Dormant today: all three refs exist in the repo.)
3. Rate-limit fork (:411-418; FORK_NAME :33; plugin entry global-config/opencode.json:2857): its source path
   becomes one named setting (default unchanged), not derived from the V1 root. Do not move the fork.
4. Keep the existing V1-dir refusals (:29 V1_ROOTS, :489) as guards.

TESTS (RED then GREEN, each with a positive control): fixture with no V1 root: derive succeeds when the skills
are in the gentle-ai dir; falls back to the V2 target copy with the note; refuses when both are missing.
A `{file:}` ref present only in a fixture V1 root fails derive; the same ref in global-config passes. The fork
setting is honoured (fixture path). Existing derive tests stay green. Fixtures never touch the real HOME.

PLAN CHECKLIST (one or two lines each): functions changed; the two named settings (name, default, where read);
exact fallback order and note text; tests with RED expectation; size forecast per file; Threat model restated.
