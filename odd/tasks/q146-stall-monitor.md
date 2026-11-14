# Q146 — Orca stall monitor (`scripts/orca-stall-watch.py`)

Route: pm-odd (WORKFLOW.md:146) | class: global tooling change | risk: low-medium
ROUTE: global-tooling-change | intent: authorized change | route: workflow-odd-secure (pm-odd) | specialist: pm-odd | basis: WORKFLOW.md

## Objective

Add a deterministic stall watchdog for Orca worker terminals so a coordinator stops
blocking on a silent session: one stdlib-only Python script that watches the expected-active
set, classifies each screen as busy or idle, and reports the first stall in one line.

## Problem

`scripts/orca-watch.py` wakes on new orchestration mail and cannot see a worker that is
alive but producing nothing (a stall). `scripts/release-settled-workers.py` releases settled
workers but answers nothing about unsettled ones. A coordinator therefore has no bounded,
LLM-free way to detect "this session stopped making progress".

## Scope

- New `scripts/orca-stall-watch.py`, stdlib Python only, no LLM call, no network.
- CLI: `--run <run_id>` (required) plus `--idle-minutes 5`, `--poll-seconds 60`,
  `--max-minutes 55`, `--expect <handle>` (repeatable).
- New `tests/test_orca_stall_watch.py` with recorded screen fixtures; tests never invoke Orca.

Non-goals (explicit):

- No writes of any kind to Orca: no terminal input, no `worker-release`, no restart, no
  dispatch. The script is read-only.
- No change to `scripts/orca-watch.py`, `scripts/release-settled-workers.py`,
  `scripts/dispatch-worker.sh`, or any config/plugin.
- No tracker, `docs/TODO.md`, `docs/PLAN.md` or `ROUTER-LOG.md` edits by the writer.

## Deliverable shape

Reported on the first stall, one line, then exit 0:

```
STALL <terminal> dispatch=<dispatch-id|-> idle=<minutes>m last=<last non-empty screen line>
```

`UNREADABLE <terminal>` and exit 0 when a terminal cannot be read. Exit 2 when
`--max-minutes` elapses with no stall (same convention as `orca-watch.py`).

## Constraints

- `scripts/**` is owner-committed (`global-config/AGENTS.md:281`): the implementation
  result is delivered as an UNCOMMITTED working-tree diff plus a proposed commit message.
  The writer and the PM do not commit.
- Sandbox workers are single-lifecycle; the result is installed exactly once.

## Tasks

- T1 (writer) `scripts/orca-stall-watch.py` with the pure-function split below.
- T2 (writer) `tests/test_orca_stall_watch.py` fixtures + cases.
- T3 (PM) checks, readback, proposed commit message; no commit.

Implementation contract (authoritative for T1/T2):

1. `parse_worker_list(payload)` — accept `{"ok": true, "result": {"workers": [...]}}`
   (`scripts/dispatch-worker.sh:139-159` is the observed shape) and return rows carrying
   `dispatch_id`, `terminal` (`agentTerminalHandle`), `settled`.
2. `is_settled(row)` — settled when `terminalState` is `reclaimable` (the documented
   settled signal used by `release-settled-workers.py`) or `dispatchStatus`/`workerState`
   is a settled marker; group by `dispatchId` and let the LAST row decide "latest state".
3. `active_terminals(workers, expected)` — unsettled rows with a non-empty
   `agentTerminalHandle`, plus `--expect` handles not already present (dispatch `-`),
   deduplicated and ordered.
4. `classify_screen(text)` — busy when the tail contains the literal TUI busy marker
   `esc interrupt`; busy resets the idle timer.
5. `normalise_tail(text)` / `tail_hash(text)` — last non-empty lines, per-line whitespace
   collapsed, volatile duration/counter tokens removed, so a ticking TUI timer alone never
   changes the hash.
6. `IdleTracker(clock)` — injectable clock; `observe(terminal, screen)` returns the idle
   seconds and whether the `--idle-minutes` threshold is crossed.
7. `main(argv, clock=..., run_orca=...)` — injectable runner so every test path is offline.

## Acceptance criteria

- A1 busy screen is never flagged, however long the clock advances (positive control).
- A2 an unchanged idle tail is flagged only after `--idle-minutes`; an early poll is silent.
- A3 a changed tail resets the timer.
- A4 a settled (`worker_done`) dispatch is excluded from the expected-active set.
- A5 `--expect` handles are included with `dispatch=-`.
- A6 `STALL`/`UNREADABLE` print one line and exit 0; no stall exits 2 at `--max-minutes`.
- A7 `python3 scripts/orca-stall-watch.py --help` exits 0.
- A8 no Orca dependency in the unit tests.

## Checks

- `python3 -m unittest tests.test_orca_stall_watch -v`
- `python3 scripts/orca-stall-watch.py --help`

## Authorized scope

- `scripts/orca-stall-watch.py`
- `tests/test_orca_stall_watch.py`

## Progress

- [ ] T1 script
- [ ] T2 tests
- [ ] T3 checks + proposed commit message

## Next step

Dispatch the pm-odd writer for T1/T2 with the contract above; deliver the uncommitted diff
and the proposed commit message (suffix `— ROUTED: global-tooling-change@tier2-queue (2026-11-14)`).


## Revisions
- r1 2026-11-14T10:19:22Z gentle-orchestrator: create Q146 stall-monitor tracker

## Gates
- q146-stall-monitor-t1t2 PASS 2026-11-14T10:31:29Z planner ref=Gate1 Q146: advisor-spec-pre + advisor-design-pre RAW read; blockers SPEC-01/DES-01 and high DES-02 resolved in finalised plan r3; tracker odd/tasks/q146-stall-monitor.md:1-112.
