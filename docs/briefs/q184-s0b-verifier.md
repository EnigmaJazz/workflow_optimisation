TIER 2 BRIEF: Q184 S0b, verifier V2 runs stop depending on V1 state, LEAN FLOW. (S0a landed on main 8cd9a8b.)

LEAN FLOW:
1. YOU plan, using `explore` subagents only. No planner, no advisors, no Gate 1 or Gate 2.
2. Put the plan on screen and STOP. Tier 2 and Codex review it. Do not write code before Tier 2 replies "plan approved".
3. After approval, hand the approved plan to ONE fresh `pm-odd` session. It dispatches exactly ONE `gentle-ai-worker`
   with the plan verbatim and, after the worker, ONE `gentle-ai-verify-lean` on the result. The same PM, worker and
   verifier handle any fix rounds. The worker first confirms the host baseline is 8cd9a8b.
4. Tests first: each new test RED on 8cd9a8b, then GREEN. Report RED output.
5. Delivery: verify/ modules, the verifier entry and the health-check pin are protected; sandbox_apply and the result
   install have failed for protected paths. Try each once at most. Finish with the frozen apply-preview diff path,
   its `git diff --stat`, test names, RED evidence and the verifier's report, printed on screen. The owner applies
   it with `git apply`; Tier 2 runs the host suites; Codex reviews the diff.

Repository and branch: workflow repo, worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean,
branch feat/q184-s0b-verifier, HEAD 8cd9a8b (main). Tier 2 made this branch. Never commit. Never deploy, run the
verifier against the real HOME, derive --apply or restart.

Threat model (D41, owner accepted): IN SCOPE - accidental breakage of the live V2 stack (a verifier V2 run that
mutates ~/.config/opencode, takes the V1 path by mistake, or passes vacuously) and loss of a working V1 rollback.
OUT OF SCOPE - hostile actors, a compromised account, multi-user or enterprise concerns, symlink-alias edge cases.

Risk class: HIGH (verifier gating, digest pin). Codex reviews plan and diff.

SIZE: forecast per file first (past forecasts ran 3-4x low: measure, do not guess). Cap 300 authored changed lines
(numstat vs 8cd9a8b, tests included, regenerated manifest/pin excluded). Above that, propose a split (e.g. S0b-1
items 1+4, S0b-2 items 2+3).

CONTEXT: V1 OpenCode is being retired. Plain `opencode` on PATH is still the V1 binary 1.19.5
(~/.opencode/bin/opencode), so a bare verifier run today detects major 1 and mutates ~/.config/opencode. The real V2
binary is $V2_BASE_DIR/prefix/node_modules/.bin/opencode (2.3.2). ~/.local/bin/opencode2 is an attach wrapper:
never use it for detection. This unit removes no V1 code paths; it makes V2 runs independent of V1 state.

SCOPE (line refs are from Tier 2's plan at 2862c3b; re-check them):
1. Major detection (verify/21-opencode-major.sh:5-24): the override WORKFLOW_VERIFY_OPENCODE_MAJOR wins; else if
   `$V2_BASE_DIR/prefix/node_modules/.bin/opencode --version` reports 2, major 2 and put that directory first on PATH
   (so oc-probe.sh and modules 59/61 run V2); else if `opencode` on PATH reports 1, major 1; else exit 2 with
   OPENCODE_MAJOR_UNKNOWN. Never treat unknown as V1. Record in the rollback docs that a V1 run now needs
   WORKFLOW_VERIFY_OPENCODE_MAJOR=1.
2. Module 57 on V2 (57:51-212 unguarded): when major is 2, do not copy plugins into the V1 $PLUGINS_DIR
   (:79, :97, :129, :151), skip the load check there (:158) and the lock removal (:206); feed CAN_RUNTIME_PROBE
   (57:361-375) from V2 state, not $PLUGINS_DIR (10:40, 10:84).
3. Smaller V2 reads of V1 state: retired-model grep (50:183-190) reads the V2 config, not $RUNTIME_CONFIG_FILE;
   20-helpers.sh:134 advisory load check and 55:70 $COMMANDS_DIR (10:38) skip or use V2 paths on V2.
4. Regenerate manifest and pin: `python3 scripts/verifier_manifest.py update`.

TESTS (RED then GREEN, positive controls, WORKFLOW_VERIFY_V2_BASE_DIR set to a fixture; never the real HOME):
detection picks 2 from a fixture V2 prefix with a V1 `opencode` on PATH; picks 1 only by override or with no V2
prefix; exits 2 when neither; module 57 writes nothing under a fixture V1 dir on V2 (and does on V1, the positive
control); retired-model grep reads the V2 file. Existing suites stay green.

PLAN CHECKLIST (one or two lines each): files and functions changed; detection order and exit code; each V1 write
or read gated, with its line; tests with RED expectation; rollback-doc change; size forecast per file and split
proposal if over cap; Threat model restated.
