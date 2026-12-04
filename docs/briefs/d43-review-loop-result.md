# D43 Review-Loop Analysis — Q178 S2A-4b-2b-3b

Base commit: `da9936dce654f9a38ff9d393d3a8a1588411b009` (reviews against `ef9cf9dc`).
Artifacts reviewed: `s2a4b2b3b-plan-review-r1..r10.txt` (10 rounds, approved r10) and `s2a4b2b3b-0-review-r1..r4.txt` (4 rounds, still open at r4), plus their `-brief.md` files and `q178-s2a4b2b3b-plan.md`.
Counting rule: `Rounds to close` = `close_round - found_round` (`open (4+)` if still open after diff-r4). Distinct defects raised under Codex's reused `B4` label are listed on first appearance.

## Blockers (Steps 1–3)

| ID | Round found | Class | Rounds to close | PARTIAL | One-line reason (`file:line`) |
|---|---|---|---|---|---|
| `plan-B1` | plan-r1 | `SPEC_GAP` | 2 (r3) | yes | Incomplete/contradictory serve-row test inventory: S13 misclassified as refusal; missed D9b, S11b, lock-lifetime, direct literals (`odd/tasks/q178-s2a4b2b3b-plan.md:41-45`; `broker/tests/v2-reviewer-server.test.ts:11639,1695-1697`) |
| `plan-B2` | plan-r1 | `PROOF_GAP` | 5 (r6) | yes | Serve/refusal test rows could pass a launcher that published early or unlinked staging before reap (`odd/tasks/q178-s2a4b2b3b-plan.md:85-101,157-171`) |
| `plan-B3` | plan-r1 | `REAL_USE` | 3 (r4) | yes | Success terminal omitted staged-record disposal and exit-6 override masked commit/after-listen refusals (`scripts/start-secure-opencode-v2-reviewer:2122-2137,3385-3404`); prod fix landed r3, r3–r4 tail was B3x test row |
| `plan-B4` | plan-r1 | `REAL_USE` | 4 (r5) | yes | Wired temp unlink and recovery readback ran before stop/reap, and `v2r_remove_commit_temp` returned 0 on mode-000 dir (`scripts/start-secure-opencode-v2-reviewer:1958-2137`); core cleanup order closed r5 |
| `plan-B5` | plan-r1 | `PROOF_GAP` | 3 (r4) | yes | S1 lock-argument order, P1 PREPARE entry marker, and B2s credential probe boundaries were test-proof/oracle gaps (`odd/tasks/q178-s2a4b2b3b-plan.md:44,116-118`; `broker/tests/v2-reviewer-server.test.ts:10354-10397`) |
| `plan-B6` | plan-r1 | `SPEC_GAP` | 1 (r2) | no | Plan pre-rendered real-bootstrap staged record before launch, but launcher generates start ID at runtime (`scripts/start-secure-opencode-v2-reviewer:3229-3242`) |
| `plan-B7` | plan-r1 | `SPEC_GAP` | 2 (r3) | yes | Plan marked A11w CARRY, but `serve_forever` double and fake-nono lock wrapper hang once serve succeeds (`broker/tests/v2-reviewer-server.test.ts:290-295,4625-4635`) |
| `plan-B8` | plan-r2 | `IMPL_ERROR` | 2 (r4) | yes | Master split 3b-1a to publish before updating assertions, violating the independently green commit rule (`odd/tasks/q178-s2a4b2b3b-plan.md:177-188`) |
| `plan-B4 (r5a)` | plan-r5 | `REAL_USE` | 1 (r6) | no | D3 ordered `stop_server` and reap after any publisher return, killing a healthy server after well-formed COMMIT (`odd/tasks/q178-s2a4b2b3b-plan.md:80-88,102-125`) |
| `plan-B4 (r5b)` | plan-r5 | `PROOF_GAP` | 1 (r6) | no | A5r lacked a post-verdict checkpoint and wired early-unlink mutation RED (`odd/tasks/q178-s2a4b2b3b-plan.md:211-212,231`) |
| `plan-B9` | plan-r5 | `REAL_USE` | 3 (r8) | yes | Refusal stderr writes held operation lock under backpressure (`odd/tasks/q178-s2a4b2b3b-plan.md:114-128`; `broker/tests/v2-reviewer-server.test.ts:11086-11141`); lock release fixed r6, r6–r7 were M-B9 proof churn |
| `plan-B4 (r6a)` | plan-r6 | `PROOF_GAP` | 2 (r8) | yes | M-B4 mutant could race stub exit without logging `.term`, and r7 stated conflicting TERM assertions (`odd/tasks/q178-s2a4b2b3b-plan.md:174-180,236`) |
| `plan-B4 (r6b)` | plan-r6 | `PROOF_GAP` | 1 (r7) | no | A5w stub marker did not prove parent `reap_server` finished before recovery readback (`odd/tasks/q178-s2a4b2b3b-plan.md:161-172,230`) |
| `plan-B4 (r6c)` | plan-r6 | `REAL_USE` | 1 (r7) | no | Accepted-COMMIT success terminal disarmed traps and closed lock before classifying child status (`odd/tasks/q178-s2a4b2b3b-plan.md:103-111`; `spec-r9:325-327`) |
| `plan-B4 (r7c)` | plan-r7 | `REAL_USE` | 3 (r10) | yes | Recovered pub (a) disarmed traps/lock early (r7), fell through to `refuse 8` (r8), and read pre-reap `V2R_STOP_FORWARDED` giving exit 9 on orderly status 143 (r9) (`odd/tasks/q178-s2a4b2b3b-plan.md:96-129`; `scripts/start-secure-opencode-v2-reviewer:3313-3340`) |
| `diff-B1` | diff-r1 | `IMPL_ERROR` | 1 (r2) | no | Dormant exit-9 diagnostic sentence did not match spec r9 (`scripts/start-secure-opencode-v2-reviewer:2035`; `spec-r9:325-327`) |
| `diff-B2` | diff-r1 | `IMPL_ERROR` | open (4+) | yes | New stub modes 500d at prompt (r1), exited before absence reply/swapped markers (r2), failed Z0-9 ECONNRESET (r3) (`broker/tests/v2-reviewer-server.test.ts:216-264,333-385`); r4 tail was mutation-timeout proof gap |
| `diff-B3` | diff-r1 | `IMPL_ERROR` | 1 (r2) | no | Staged-record renderer hardcoded `"1"x64` digests instead of anchor digests and missed mode 0600 (`broker/tests/v2-reviewer-server.test.ts:228-240,546-568`) |
| `diff-B4` | diff-r1 | `PROOF_GAP` | open (4+) | yes | Static source tests Z0-1/Z A8 accepted hypothetical D2 ordering faults even though launcher code already had the right order (`broker/tests/v2-reviewer-server.test.ts:528-544,12753-12772`) |
| `diff-B5` | diff-r1 | `PROOF_GAP` | 1 (r2) | no | C1 mutation test called temp helper directly instead of through real COMMIT seam (`broker/tests/v2-reviewer-server.test.ts:13136-13152`) |
| `diff-B6` | diff-r1 | `IMPL_ERROR` | open (4+) | yes | Test finalizer raced `child.exited` (r1–r2), polled null `exitCode` on SIGKILL skipping restore (r3), and leaked dangling process on Z0-9 timeout breaking next test (r4) (`broker/tests/v2-reviewer-server.test.ts:13271-13306,13392-13423`) |

