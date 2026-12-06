D42 dispatch gate diff review (Codex Tier 4, round 1 of 2, D43). Do not run tests. Do not change any file.

Repository: this worktree (tracker, branch Enigmajazz/multi-tier-orchestration-spec). Candidate: the uncommitted `git diff -- scripts/dispatch-worker.sh` and the new untracked file `tests/test_dispatch_draft_gate.py`. Read CLAUDE.md and roles/tier-2.md "Tier 3 draft (D42)" first.

Purpose (owner 06/12/26): make the D42 rule mechanical in every repository. An implementation dispatch must name the Tier 3 plan draft (`--plan-draft <file>`) or give a reason it is routine (`--routine "<reason>"`). Gated dispatches: `--tier3-mode implement`, `--agent opencode2`, any `--terminal` re-prompt of a master. Codex and Tier 3 draft dispatches are not gated. Both flags are consumed by the script and never forwarded to `orca`. Text inside a `--spec` value is never read as a flag. Each gated choice is appended to a TSV log (`WORKFLOW_DISPATCH_DRAFT_LOG`, default `~/orca/plan-drafts/dispatch-log.tsv`). Refusals: no flag on a gated dispatch, blank routine reason, missing or empty draft file (exit 3); both flags, or a flag on an ungated dispatch (exit 2).

Tier 2 results: `python3 -m unittest tests/test_dispatch_draft_gate.py` Ran 8 OK; `bash -n` clean.

Threat model (D41). In scope: an implementation dispatch passes the gate without a draft or reason; a legitimate dispatch is refused or its arguments reach `orca` changed (dropped, reordered, gate flags forwarded); a `--spec` value that contains flag text changes gate behaviour; a later part of the script still reads the original argument vector; the tests are vacuous. Out of scope: a hostile same-user process, forged log rows, a malicious draft file, wording style. Report a finding beyond it as OUT_OF_SCOPE, one line, never blocking.

Blocker bar (D43): a BLOCKER only for a real-use failure inside the threat model, with the scenario and path:line. A test-proof gap is NON-BLOCKING.

Return findings under BLOCKER, NON-BLOCKING, OUT_OF_SCOPE, then "VERDICT — APPROVE" or "VERDICT — CHANGES REQUIRED". Send worker_done with the full report in the body.
