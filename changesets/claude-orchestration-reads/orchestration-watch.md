# Waiting for Orca workers

When you have dispatched Orca workers (`orca orchestration worker-start`, `scripts/dispatch-worker.sh`) and
have no other independent work, never ask the user to tell you to check messages, and never poll.
Start the watcher in the background and end your turn; its exit re-invokes you:

    Bash(run_in_background=true): python3 <repo>/scripts/orca-watch.py --run <run_id>

(`<repo>` is `~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec`.) It prints the
first new substantive message (heartbeats such as "alive" are ignored) and exits 0, or exits 2 after
~55 minutes with nothing new. On exit: read the output, act on it, then start the watcher again while
workers are still outstanding.

## Reading messages (never replay)

`orca orchestration check` returns the Run's OLDEST unacknowledged batch, so its output is history,
not news. Never read, summarise or relay its output, and never run it plain or with `--wait`,
`--unread`, `--peek` or `--all`.

- **Read:** `orca orchestration inbox --full --limit 10 --json`. Handle only messages whose `sequence`
  is above the last handled sequence recorded in `~/orca/STATE.md`; ignore the rest. After handling,
  update that number in `STATE.md`.
- **Acknowledge** only to clear a harness notice, silently:
  `orca orchestration check --run <run> --ack <delivery> --json > /dev/null 2>&1`. Its reply is the
  next old batch; do not read it.
- **Delegate** reads to the coordinator with the last handled sequence in the brief; the same limits apply.
- A harness notice ("N new orchestration messages") is a prompt to do the Read step, nothing more.
