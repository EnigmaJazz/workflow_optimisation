I reviewed the nine-file uncommitted Q171 candidate at 6ad0009 against contracts 1–7 and AC1–AC7 without editing files or running tests/builds.
I found a HIGH production-schema blocker, a missing required deadline regression, and incomplete/misleading bridge documentation; the fixture changes only host_orca_report.description.
Correction and owner-only integration acceptance remain outstanding, so VERDICT: CHANGES (FLAWS_FOUND).

## Numbered findings

1. HIGH — broker/src/orca.ts:319–320,386–408: the parser rejects actual installed ask receipts
   The candidate accepts exactly {ok,result} and requires result.outcome, a field fabricated by its fixtures
   Installed question-handler.js:46–47 prints the full runtime response; cli/format.js:64–69 and cli/computer-format.js:42–47 preserve it
   Installed shared/runtime-rpc-envelope.js:19–26 defines successful top-level keys {id,ok,result,_meta}, with _meta.runtimeId
   Installed main/chunks/orcad-migration-source-retention-CC5d8zdU.js:2 contains ordinary pending producers returning exactly {answer:null,messageId,threadId,timedOut:true,cancelled:false,connectionLost:false,timeoutMs}; ordinary answered producers additionally return answerMessageId, with a string answer and timedOut:false; neither produces outcome
   Consequently every ordinary real receipt fails at the top-level key check, and would fail again at the result check even after stripping metadata: pending never becomes awaiting_reply and genuine answers regress to unconfirmed
   Required correction: source-derived envelope/result validation and fixtures, deriving the internal outcome rather than requiring a nonexistent wire field
   Result base allowlist: answer,messageId,threadId,timedOut,cancelled,connectionLost,timeoutMs; answered variant adds answerMessageId; compatibility variants add legacyCompatibility and transport metadata must be validated where emitted
   cancelled:true or connectionLost:true must force unconfirmed, as must legacyCompatibility.resumeRequired:true / exit 75; see installed question-handler.js:56–59,69–101
   Do not repair this merely by allowing unknown keys: validate the actual cancellation/compatibility discriminators

2. MEDIUM — broker/tests/broker-client.test.ts:124–146: AC3's beyond-old-deadline regression is absent
   Bun.sleep(25) returns before the former 30,000 ms deadline and would pass with the old request timer; the constant assertion alone does not exercise timer selection
   Required correction: controlled-clock advance past 30,000 ms, then one delayed response before 130,000 ms, asserting exactly one resolution and no timeout/retry
   Verifier V01 is not valid merely because a 25 ms real sleep exists: the spec forbids real 60-second sleeps, not every sleep; its underlying AC3 coverage concern is nevertheless real

3. LOW — docs/config-manifest-host-tools.md:413–424: required wording omitted and verification falsely asserted
   The spec explicitly requires the same complete tool-description addition in the bridge documentation
   The table omits ending the current turn and prohibiting inferred consent, option selection, and dependent work before an explicit answer
   Line 423 says the installed schema was verified at Tier 2, but Tier 2 explicitly confirmed it was NOT verified
   Required correction: insert the specified wording verbatim and replace the unsupported verification claim with actual evidence

## Contract verdicts

- 1 MET — fixed --json only for ask; existing binary, validation, encoding, probe and process constants unchanged
- 2 NOT_MET — safe bounded parsing placement, but wrong producer schema (finding 1)
- 3 NOT_MET — fabricated fixture passes; actual pending receipt cannot reach awaiting_reply
- 4 NOT_MET — synthetic empty/string answers handled correctly, but installed answered receipts rejected
- 5 MET for reviewed fail-closed paths — malformed/negative receipts remain unconfirmed; preserve this during correction
- 6 MET — only OPERATION_TIMEOUT_MS.orcaReport added, 130,000 > 15,000 + 90,000
- 7 MET — server routing/envelope and plugin execute unchanged; no new operation/resume/store/retry/poll capability
- Separate exact-description requirement NOT_MET in bridge docs, MET in tool description and fixture

## Acceptance verdicts

- AC1 NOT_MET — synthetic pending receipt test only, incompatible with installed producer
- AC2 NOT_VERIFIABLE in full — V1 passthrough/no-approval and exact description pinned; no new V2 pending-passthrough assertion, and no valid production receipt
- AC3 NOT_MET — budget correct, required controlled-clock >30 s scenario missing
- AC4 NOT_MET — old non-ask argv preserved and synthetic answers tested, but real inline answers rejected
- AC5 NOT_MET in full — many negatives covered, but required table incomplete (for example null envelope, missing timedOut/answer, and stderr timeout words without JSON); classifier/parser composition is statically fail-closed
- AC6 MET — empty-stdout clean-exit fixture replaced with unconfirmed assertions
- AC7 MET by code inspection and Tier 2 REPORTED checks — existing admission/liveness/validation retained, no parser-induced resend

## SECURITY

- Reviewed malformed/cancelled/connection-loss/legacy/truncated/process-timed-out inputs cannot yield awaiting_reply, delivered:true or answered:true through the current classifier; the incompatible schema is an availability/correctness blocker, not an execution bypass
- --json is a fixed broker-owned argv literal; receipt, answer, refusal and stderr strings are data, never executed
- No new operation, permission, caller-controlled timeout or executable continuation; authorization, live-dispatch checks and output caps/redaction retained
- orcaReport is the only client deadline entry changed; worker_done/heartbeat broker process deadlines unchanged
- Pending never grants consent; manual gates and owner-only delayed-answer acceptance remain uncertified
- Risk: items 2/3 — security-sensitive broker classification and shared client/tool contract

## Verification and size

- No tests/builds run by this reviewer; Tier 2 reports full broker suite 2480 pass / 0 fail and build green
- RED-first evidence is writer-reported in odd/tasks/q171-orca-ask-timeout.md:32, not independently observed
- Verifier V02 remains non-blocking on supplied evidence: environmental EACCES, no demonstrated candidate causality
- Fixture diff independently checked: only host_orca_report.description changed
- Size: 672 authored lines, mostly tests; no artificial split required for comprehension, but an explicit owner size exception is needed under the recorded cap (tracker:53); if no exception, the client-deadline behavior with its tests is a coherent independent first slice
