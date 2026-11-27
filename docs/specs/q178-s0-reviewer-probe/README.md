# Q178 S0 reviewer-server probe kit (owner runs, Fish)

Throwaway OpenCode V2 server on `127.0.0.1:4198` with its own roots under
`~/.local/share/opencode-v2-reviewer-probe` (`env.sh`). `start-server.sh` installs every `zz-s0*-hook.ts`
into the probe's global plugin folder on each start. Results so far: `../q178-s0b-results.md`.

## S0d: plugin init timing (spec r7 init-timing gate, Opus r6 B2)

Answers: does plugin setup run at `serve` start or on the first request for a location, how many times per
server generation, does a second location re-run it, and which location identity does it receive.
`zz-s0d-hook.ts` appends one JSON line per setup call to `$R/s0d/init.jsonl`. `start-server.sh` empties
that file at each start, so the file always holds one generation. No model calls: sessions carry
`metadata.s0cStop` and the S0c hook refuses them before inference.

Stop any probe server already running (Ctrl+C in its terminal). Then, terminal 1:

```fish
cd ~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/specs/q178-s0-reviewer-probe
# export the provider key variables, as for S0b/S0c (start-server.sh names any missing one), e.g. set -x POOL_PROXY_KEY ...
./start-server.sh
```

Terminal 2, straight after the server prints its `roots:` line. Send nothing else to port 4198 first:
any earlier request spoils step 1.

```fish
cd ~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/specs/q178-s0-reviewer-probe
./checks-s0d.sh 2>&1 | tee ~/.local/share/opencode-v2-reviewer-probe/s0d/report.txt
```

`S0D_SETTLE` (default 15 s) sets the wait before step 1 (`env S0D_SETTLE=30 ./checks-s0d.sh`). To rerun,
restart the server first; the script refuses a generation it has already probed.

Steps: 1 no request; 2 `GET /api/info`; 3 and 4 two sessions in location A (create, then prompt); 5 a
location-scoped read for location B (`$R/location-b`); 6 a session in B; 7 delete the sessions. After each
step it prints the new init lines. The final `INFO` table gives eager or lazy, inits per generation and per
location, re-init on a second location or session, the setup `ctx` keys and the identity fields. `PASS gate`
means one eager init per generation and none afterwards.

Stop the server with Ctrl+C in terminal 1. Check that nothing still listens:

```fish
ss -ltn 'sport = :4198'
```

Paste back `report.txt` and `~/.local/share/opencode-v2-reviewer-probe/s0d/init.jsonl` (paths and
counters only, no secrets).
