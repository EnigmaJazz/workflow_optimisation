# Q146 follow-up — stall monitor live defect, advisories, and the --expect correction

Route: pm-odd (WORKFLOW.md:146) | class: global tooling change | risk: low-medium (tooling only, no guard or contract)
ROUTE: global-tooling-change | intent: authorized change | route: workflow-odd-secure (pm-odd) | specialist: pm-odd | basis: WORKFLOW.md
Parent unit: `odd/tasks/q146-stall-monitor.md` (delivered, natively reviewed and approved at `f7f29ba`).

## Objective

Make the merged stall monitor obey the real Orca worker-list enum, carry the three advisories
that change behaviour, and make `--expect` actually watch the terminal it names.

## Defect 1 — settled workers were watched (fixed, uncommitted, T1-T3)

The first live run exited with `UNREADABLE structworker_026e27fe...` for a worker that had
already finished. `is_settled` recognised only `terminalState: reclaimable` and a `worker_done`
state. Real values observed on that run (`workerState, dispatchStatus, terminalState -> count`):

| workerState | dispatchStatus | terminalState | count | actually |
|---|---|---|---|---|
| succeeded | completed | retained | 39 | settled |
| succeeded | completed | released | 36 | settled |
| failed | failed | retained | 19 | settled |
| abandoned | failed | retained | 3 | settled |
| failed | failed | released | 2 | settled |
| ready | dispatched | retained | 1 | **live** |

## Defect 2 — `--expect` is a no-op for every retained master (T5, this round)

Tier 2 ran the positive control
`orca-stall-watch.py --run run_4a65894b5aa7 --expect term_ad459e91-bf53-4abc-829e-44889fc862e6 --idle-minutes 1 --poll-seconds 15 --max-minutes 3`
against a master idle at its prompt for over an hour and got `TIMEOUT ... (rc 2)`.

Cause: `active_terminals` adds an `--expect` handle only when no worker row mentions it
(`handle not in known`). A retained master always has settled rows, so the handle is silently
dropped and nothing is watched. That defeats the whole point of `--expect`, which exists so
Tier 2 can nominate a terminal that received a brief or reply after its last report.

Rule after this round: **an `--expect` handle is always watched**, whatever its rows say,
deduplicated with the unsettled terminals; a worker row for that handle supplies its dispatch
id when one exists, `-` otherwise.

## Tasks

- [x] T1 (writer, RED first) real-value fixtures, live-defect reproduction, advisory tests.
- [x] T2 (writer) `is_settled` settles on the real enum; unknown values stay live.
- [x] T3 (writer) advisories R4-5, R3-002, R3-003.
- [ ] T5 (writer, RED first) `--expect` is always watched; RED test uses a settled row for the
      expected handle. Then re-run the idle-master case and, only if an idle master screen is
      still not classed idle, capture its real `orca terminal read` tail as a fixture and fix
      `classify_screen` against it.
- [ ] T4 (parent) checks, install, diff stat, proposed commit message. The owner commits
      `scripts/**`.

## Implementation contract (round 1, already applied in the working tree)

1. `SETTLED_TERMINAL_STATES = {"released", "reclaimable"}`,
   `SETTLED_WORKER_STATES = {"succeeded", "failed", "abandoned"}`,
   `SETTLED_DISPATCH_STATES = {"completed", "failed"}`; `is_settled` settles on any of them and
   leaves every unrecognised value live.
2. R4-5: `classify_screen` searches the whole normalised screen for `BUSY_MARKER`.
3. R3-002: child read with `errors="replace"`, `except (OSError, UnicodeDecodeError)`.
4. R3-003: `valid_worker_payload`; a broken envelope is `UNREADABLE worker-list` exit 0 while a
   valid empty result stays `TIMEOUT` exit 2.

## Implementation contract (round 2, T5)

5. `active_terminals(workers, expected)`: start from the unsettled rows as today, then add EVERY
   non-blank `--expect` handle unconditionally, keyed by the handle, taking the dispatch id from
   any worker row for that terminal (settled or not) and `-` when there is none. Deduplicate.
   The docstring and the module docstring's `--expect` description must state it.
6. No other behaviour change. Round 1 must remain intact.

## Acceptance criteria

- A1 (round 1) the six real combinations classify exactly as the table above.
- A2 (round 1) five settled rows plus one `ready/dispatched/retained` row reads ONLY the live
  terminal.
- A3 (round 1) an unrecognised row is still watched.
- A4 (round 1) the busy marker counts anywhere on screen; a plain idle screen stays idle.
- A5 (round 1) `default_run_orca` never raises on a decode failure and passes `errors="replace"`.
- A6 (round 1) `ok: false` / `error` payloads print `UNREADABLE worker-list` exit 0 and read no
  terminal; a valid empty result still exits 2.
- A7 (round 2) an `--expect` handle with a SETTLED row is still watched and still reported, with
  its dispatch id, and reaches a `STALL` line when its screen is idle past the threshold.
- A8 (round 2) an `--expect` handle that no row mentions stays watched with `dispatch=-`
  (round-1 behaviour preserved).
- A9 (round 2) an `--expect` handle that is ALSO an unsettled worker appears exactly once.
- A10 the suite stays green and `--help` exits 0.

## Authorized scope

- `scripts/orca-stall-watch.py`
- `tests/test_orca_stall_watch.py`

## Non-goals

- R3-001 (refuted), R3-004..R3-007, R4-1..R4-4, R4-6 and the three readability suggestions.
- No `docs/TODO.md`, `docs/PLAN.md`, `ROUTER-LOG.md` or other tracker edit by the writer.
- No terminal input, no `worker-release`, no restart: the script stays read-only.

## Checks

- `python3 -m unittest tests.test_orca_stall_watch -v`
- `python3 scripts/orca-stall-watch.py --help`

## Execution record

- Round 1: anchor MATCH at `b20f0460`; RED `Ran 42 tests — FAILED (failures=9, errors=2)` with the
  live-defect test reading `{t-live, t-settled-0..4}`; GREEN `Ran 42 tests — OK`; `--help` exit 0;
  installed from result `3199458` as two uncommitted files; host suite 1040 tests with 9 failures,
  all outside this module (the +1 over the previous run is the known
  `verify/checkers/__pycache__` manifest pollution).
- Round 2 live evidence: Tier 2 host check — the 42 tests pass, the real worker list yields no
  active terminals (correct), and the `--expect` positive control times out because nothing is
  watched.

## Residual risks

- The whole-screen busy scan trades a false STALL for a possible false negative: a stale
  `esc interrupt` in the viewport would hold a terminal busy forever. Unresolved until a real
  idle-master tail is captured (T5's conditional step).
- Live enum coverage is exactly the six observed combinations; a new value stays watched.

## Next step

Dispatch pm-odd for T5 with the RED test first; the parent installs the result and the owner
commits. The other advisories remain open follow-ups.


## Revisions
- r1 2026-11-14T11:43:48Z gentle-orchestrator: create Q146 follow-up tracker for live defect and advisories
- r2 2026-11-14T11:56:02Z gentle-orchestrator: record T1-T3 delivery, RED/GREEN evidence and host suite result
- r3 2026-11-14T12:01:31Z gentle-orchestrator: record the --expect correction round (defect 2, T5)

## Gates
- q146-stall-monitor-fix-t5 PASS 2026-11-14T12:13:43Z planner ref=odd/tasks/q146-stall-monitor-fix.md r3; advisor-spec-pre + advisor-testing-pre raw PASS; active_terminals:146-159; buggy test:201-203
