# Q171 — Preserve delivered questions after the ask wait expires

## Recommendation

Keep the fixed 60-second ask wait, request machine-readable output, and distinguish a delivered question awaiting an answer from an unconfirmed send. Return a typed pending result, tell the master not to resend, and let it end its turn awaiting the coordinator's answer in that same terminal. Also fix the earlier, independent 30-second plugin-client deadline.

No edits, tests, builds, commits, or manual-gate approvals were performed. Baseline: fix/q171-orca-ask-timeout at 6ad0009.

## Verified behavior

- broker/src/orca.ts:40-44 fixes the CLI wait at 60,000 ms and process deadline at 90,000 ms; :150-168 builds ask without --json.
- The installed CLI implementation, /opt/Orca/resources/app.asar.unpacked/out/cli/handlers/orchestration/question-handler.js:46-55, prints the runtime response envelope only with --json; otherwise it prints an answer when non-null.
- Its ordinary timeout path (:69-94) sets exit code 1. Without --json it writes this stderr diagnostic: "ask timeout after 60000ms; question is still pending (messageId: <id>). Resume waiting; do not ask again:" followed by a resume command. A normal unanswered timeout does not print a JSON receipt to stdout.
- With --json, the envelope is printed before exit code 1. The relevant pending shape is {ok:true,result:{messageId:"<existing question id>",answer:null,timedOut:true,...},...}; this is a source-derived shape, not a captured live timeout fixture. Cancellation also exits 1 (:95-102), and a legacy resume-required path exits 75 (:56-59), so exit code alone cannot establish delivery or answer.
- broker/src/service.ts:5388-5407 sets delivered = status === 0 && !processTimedOut, and answered = delivered for asks. Thus a delivered pending question becomes delivered:false/answered:false; the process timedOut field remains false when only Orca's internal wait expired.
- broker/src/server.ts:776-803 wraps that returned object in {version:1,id,ok:true,result}; it does not turn delivered:false into a broker error. The plugin, opencode/plugins/lib/tool-specs-host-ops.ts:410-414, simply stringifies the broker response.
- An earlier failure exists: opencode/plugins/lib/broker-client.ts:102-133 has no orcaReport override; :146 defaults to 30,000 ms and :309-326 rejects and removes the pending request on expiry. tool-runtime.ts:54-56 supplies no override. Therefore the master can lose the result before the 60-second wait ends.
- The tool description (:386-397) says "Returns JSON" but gives no timeout/no-resend/terminal-wait instruction. The installed orchestration guide says to resume the same message ID after timeout, not recreate the question; this bridge exposes no resume input. No repository master-specific timeout policy was found in the inspected prompt/configuration sources.

The reported duplicate inbox entries and unreliable reply delivery are dispatcher-provided incident evidence, not independently reproduced here.

## Minimal implementation contract

1. Add fixed --json to ask argv only. Keep the same binary, existing validation, options encoding, dispatch probe, and timeout constants.
2. Add a small typed ask-result parser in orca.ts and call it from buildOrcaReportOp. Parse bounded complete stdout before presentation truncation/redaction, not stderr prose. Require a JSON object, ok:true, an object result, a bounded nonempty messageId, correctly typed timedOut and answer fields, and a coherent outcome; cancellation/connection-loss/legacy-resume signals must never become awaiting_reply or answered.
3. For process status 1, process timedOut:false, and a valid receipt with result.timedOut:true and answer:null, return:
   {delivered:true, answered:false, askState:"awaiting_reply", messageId:"<receipt id>", status:1, timedOut:false}.
   Preserve existing identity and diagnostic fields. Here delivered means question committed to Orca, NOT read, answered, approved, or applied; askState carries the application-level wait timeout, while timedOut retains its existing process-deadline meaning.
4. For a validated ordinary answered receipt with status 0, timedOut:false, and a string answer, return askState:"answered", delivered:true, answered:true, messageId and a bounded/redacted answer. An empty string is still a string; never test answer truthiness.
5. Non-JSON, malformed/incomplete/truncated stdout, ok:false, absent question identity, contradictory fields, unexpected exit status, cancellation, connection loss, or broker process timeout must NOT claim delivered:true or answered:true. Return askState:"unconfirmed" with delivered:false/answered:false and existing diagnostics; document that false here means unproven, not proof that nothing landed. Do not automatically resend in this state either: ask the coordinator to reconcile existing delivery.
6. Add only OPERATION_TIMEOUT_MS.orcaReport = 130_000 in the shared plugin client. This exceeds the fixed 15-second probe plus 90-second ask process bound, with 25 seconds of response margin; leave other operations/defaults unchanged. A larger ask wait alone would not fix the client deadline or delivery misclassification.
7. Keep server.ts routing/envelope behavior and plugin execute behavior unchanged: the pending result is data, not an exception. No new operation, resume API, durable question store, retry engine, poll loop, or terminal-control capability.

