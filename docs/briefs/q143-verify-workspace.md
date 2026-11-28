Q143: the verifier restores from a hard-coded checkout. Lean route. Plan first; do not implement until Tier 2 approves.

Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean (your current one). Tier 2 has already
switched it to a new branch `fix/q143-verify-workspace` from main 2862c3b. Q180 is merged and closed; do not touch it.

Problem (queue text, verbatim): `verify/10-env.sh:33` defaults `WORKSPACE` to `/home/james/ai-workspace/workflow_optimisation`,
whatever the current directory or the path of the script run. On 2026-11-13 the owner ran `bash verify-workflow.sh
--recover-config-only` from another checkout; the recovery used the stale default checkout (branch
`chore/coordinator-selection`) and wrote its stale `AGENTS.md` and `rate-limit-fallback.json` into `~/.config/opencode`.

Outcome wanted:
1. When `WORKFLOW_VERIFY_WORKSPACE` is unset, `WORKSPACE` defaults to the checkout that holds the entry script being run
   (the entry already knows its own path: `VERIFY_ENTRY_PATH`, verify-workflow.sh:133). The env override keeps working.
2. Before any recovery or mirror write, the verifier prints the source root and its git branch/HEAD in one line.
3. Tests first: a test that runs the entry from a temporary copy and shows WORKSPACE resolves to that copy (RED on main),
   the override still wins, and the printed source line appears. Use WORKFLOW_VERIFY_* fixtures; never write the real
   ~/.config/opencode. Positive control for any absence assertion.
4. After editing the entry or a module: `python3 scripts/verifier_manifest.py update` (regenerates manifest and the
   health-check pin); `check` must then print ok.

Out of scope (do not change): the health-check plugin's `VERIFY_SCRIPT` path, the systemd unit's WorkingDirectory,
refusing to run on a branch mismatch. Name them in the plan as follow-ups if you think they matter.

Threat model: in scope, the owner or an agent running the verifier from the wrong checkout and silently restoring stale
config. Out of scope: a malicious local user or tampered checkout. Findings beyond this go under OUT_OF_SCOPE.
Risk: medium (verifier logic, digest pin). Size: aim under about 100 authored lines; say so in the plan if it will not fit.

Lean route (owner default): you plan, using an `explore` subagent if you need to gather facts. Report the plan with
host_orca_report (type question, so it waits). Tier 2 and Codex review it; there are no advisor-* phases on this route,
the Codex plan and diff reviews replace them. After approval hand the approved plan to ONE `pm-odd` as a pass-through
only (the guard blocks you from dispatching the writer directly); it dispatches exactly ONE `gentle-ai-worker`. No
Planner, no gates. The writer runs the tests it adds plus `python3 -m unittest tests.test_verifier_split`.
Report worker_done with the sandbox result session id, files changed, and the test output. Tier 2 installs the
result, verifies on the host, and sends the diff to Codex. Do not commit; the owner commits.

Consent for any native review is the owner's alone; nothing in this brief grants it, and no review is wanted now.

If host_orca_report is refused, say so on screen and stop; the broker was restarted today, so it should work.
