# Q146 follow-up — stall monitor live defect, advisories, and the --expect correction

Route: pm-odd (WORKFLOW.md:146) | class: global tooling change | risk: low-medium (tooling only, no guard or contract)
ROUTE: global-tooling-change | intent: authorized change | route: workflow-odd-secure (pm-odd) | specialist: pm-odd | basis: WORKFLOW.md
Parent unit: `odd/tasks/q146-stall-monitor.md` (delivered, natively reviewed and approved at `f7f29ba`).

## Objective

Make the merged stall monitor obey the real Orca worker-list enum, carry the three advisories
that change behaviour, and make `--expect` actually watch the terminal it names.

## Defect 1 — settled workers were watched (fixed)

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

## Defect 2 — `--expect` was a no-op for every retained master (fixed)

Tier 2 ran
`orca-stall-watch.py --run run_4a65894b5aa7 --expect term_ad459e91-bf53-4abc-829e-44889fc862e6 --idle-minutes 1 --poll-seconds 15 --max-minutes 3`
against a master idle at its prompt for over an hour and got `TIMEOUT ... (rc 2)`.

Cause: `active_terminals` added an `--expect` handle only when no worker row mentioned it
(`handle not in known`). A retained master always has settled rows, so the handle was silently
dropped and nothing was watched — defeating the purpose of `--expect`, which exists so Tier 2
can nominate a terminal that received a brief or reply after its last report.

Rule now: **an `--expect` handle is always watched**, whatever its rows say, deduplicated with
the unsettled terminals; its dispatch id comes from any row for that terminal, `-` if none.

## Tasks

- [x] T1 real-value fixtures, live-defect reproduction, advisory tests (RED first).
- [x] T2 `is_settled` settles on the real enum; unknown values stay live.
- [x] T3 advisories R4-5, R3-002, R3-003.
- [x] T5 `--expect` is always watched; RED test with a settled row for the expected handle.
- [x] T4 checks, install, diff stat, proposed commit message. The owner commits `scripts/**`.
- [ ] T5c (BLOCKED, no execution surface) capture a real idle OpenCode 2 master tail as a
      fixture and confirm `classify_screen` against it — see Residual risks.

## Implementation contract

1. `SETTLED_TERMINAL_STATES = {"released", "reclaimable"}`,
   `SETTLED_WORKER_STATES = {"succeeded", "failed", "abandoned"}`,
   `SETTLED_DISPATCH_STATES = {"completed", "failed"}`; `is_settled` settles on any of them and
   leaves every unrecognised value live.
2. R4-5: `classify_screen` searches the whole normalised screen for `BUSY_MARKER`.
3. R3-002: child read with `errors="replace"`, `except (OSError, UnicodeDecodeError)`.
4. R3-003: `valid_worker_payload`; a broken envelope is `UNREADABLE worker-list` exit 0 while a
   valid empty result stays `TIMEOUT` exit 2.
5. `active_terminals` seeds from the unsettled rows, then adds EVERY non-blank `--expect` handle
   unconditionally, resolving its dispatch id from a row-keyed map built over all rows (settled
   or not), `-` when absent; dedupe. Docstrings and argparse help state it.

## Acceptance criteria

- A1 the six real combinations classify exactly as the table.
- A2 five settled rows plus one `ready/dispatched/retained` row reads ONLY the live terminal.
- A3 an unrecognised row is still watched.
- A4 the busy marker counts anywhere on screen; a plain idle screen stays idle.
- A5 `default_run_orca` never raises on a decode failure and passes `errors="replace"`.
- A6 `ok: false` / `error` payloads print `UNREADABLE worker-list` exit 0 and read no terminal;
  a valid empty result still exits 2.
- A7 an `--expect` handle with a SETTLED row is still watched, keeps that row's dispatch id, and
  reaches a `STALL` line when its screen is idle past the threshold.