## Exact tool-description addition

"For ask, the broker waits at most 60 seconds. If askState is awaiting_reply, the question was delivered but has not been answered: retain messageId, do not call ask again or resend the question, and end this turn waiting for the coordinator's answer in this same terminal. Do not infer consent, select an option, or continue dependent work before an explicit answer arrives. If askState is unconfirmed or the tool itself times out, delivery is unknown: do not automatically resend; report the uncertainty in this terminal for coordinator reconciliation. answered is true only when an answer was actually returned."

Use the same wording in the bridge documentation. Waiting means yielding the current turn, not running another blocking tool or repeatedly printing the consent labels.

## Acceptance criteria and RED-first tests

- AC1: A live probe followed by the valid status-1 pending JSON fixture produces awaiting_reply/delivered:true/answered:false with the exact receipt ID and process timedOut:false. Assert exactly two spawns: one probe and one ask, with no resend/resume/check.
- AC2: Both plugin adapters expose that structured result unchanged inside the broker envelope, without throwing or requesting a second human approval. Pin the description's no-resend, same-terminal, no-inferred-consent instructions.
- AC3: The fixed client operation deadline is 130,000 ms and exceeds ORCA_PROBE_TIMEOUT_MS + ORCA_ASK_SPAWN_TIMEOUT_MS. A controlled-clock delayed response beyond the old 30-second deadline must resolve once; no real 60-second sleeps or live inbox mutation.
- AC4: Valid inline answers still reach the master; worker_done and heartbeat retain their previous argv, result semantics, and deadlines. Ask with and without options retains all previous flags except the intentional fixed --json addition.
- AC5: Negative fixture table covers status 1 with stderr timeout words but no JSON; malformed JSON; array/null envelopes; ok:false; missing/invalid messageId; missing/wrong-type timeout/answer; cancellation/connection loss; contradictory answer-plus-timeout; unexpected nonzero status; truncated stdout; and process timedOut:true even with apparent receipt text. None may produce awaiting_reply, delivered:true, or answered:true.
- AC6: A clean exit 0 without a valid answer receipt must not claim answered:true. Replace the existing empty-stdout "ask reports answered only when the CLI exited cleanly" fixture at broker/tests/orca-report.test.ts:399-409; exit success is not answer evidence.
- AC7: Existing liveness refusals, per-type field validation, fixed argv, access class and admission tests remain green; parser errors cannot trigger another send.

Implementer must first add the pending-receipt and client-deadline tests and observe RED, then implement and observe GREEN with the focused tests and full broker suite. Pin negative cases as regressions; do not claim every already-correct negative case should fail before the fix. Validate the fixture shape against the installed CLI contract without creating a production consent question.

Owner-only integration acceptance: delay coordinator handling past 60 seconds, verify exactly one inbox question, observe awaiting_reply in the master's terminal, then deliver an explicit answer in that terminal and verify dependent work starts only afterward. This is a manual acceptance check, not an agent-certified gate.

## Files to touch

- broker/src/orca.ts — fixed ask --json and typed receipt parser.
- broker/src/service.ts — ask-only result classification.
- opencode/plugins/lib/broker-client.ts — fixed orcaReport deadline.
- opencode/plugins/lib/tool-specs-host-ops.ts — description wording.
- broker/tests/orca-report.test.ts — receipt, negative and unchanged-message regressions.
- broker/tests/broker-client.test.ts — budget and delayed-response regression.
- broker/tests/sandbox-tool-contract.test.ts — plugin passthrough and description coverage using existing test patterns.
- docs/config-manifest-host-tools.md, section 5f — result meanings and terminal-wait instructions.

No server.ts, payload schema, permission fragment, live master prompt, or host configuration change is needed.

## SECURITY

No caller-controlled timeout, program, recipient flag, cwd, environment, resume token, or executable continuation. --json is broker-owned literal argv; never execute receipt strings or stderr's suggested resume command. Preserve liveness validation, identity checks, authorization/admission, caps/redaction, and fixed argv-vector spawning; do not widen permissions or new host operations. A pending question is NEVER consent, and a process kill is NEVER delivery proof.

Existing dispatch-tuple ownership and probe/send TOCTOU residuals documented in docs/threat-model.md:233 onward remain unchanged and out of scope; the liveness probe must not be described as authenticating session ownership. Broker and plugin paths are S17: the owner must review and install exact bytes manually; no live installation or gate certification is authorized.

Risk: items 2 and 3 — security broker/plugin result classification and shared client behavior; require scoped independent verification after implementation.

Source: Codex Tier 4 D1 spec, Orca msg_cc247822977b (seq 695), dispatch ctx_8d44ebf7b5a6, run run_4a65894b5aa7.
