# Codex recheck: Q203 corrections

This is the last review cycle for this change. Check only your findings B1 to B5 (message `msg_2ae8e0ef8082`) and faults that their corrections add. Review only; do not change code and do not run tests.

Before: staged tree `83a9e0f59405ee6e4060de804f97f00e03ca6d4a`. Now: staged tree `11a713648c33bdfeacf2509c2f062c72fc788b2b`. See `git diff 83a9e0f59405ee6e4060de804f97f00e03ca6d4a 11a713648c33bdfeacf2509c2f062c72fc788b2b`. Spec: `docs/specs/q203-start-identity-spec.md` (S3a, S3b, S5 and S6 are new or changed).

| Finding | Correction |
|---|---|
| B1 | `reviewStart` calls `buildReviewStartArgv` on the caller's arguments before each reservation and prompt. |
| B2 | `buildApprovalContext` shows the negotiated projection and `committedOnly`. |
| B3 | `bindPinnedReviewStart` reads `committed-only` and compares a caller target evidence. |
| B4 | `existingRealPath` resolves the nearest folder that exists and refuses a dangling link. |
| B5 | `resolveProjectID` ignores a project folder that does not exist (`ENOENT` only). |

Each correction has a test that failed before it. The affected test files pass. The full suite runs now.

Risk: high (consent use, protected paths).
Threat model: in scope: a confused agent that omits or changes a START argument, and a consent that is spent on a START which cannot run. Out of scope: hostile local users, a compromised provider binary, races that need a hostile process.

Give CLOSED or OPEN for B1 to B5, with file and line. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