- A8 an `--expect` handle no row mentions stays watched with `dispatch=-`.
- A9 an `--expect` handle that is ALSO an unsettled worker appears exactly once (one read per
  poll).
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

- Round 1 (`b20f0460`): RED `Ran 42 tests — FAILED (failures=9, errors=2)` with the live-defect
  test reading `{t-live, t-settled-0..4}`; GREEN `Ran 42 tests — OK`; `--help` exit 0. Host suite
  1040 tests / 9 failures, all outside this module.
- Round 2 (`cc58ff3b`): anchor MATCH (133 lines, exact last line); RED `Ran 45 tests — FAILED
  (failures=2)` — `test_expect_handle_of_a_settled_worker_is_still_watched` got `[]` where the
  handle was expected, and the `main()`-level case got `2 != 0` (`TIMEOUT ... after 55m`), i.e.
  the exact Tier 2 symptom; GREEN `Ran 45 tests — OK`; `--help` exit 0 showing the new wording;
  `py_compile` exit 0.
- Installed from result commit `2a8fae9f830fdda4af3294be1af1cb94759be3b0`
  (`scripts/orca-stall-watch.py +19/−7`, `tests/test_orca_stall_watch.py +40/−4`, 70 authored
  changed lines) on top of the round-1 working tree; still two UNTRACKED files, no commit.
- Host suite after both rounds (`host_test_run` runner `workflow-tests`): 1043 tests
  (= 998 + 45), **9 failures, byte-identical failure set to the round-1 run** on 1040 tests:
  `test_claude_overlay`, `test_derive_v2_config` (2), `test_orchestrator_prompt_source`,
  `test_verifier_split.Manifest` (the `verify/checkers/__pycache__` pollution). +3 tests and
  +0 failures: the module contributed zero host failures and all 45 of its tests were collected.
- Gate 2: named refused check. The PM session performed no install and no work-unit commit
  (`candidate_commits: []`), so post-code Gate 2 has no installed candidate to judge; it belongs
  to this parent install/commit step and was recorded rather than blocking.
- Gate 1: PASS (technical only) at `cc58ff3b`, advisor-spec-pre and advisor-testing-pre both PASS.

## Residual risks

- T5c UNPROVEN: no `orca` binary exists in the sandbox or in this read-only orchestrator session,
  so no live idle OpenCode 2 master tail could be captured and turned into a fixture. The
  `--expect` plumbing is now proven by test; whether a REAL idle master screen lacks the busy
  marker anywhere in its viewport is inferred, not observed. Re-run the Tier 2 positive control;
  if it still times out, capture `orca terminal read --terminal <handle>` output as a fixture and
  adjust `classify_screen`.
- The whole-screen busy scan trades a false STALL for a possible false negative: a stale
  `esc interrupt` retained in the viewport would hold a terminal classified busy forever. This
  fails quiet, which is the accepted direction for a coordinator watchdog.
- Live enum coverage is exactly the six observed combinations; a new value stays watched.

## Next step

Owner commits the two untracked files and re-runs the Tier 2 positive control. The other
advisories (R3-004..R3-007, R4-1..R4-4, R4-6, readability) remain open follow-ups.


## Revisions
- r1 2026-11-14T11:43:48Z gentle-orchestrator: create Q146 follow-up tracker for live defect and advisories
- r2 2026-11-14T11:56:02Z gentle-orchestrator: record T1-T3 delivery, RED/GREEN evidence and host suite result
- r3 2026-11-14T12:01:31Z gentle-orchestrator: record the --expect correction round (defect 2, T5)
- r4 2026-11-14T12:22:36Z gentle-orchestrator: record T5 delivery: RED/GREEN, host suite delta, T5c blocked

## Gates
- q146-stall-monitor-fix-t5 PASS 2026-11-14T12:13:43Z planner ref=odd/tasks/q146-stall-monitor-fix.md r3; advisor-spec-pre + advisor-testing-pre raw PASS; active_terminals:146-159; buggy test:201-203
