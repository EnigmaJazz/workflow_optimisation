# Q146 follow-up — stall monitor live defect and advisories

Route: pm-odd (WORKFLOW.md:146) | class: global tooling change | risk: low-medium (tooling only, no guard or contract)
ROUTE: global-tooling-change | intent: authorized change | route: workflow-odd-secure (pm-odd) | specialist: pm-odd | basis: WORKFLOW.md
Parent unit: `odd/tasks/q146-stall-monitor.md` (delivered, natively reviewed and approved, merged at `f7f29ba`).

## Objective

Make the merged stall monitor obey the real Orca worker-list enum, and carry the three review
advisories that change behaviour.

## Defect found in the first live run (Q146)

The first live run exited immediately with `UNREADABLE structworker_026e27fe...` for a worker
that was already finished. `is_settled` recognised only `terminalState: reclaimable` and a
`worker_done` state, so every finished-but-retained worker stayed in the watched set, its
terminal read failed, and the run aborted on the first dead handle.

Real `orca orchestration worker-list` values on that run
(`workerState, dispatchStatus, terminalState -> count`):

| workerState | dispatchStatus | terminalState | count | actually |
|---|---|---|---|---|
| succeeded | completed | retained | 39 | settled |
| succeeded | completed | released | 36 | settled |
| failed | failed | retained | 19 | settled |
| abandoned | failed | retained | 3 | settled |
| failed | failed | released | 2 | settled |
| ready | dispatched | retained | 1 | **live** |

Only the last combination is a live worker.

Evidence source: the coordinator's transcription from the tracker repository
(`~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/TODO.md`, Q146
"Defect found in first live run"). That path is not readable from this session
(`Permission denied`), so the six combinations above are authoritative as supplied.

## Tasks

- [x] T1 (writer, RED first) real-value fixtures, the live-defect reproduction, and the
      advisory tests, all failing against the pre-fix code.
- [x] T2 (writer) `is_settled` settles on the real enum; unknown values stay live.
- [x] T3 (writer) the three behaviour-changing advisories R4-5, R3-002, R3-003.
- [ ] T4 (parent) checks, install, diff stat, proposed commit message — checks below; the
      owner commits `scripts/**`, so the commit stays pending on the owner.

## Implementation contract

1. Settled constants become
   `SETTLED_TERMINAL_STATES = frozenset({"released", "reclaimable"})`,
   `SETTLED_WORKER_STATES = frozenset({"succeeded", "failed", "abandoned"})`,
   `SETTLED_DISPATCH_STATES = frozenset({"completed", "failed"})`;
   `is_settled` returns True for any of them and False for every unrecognised value
   (`ready`/`dispatched`/`retained` and anything unknown stays live: fail closed, never silent).
2. R4-5: `classify_screen` searches the WHOLE normalised screen for `BUSY_MARKER`, not the last
   five non-empty lines. A working TUI renders that marker somewhere on screen, so a marker
   scrolled out of a five-line tail can no longer compose with volatility normalisation into a
   false `STALL`. Normalisation keeps its idle-hash job unchanged.
3. R3-002: the child process is read with `errors="replace"`, and `default_run_orca` catches
   `(OSError, UnicodeDecodeError)` so a decode problem degrades to the one-line `UNREADABLE`
   result instead of a traceback.
4. R3-003: a payload that is not a dict, has `ok is not True`, or carries `error`/`errors` is
   reported as `UNREADABLE worker-list` (exit 0). A valid empty result stays a clean `TIMEOUT`
   (exit 2): only a broken envelope is loud.
5. No new dependency, no terminal input, no release, no restart.

## Acceptance criteria

- A1 the six real value combinations classify exactly as the table above.
- A2 a worker list of five settled rows plus one `ready/dispatched/retained` row reads ONLY the
  live terminal (the live-defect reproduction; RED before the fix).
- A3 a row with unrecognised values is still watched.
- A4 `classify_screen` finds the marker anywhere on the screen and still reports a plain idle
  screen as idle.
- A5 `default_run_orca` never raises on a decode failure and requests `errors="replace"`.
- A6 `ok: false` and `ok: true` with an `error` key print `UNREADABLE worker-list` and exit 0
  without reading any terminal; a valid empty result still exits 2.
- A7 the existing suite keeps passing (no regression in the other 32 tests).
- A8 `python3 scripts/orca-stall-watch.py --help` still exits 0.

## Authorized scope

- `scripts/orca-stall-watch.py`
- `tests/test_orca_stall_watch.py`

## Non-goals

- R3-001 (refuted), R3-004..R3-007, R4-1, R4-2, R4-3, R4-4, R4-6 and the three readability
  suggestions: no change in this unit.
- No `docs/TODO.md`, `docs/PLAN.md`, `ROUTER-LOG.md` or other tracker edit by the writer.

## Checks

- `python3 -m unittest tests.test_orca_stall_watch -v`
- `python3 scripts/orca-stall-watch.py --help`

## Execution record

- Route validated: `global tooling change` + `pm-odd` agrees with WORKFLOW.md.
- Unit-start anchor: MATCH on `feat/q146-stall-watch` @ `b20f0460`, tracker 98 lines, last line
  exact — no convention exception was needed this time.
- RED (pre-fix, writer sandbox `ses_e261fabf5ffeh9tzTxXdrdXQ4i`):
  `Ran 42 tests — FAILED (failures=9, errors=2)`; the live-defect test observed the read set
  `{t-live, t-settled-0..4}`, i.e. it read every settled terminal, reproducing the abort.
- GREEN (post-fix, same sandbox): `Ran 42 tests — OK` (32 pre-existing + 10 new);
  `--help` exit 0.
- Installed from result commit `319945850954d72dd8f4e23b5d8dee1dfff01ead`
  (`scripts/orca-stall-watch.py +32/-15`, `tests/test_orca_stall_watch.py +154/-15`,
  216 authored changed lines) as two UNTRACKED working-tree files; no commit.
- Host suite (`host_test_run` runner `workflow-tests`, 1040 tests = 998 + 42): 9 failures, all
  outside this module. Against the previous run on the same worktree (8 failures over 998
  tests), the delta is exactly +1 and that one is `test_verifier_split.Manifest`, the known
  `verify/checkers/__pycache__` pollution; the stall-watch module therefore contributed zero
  failures on the host and all 42 of its tests were collected.
- Pre-existing/environmental failures unchanged: `test_claude_overlay`,
  `test_derive_v2_config` (2), `test_orchestrator_prompt_source`.

## Residual risks

- The whole-screen busy scan trades a false STALL for a possible false NEGATIVE: a stale
  `esc interrupt` left in a long scrollback would keep a terminal classified busy forever. This
  fails quiet, not loud, and is the accepted direction for a watchdog whose cost of a false
  STALL is a spurious coordinator wake-up.
- Live enum coverage is exactly the six observed combinations; a new `workerState` value stays
  watched (fail closed) and would resurface as an `UNREADABLE <terminal>` rather than silence.

## Next step

Owner reviews the two untracked files and commits them with the proposed message; no further
writer round is authorized. R3-004..R3-007, R4-1..R4-4, R4-6 and the readability suggestions
remain open follow-ups.


## Revisions
- r1 2026-11-14T11:43:48Z gentle-orchestrator: create Q146 follow-up tracker for live defect and advisories
- r2 2026-11-14T11:56:02Z gentle-orchestrator: record T1-T3 delivery, RED/GREEN evidence and host suite result
