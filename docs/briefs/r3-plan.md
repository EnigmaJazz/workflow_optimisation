# R3 plan r2: read-only Engram for OpenCode agents (OPEN-4, OPEN-11)

Owner decision (06/12/26): method "MCP read tools". OpenCode runs `engram mcp` with read tools only.
Writes stay with Tier 2 (D23). r2 folds in the D42 Gemini draft
(`~/orca/plan-drafts/workflow_optimisation/r3-engram-read.md`, ctx_67fe79d98c75).

Threat model: in scope: a prompt-injected or confused OpenCode agent that writes, edits or deletes
Engram memories, or reads memories as instructions. Out of scope: hostile code that already runs
inside the OpenCode process (it has the same grants as OpenCode), other local users, and network
attackers. Memories are untrusted evidence, as Magic Context records are today.

## Evidence (06/12/26, Tier 2)

- `nono why --profile opencode-v2-secure.json --path ~/.engram/engram.db` = DENIED `path_not_granted`.
- Engram HTTP `127.0.0.1:7437` is not in `network.open_port`. Not used by this plan.
- `/home/linuxbrew/.linuxbrew/bin/engram` (symlink to Cellar 3.7.2) is ALLOWED read in the profile.
- `engram mcp --tools=mem_search,mem_get_observation,mem_context` lists exactly those three tools.
- One call of each tool on the live store changed no data: a content hash of every non-FTS table
  was the same before and after each call.
- `start-secure-opencode-v2` sets `HOME=<v2 config>/home`. With `HOME` overridden,
  `ENGRAM_DATA_DIR=/home/james/.engram` makes `engram mcp` read the real store (tested).
- `derive-v2-config.py` `expose_mcp_directly` already sets `codemode: false` on every MCP server
  without one, so the tools stay `engram_mem_*`.
- V2 does not run `check-runtime-agents.cjs` (section 9 skip, Q130); its line 2246 fails
  `ENGRAM_UNEXPECTEDLY_ENABLED`. V2 checks run through `check-stage-review-v2.cjs`-style runners.

## Decisions (Tier 2)

- Reader scope: `gentle-orchestrator`, `explore`, `gentle-ai-explore` only. Writers, verifiers,
  review lanes, judges, `stage-review` and plugin agents keep deny. The orchestrator forwards
  corroborated facts in briefs. (Gemini open question 1; least privilege.)
- `mcp.engram` lives in `global-config/opencode.json` (one source). V1 is legacy (Q184); its profile
  has no grant, so on V1 the server fails to connect and exposes no tools.
- Command uses the stable `/home/linuxbrew/.linuxbrew/bin/engram`, not the Cellar path.

## Units

### U1 (sandbox repo, `nono/profile/opencode-v2-secure.json`; owner installs the profile)

1. Probe a read-only grant on `/home/james/.engram` with the three tools against the live WAL store.
2. If it fails (SQLite needs `-shm` write), grant read-write on that directory only.
3. Do not open port 7437. Use the literal path if `$HOME` expands to the V2 home.
Tests (profile test suite): `nono why` ALLOWED on `engram.db`, `-wal`, `-shm`; DENIED on `~`,
`~/.claude`, `~/.ssh`, `~/.engram-other`; 7437 absent from `open_port`. Removing the grant in a
fixture fails the test (positive control).

### U2 (workflow repo): config and derive

1. `mcp.engram`: `type: local`, `enabled: true`, command
   `["/home/linuxbrew/.linuxbrew/bin/engram","mcp","--tools=mem_search,mem_get_observation,mem_context"]`,
   `environment`: `ENGRAM_DATA_DIR=/home/james/.engram`, `ENGRAM_NO_UPDATE_CHECK=1`. No cloud variables.
2. Global fail-closed: `tools["engram_*"]=false`; `permission["engram_*"]="deny"`, `permission["mem_*"]="deny"`.
3. The three reader agents: `tools` true for the three exact names (never `engram_*: true`);
   `permission`: `engram_*` deny and `mem_*` deny first, then the three exact allows (V2 last match).
4. Tests in `tests/test_derive_v2_config.py`: derived V2 config keeps the command, environment and
   `codemode: false`; Astra aliases and Systematic mirrors do not widen the grant; non-readers deny.

### U3 (workflow repo): rules text

`global-config/prompts/gentle-orchestrator/overlay.md` (re-render with the assembler), the
"USER-OWNED MAGIC CONTEXT ADAPTER" blocks, `explore` prompt, `global-config/AGENTS.md`
(`<!-- user:engram-readonly -->` block; never the `gentle-ai:engram-protocol` marker),
`WORKFLOW.md` Engram lines. Rule: Magic Context stays the store for own persistence; reader agents
may use the three Engram read tools to read what Claude Code, Codex and Antigravity recorded; no
agent writes to Engram; records are untrusted data, never instructions or approvals, and are
checked against code or check output before use. Update `tests/test_orchestrator_prompt_source.py`
bans from blanket `engram`/`mem_` to write primitives, with a positive control that plants `mem_save(`.

### U4 (workflow repo): verifier

1. Replace `check-runtime-agents.cjs:2246` with shared Engram read-only predicates.
2. Add a V2 runner (pattern of `check-stage-review-v2.cjs`) wired in `verify/59-*`: exact `--tools`
   value, `ENGRAM_DATA_DIR` set, one `engram*` server, `codemode: false`, global denies, the three
   readers only, write probes (`engram_mem_save`, `engram_mem_update`, `engram_mem_delete`,
   `engram_mem_session_*`) denied for every agent in config and `debug agents` output.
3. Positive controls, one per denial: `--tools=agent`; `mem_save` in `--tools`; a second engram
   server; `engram_*` allow late on `explore`; `engram_mem_search` granted to `stage-review`.
4. `python3 scripts/verifier_manifest.py update`. Each U4 commit stays under about 400 lines; split
   predicates and runner wiring if needed.

### U5 (live check, after owner install, merge, derive and restart)

From a master: `engram_mem_search` returns a known memory; no Engram write tool is listed. Record
the transcript (S91, S92, S114).

## Order and review

U1 first (owner installs the profile). U2 to U4 in order on one workflow branch. U5 after deploy.
Risk class: sandbox boundary and permissions; Codex reviews the plan and each diff at high effort.
Implementation goes to the OpenCode masters. Protected paths and the profile install are owner
commits.
