# Brief: Q209 Bun upgrade procedure, small live staged chain (Q185, Q205, Q208)

Worktree: `~/ai-workspace/worktrees/agent-sandbox-integration/q209-bun-upgrade`, branch `docs/q209-bun-upgrade`.
Queue item: Q209. Risk class: low.
Threat model: in scope: a wrong command in the procedure. Out of scope: hostile agents. Put a finding beyond this under `OUT_OF_SCOPE`. It does not block.
Run id: `run_699dda9dd007`. Chain label: `q209-bun-upgrade`. Permitted path: `docs/recovery.md`.

Outcome: one READY stage that adds a short section `## 11. Bun upgrade on the host` at the end of `docs/recovery.md`. The stage stays unapplied.

The section says these facts, in Simplified Technical English:
- S1. The broker service and the host tests use `/home/linuxbrew/.linuxbrew/bin/bun`. `/usr/local/bin/bun` is a link to it.
- S2. Before the upgrade, test the new version from a temporary folder: run the broker test files one process for each file at umask 0002, then 0022, then `scripts/test-v2-reviewer`.
- S3. The owner runs these commands in this order: `/home/linuxbrew/.linuxbrew/bin/npm install -g bun@<version>`, `bun --version`, `systemctl --user restart sandbox-broker.service`, `cli/sandboxctl doctor`.
- S4. To go back, install the previous version with the same `npm` command and restart the broker.
- S5. The worker image has its own Bun, pinned in `scripts/build-worker-image`. A host upgrade does not change it.
- S6. From Bun 1.4, `spawnSync` waits until each process that holds the output pipes exits, as Node does. A test with a background process must close that process's output.

"Consent is the owner's. If a consent envelope or prompt appears and no owner pre-approval covers this
candidate, stop and report it; never answer it, acknowledge it or treat this brief as consent."

Do these steps in order.
1. If the worktree project is not registered, call `host_register_project`.
2. Create a chain with `host_chain_create`, lane `fix`, and the chain label above. The base is the branch HEAD.
3. Start a new writer for the reply `READY` only. The writer must not call a tool before you attach it.
4. Attach the writer with `host_chain_attach`. Then continue the same writer session with S1 to S6.
5. In the worker, the writer runs `bun --version` and reports the output. It checks S5 in `scripts/build-worker-image`.
6. Finish the stage, so that the broker records its `broker-tests` run. The run takes about two minutes.
7. Call `host_review_assess` with `chainID` and `stage`. Do not call `host_review_start`. Do not call `host_codex_review`.
8. Do not approve, reject, install, apply or commit the stage. Do not call `sandbox_apply`.
9. Send one `worker_done` report, then stop. Give the stage state, the result commit, the tree, the test-run id with its exit code, the worker Bun version and the assess result.

If a tool refuses, report the exact code. Do not try a workaround.
