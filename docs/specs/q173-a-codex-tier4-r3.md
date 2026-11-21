# Q173 slice A Codex Tier 4 r3

Dispatch ctx_bdcfbc13b811, message msg_137c5be58bf2 (seq 784).

APPROVE — Q173 slice A, Tier 4 r3 with SECURITY

I reviewed all nine tracked diffs against HEAD 704078b, the complete 1224-line untracked broker/tests/q173-host-review-consent.test.ts, the specification, both prior reviews and the r2 implementation at 3dd4d19e without editing files or running tests/builds.
The residual MEDIUM F2 is closed, the original F1/F2 corrections remain intact, and I found no new blocking defect.
Slices B/C, real host-button activation proof and owner installation/manual gates remain outstanding and are not approved by this slice-A review.

FINDINGS
- Open findings: none; required fixes: none
- F2 residual — previously MEDIUM, now CLOSED — broker/src/sdd-service.ts:988-1053: bounded ID recognition separated from exact-shape admission; live session/agent ownership checked before the single synchronous delete at :1048; malformed same-origin evidence rejected afterward at :1049-1050
- Regression — broker/tests/q173-host-review-consent.test.ts:1100-1140: genuine minted pending ID plus extra key; INVALID, zero START/ack/ownership/audit creation; original-shape replay refused; fresh-ID same-harness success
- Differential determination: static, not an executed RED claim; r2 3dd4d19e calls parseHostApproval before lookup/delete and rejects the extra key without consuming P, so this new test reaches refusalOf on a successful original-shape replay and fails with “expected the review start to be refused”
- Original F1: still closed by fresh provider-negotiated target/evidence/tree and resolved-base comparisons, then dispatch of the bound pair; unchanged-HEAD workspace/index movement regressions retained
- Original F2: early synchronous burn still precedes payload/base/trace/scope/chain validation; original-argument replay regressions retained

SECURITY
- Cross-origin live-ID invalidation: no bypass found; session/agent mismatch at broker/src/sdd-service.ts:1042-1044 precedes deletion at :1048, including malformed evidence
- Foreign malformed control: broker/tests/q173-host-review-consent.test.ts:1142-1165 retains the owner's live entry and proves its subsequent successful use
- Expiry nuance: a foreign submission can delete an already-expired entry at broker/src/sdd-service.ts:1038-1040 before origin checking; no usable approval lost, equivalent to lazy expiry cleanup, no privilege gain and no blocking availability defect; documentation's non-consumption guarantee understood for live entries
- Wrong-agent control: broker/tests/q173-host-review-consent.test.ts:1167-1190 exercises authorized pm-odd identity, INVALID, then restored originating-agent success
- Capacity control: broker/tests/q173-host-review-consent.test.ts:1192-1224 proves typed overflow at 256 and oldest-entry preservation
- Authority unchanged: raw caller consent excluded; provider granted selected only through Q162 reservation or validated owner-approval path; no new grant/ack channel
- Single-use unchanged: no await between recognition/origin check/delete; failures and duplicate submissions cannot restore approvals; reservation failure compensation and ownership-before-finalize retained
- Trust boundary unchanged: intentional broker-wire hostApproval admission, trusted owner-installed plugin assertion, no cryptographic button proof or protection against arbitrary same-user socket clients
- Documentation correction at docs/config-manifest-host-tools.md:375-389 consistent with recognizable same-origin invalidation; no nonce/crypto claims added
- Remaining activation prerequisites: real model-schema/execute-input filtering, awaited host assertion and rejection semantics, effective ask policy, exact visible owner identity and no-prompt pre-approval ordering in slices B/C; no partial-pair deployment or manual-gate certification

VERIFICATION
- Reviewer execution: source/diff inspection only; no tests, builds, edits, staging or commits
- Tier 2 supplied evidence: 2551 total, 2542 pass, 9 skip, 0 fail; build exit 0; clean diff check
- Master supplied evidence: focused 125/0; full suite limited to three sandbox EACCES failures; advisor-security-post PASS
- Evidence distinction: supplied execution results, not independently reproduced reviewer proof

Risk: item 2 (consent/security boundary), item 3 (broker/tool contract), item 4 (single-use concurrency)

## Key Learnings
1. Recognizable same-origin approval IDs must be invalidated before malformed-shape rejection
2. Removing already-expired foreign entries cannot consume a live approval