Totals (21 blockers): `REAL_USE` = 6, `SPEC_GAP` = 3, `IMPL_ERROR` = 5, `PROOF_GAP` = 7; 13 of 21 returned as `PARTIAL`.

## Step 4 — Codex rounds D43 would have saved

Actual rounds spent: **14** (**10** plan rounds r1–r10 + **4** diff rounds r1–r4, with diff still unapproved at r4).

- **Under D43 with the two-rounds-per-artifact assumption (4 rounds total: 2 plan + 2 diff):** **10 rounds saved** (**8** on the plan: r3–r10; **2+** on the 3b-0 diff: r3–r4+, plus avoided r5+).
- **Under `PROOF_GAP` non-blocking alone (without a 2-round cap, on the recorded rounds):**
  - **Plan (0 rounds saved directly):** Every round r1–r9 still had a live `REAL_USE` blocker (`B3`/`B4` in r1–r2; `B4` in r3–r4; `B4 (r5a)`/`B9` in r5; `B4 (r6c)` in r6; `B4 (r7c)` in r7–r9). Dropping `PROOF_GAP` removes 5 of 15 plan blockers (`B2`, `B5`, `B4 (r5b)`, `B4 (r6a)`, `B4 (r6b)`) plus the proof tails of `B3` (r3) and `B9` (r6–r7), which indirectly drove plan bloat (662 → 1,764 lines) and the r6 rewrite.
  - **Diff 3b-0 (0 to 2+ rounds saved):** `diff-B4` (all 4 rounds), `diff-B5` (r1), and `diff-B2`'s r4 mutation-timeout tail drop out. If test-harness `IMPL_ERROR`s (`diff-B2` r1–r3, `diff-B6` r1–r4) still block because they break `bun test`, **0** of r1–r4 are saved directly; if D43 restricts blockers strictly to production/spec breaks (`diff-B1` only, closed at r2), **2+** rounds (r3–r4+) are saved.

