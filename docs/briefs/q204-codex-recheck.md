# Codex recheck: Q204 corrections

This is the last review cycle for this change. Check only your findings (message `msg_5555f0d4d5f5`: R2, R3, R4, BLOCKER 1, BLOCKER 2) and faults that their corrections add. Review only; do not change code and do not run tests.

Before: staged tree `c481eadd5b32f13d0f3477ad2b64022dece4eaac`. Now: staged tree `eb1953115fe29af77e56562049d5bfc4c550fc0e`. See `git diff c481eadd5b32f13d0f3477ad2b64022dece4eaac eb1953115fe29af77e56562049d5bfc4c550fc0e`. Requirements R1 to R4 are in the first brief and did not change.

| Finding | Correction |
|---|---|
| R2 | `scripts/start-secure-opencode-v2` sets mode 0700 on the folder after the link check. The content stays. |
| R3, BLOCKER 1 | `hasSafeCloneMetadata` (`broker/src/review-clone.ts`) runs in `parseReviewClonePath`. Explicit START, STATUS, capture, the clone route, the verified runtime binding and the approval STATUS all resolve the clone there. `resolveReviewProjectRoot` (`broker/src/sdd-runtime.ts`) and clone reuse call the same function. |
| BLOCKER 2 | The function refuses a clone if `.git` is not a real directory, or if `.git/commondir` exists. |
| R4 | `docs/threat-model.md` names each check point. The residual risk names review records, hooks, a change between check and use, and `gentle-ai` on the host. |

Test evidence: 14 affected test files pass. The new tests plant five types of unsafe metadata in a real clone, and check that no Git command and no provider call runs there. With the check disabled, these tests fail. The full suite runs now.

Risk: high (sandbox permission, protected paths).
Threat model: in scope: an agent in the V2 server that changes a clone, its Git config or its review records. Out of scope: hostile local users, a compromised provider binary, races that need a hostile process, and an exposure that the writable project `.git` folders already have in the same form.

Give CLOSED or OPEN for each finding, with file and line. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
