# Q188 U4 probe: add a `status` alias to the usage ledger CLI

Repository: workflow repo. Change ID: q188-u4probe-ledger-status.
Worktree: /home/james/ai-workspace/worktrees/workflow_optimisation/tier3-impl-u4probe-ledger-status
Branch: feat/q188-u4probe-ledger-status. Base commit: f1ad3a2.

## Unit spec

Problem: `python3 scripts/usage_ledger.py status ...` fails with an argparse error. Users expect `status` to
show the quota windows. The subcommand that does this is `check`.

Change:
1. In `scripts/usage_ledger.py`, make `status` an alias of `check`. It takes the same arguments, prints the
   same output and returns the same exit codes. Use the argparse `aliases` parameter on the `check` parser
   (near line 1635) if that parser is built there; otherwise add the alias in the smallest way.
2. In `tests/test_usage_ledger.py`, write the test first. The test runs `status` and `check` with the same
   config and `--now`, and checks equal stdout and equal exit codes. Add one positive control: an unknown
   subcommand (for example `statuz`) still fails with exit code 2.

Do not change any other file. Do not change the behaviour of `check`.

Risk: low (CLI alias, no routing change).

## Dispatch

Test command (run it from the worktree, exact form):
/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/scripts/tier3-run-tests.sh py:tests.test_usage_ledger

Report with `worker_done`: the output of `git --no-optional-locks --no-pager status --short`, the wrapper
result (tests run, pass or fail, skips and reasons), and anything left open. Write the report in
ASD-STE100 Simplified Technical English.