## Step 5 — `REAL_USE` blockers D43 would have let through (main risk)

- **From D43's `PROOF_GAP` filter alone:** **0 directly.** All 6 `REAL_USE` blockers violate real owner behaviour or spec r9 and remain valid blockers under D43. (Indirect risk: weaker test/mutation oracles like `plan-B2` or `diff-B4` could allow a later regression to pass tests unnoticed.)
- **From capping review at two rounds per artifact (stopping plan review after r2):** **All 6 `REAL_USE` blockers** were still open or not yet introduced after plan r2 and would have slipped into implementation unverified or undetected:
  1. **`plan-B3` (r2 PARTIAL → fixed r3):** After-listen wire-exchange refusal could still exit 6 instead of 8 (`scripts/start-secure-opencode-v2-reviewer:3392-3394,3429-3440`).
  2. **`plan-B4` (r2–r4 PARTIAL → closed r5):** Wired temp unlink, recovery readback for (b)/(c)/(d), and inline REFUSE/PREPARE/ADMIT cleanup still ran before stop and reap, and `v2r_remove_commit_temp` masked mode-000 failures (`scripts/start-secure-opencode-v2-reviewer:1958-2137`).
  3. **`plan-B4 (r5a)` (found r5):** D3 called `stop_server` after well-formed COMMIT, killing a healthy published server and masking status 143 as orderly (`odd/tasks/q178-s2a4b2b3b-plan.md:80-88,102-125`).
  4. **`plan-B9` (found r5):** Refusal diagnostics wrote to stderr with the operation lock held, blocking the next owner operation under stderr backpressure (`odd/tasks/q178-s2a4b2b3b-plan.md:114-128`; `broker/tests/v2-reviewer-server.test.ts:11086-11141`).
  5. **`plan-B4 (r6c)` (found r6):** Accepted-COMMIT terminal disarmed traps and closed the lock before classifying child status (`odd/tasks/q178-s2a4b2b3b-plan.md:103-111`; `spec-r9:325-327`).
  6. **`plan-B4 (r7c)` (found r7, PARTIAL r8–r9):** Recovered publication (a) disarmed traps/lock before classification (r7), fell through to `refuse 8` (r8), and used a stale pre-reap `V2R_STOP_FORWARDED` snapshot that turned an orderly forwarded stop (status 143) into exit 9 (r9) (`odd/tasks/q178-s2a4b2b3b-plan.md:96-129`; `scripts/start-secure-opencode-v2-reviewer:3313-3340`).
- **On diff 3b-0:** **0 `REAL_USE` blockers** existed (3b-0 did not wire serve publication; its only production/spec defect, `diff-B1`, was caught in r1 and closed in r2).
