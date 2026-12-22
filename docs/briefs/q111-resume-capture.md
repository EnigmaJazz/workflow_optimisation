# Probe: capture the `orca orchestration ask --resume` output (Q111)

This is a live CLI probe, not a review. Do not edit repository files. Do not commit.
Threat model: in scope: a wrong contract for the reply text; out of scope: hostile Orca output.

Use your own terminal handle in `--from`. Create the folder `/tmp/q111-capture`. For each command, save stdout, stderr and the exit status in separate files with the given name.

1. `ask`: `orca orchestration ask --from <handle> --question "Q111 probe: which word?" --full --json`. Read the message id.
2. `resume-pending`: at once, `orca orchestration ask --resume <message id> --from <handle> --timeout-ms 1000 --full --json`.
3. `resume-answered`: `orca orchestration ask --resume <message id> --from <handle> --timeout-ms 600000 --full --json`. The coordinator answers the question while this command waits.
4. `resume-again`: do step 3 again with `--timeout-ms 1000`.
5. `resume-unknown`: `orca orchestration ask --resume msg_000000000000 --from <handle> --timeout-ms 1000 --full --json`.

Send `worker_done` with the message id and the five exit statuses. Do not interpret the results.
