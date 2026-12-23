# Codex diff review: write access to the review clone folder (Q204)

Review the staged diff `git diff --cached 6ef7f1b8` in this worktree (tree `c481eadd5b32f13d0f3477ad2b64022dece4eaac`). Review only; do not change code and do not run tests.

Requirements (owner decision of 23/12/26, option A):
- R1. The V2 server profile gives write access to `$HOME/.local/state/opencode-sandbox/review-clones` and to no other path below the broker state folder.
- R2. `scripts/start-secure-opencode-v2` makes that folder with mode 0700 before nono reads the profile. It refuses a symbolic link with exit 4. It keeps the content of an existing folder.
- R3. Before the broker uses an existing clone again, it refuses a local Git config key that can start a command. No Git command runs in the clone before that check.
- R4. `docs/threat-model.md` states the new exposure and the residual risk correctly.

Cause: the relay runs `gentle-ai review opencode-transport` in the V2 sandbox. The transport writes the lens reservation and the result in the clone. With read access, the provider refused each lens with `binding_mismatch`. A test on a copy of the real clone, in the real profile, gave: read access = refused; write access = prompt received and result captured.

Test evidence on this tree: the affected test files pass. The new tests failed before the change. The planted filter command ran on the host before the change. The full suite runs after this review.

Look first at:
1. Broker code that runs Git, or trusts a file, in a review clone that the V2 server can now change (`review-clone.ts`, `sdd-service.ts`, `sdd-runtime.ts`, `codex-review-approval.ts`, `service.ts`).
2. A changed clone that makes the broker accept an approval for a stage result that no reviewer saw, beyond the exposure that project `.git` folders already have.
3. A path or link change below `review-clones` that makes the broker write, delete or run outside that folder.

Risk: high (sandbox permission, protected paths).
Threat model: in scope: an agent in the V2 server that changes a clone, its Git config or its review records. Out of scope: hostile local users, a compromised provider binary, races that need a hostile process, and an exposure that the writable project `.git` folders already have in the same form.

Give each finding with file, line, a concrete input and the wrong result. Give NOT MET for each requirement that the diff does not meet. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
