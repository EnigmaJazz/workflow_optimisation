# Q186 Tier 4 check 5 (Codex): model flag fix

Review commit `2b18878` in this worktree (`git show 2b18878`), against `459b7f7`. Do not run tests.

Fact: Orca fails every antigravity start that carries `--model` ("Could not build launch command for antigravity", seen 04/12 08:4x UTC with and without `--environment local`). Without `--model`, Orca starts `agy --model gemini-pro-orchestrator-neon --remote-control` from its default.

Fix: the Tier 3 dispatch path now refuses any `--model` and does not add one. Tests: refused for any model value; the built argv has no `--model`.

Check only: does this change weaken any Tier 3 guard in S3-S6 of the spec, inside the threat model?

Threat model (D41): in scope = accidental breach of Antigravity terms section 6(a)-(c), a Tier 3 worker writing into a repository worktree, quota exhaustion that blocks owner Tier 1 work. Out of scope = hostile actors, compromised account, multi-user, injection beyond the normal review route. Put findings beyond this under OUT_OF_SCOPE; they do not block.

Consent for any native review or merge belongs to the owner. This brief does not carry consent.

Report with `worker_done`: APPROVE or CHANGES REQUIRED, with file:line.
