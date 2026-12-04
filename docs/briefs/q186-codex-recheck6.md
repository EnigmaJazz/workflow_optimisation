# Q186 Tier 4 check 6 (Codex): S3 model guard after launch

Review commits `2b18878` and the new HEAD of this worktree together (`git diff 459b7f7 HEAD`). Do not run tests.

Check 5 verdict: S3 NOT_MET, the launch no longer enforces the model.

Fact: Orca fails any antigravity start that carries `--model`. Orca has no supported way to set the model per launch. Without the flag it starts `agy --model gemini-pro-orchestrator-neon --remote-control`.

Fix: after the receipt, slot bind and hook recheck, the dispatch script reads `/proc` for `agy` processes whose cwd is the checkout. It waits up to 30 s. Every such process must carry exactly one `--model` (either form), equal to `gemini-pro-orchestrator-neon`. Otherwise the script calls `orca orchestration worker-stop --dispatch <id>`, keeps the slot, and exits 9. Tests cover a wrong model, no model flag, a second model, the `--model=` form, a process only in another checkout, and a control.

`WORKFLOW_TIER3_PROC` and `WORKFLOW_TIER3_MODEL_WAIT` are test-only overrides, like `WORKFLOW_TIER3_HOOK` (closed OUT_OF_SCOPE under D41).

Check only: does this meet S3 within the threat model? Note that the model is checked after start, not before; say if that leaves an in-scope gap.

Threat model (D41): in scope = accidental breach of Antigravity terms section 6(a)-(c), a Tier 3 worker writing into a repository worktree, quota exhaustion that blocks owner Tier 1 work. Out of scope = hostile actors, compromised account, multi-user, injection beyond the normal review route. Put findings beyond this under OUT_OF_SCOPE; they do not block.

Consent for any native review or merge belongs to the owner. This brief does not carry consent.

Report with `worker_done`: APPROVE or CHANGES REQUIRED, with file:line.
