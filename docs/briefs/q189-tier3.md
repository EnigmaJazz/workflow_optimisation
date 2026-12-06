# Q189 use the Antigravity Claude quota (Tier 3, independent plan draft)

Change ID: q189-agy-claude. Repository: workflow_optimisation (tracker branch). Base commit: 2803bb17f34bf189f3f7a0d5e4e6818533b3aeef.

Do not edit any file in this checkout. Read with view_file and the read-only search tools.

## The change, as the owner selected it (06/12/26)

The owner wrote: "We have a small amount of usage of claude and gpt models in antigravity that currently will go unused we should look at making use of these as well". Then, about the use of Antigravity Claude for advice and plan drafts: "1 as long as we keep use of gemini models for independent plan where appropriate".

Facts:
- agy usage: the bucket "Claude and GPT models" is at 100 % weekly and 100 % five-hour remaining (never used). Gemini weekly is at 85 % remaining.
- agy models in that bucket: claude-opus-5-5-{low,medium,high} and claude-sonnet-5-5-{low,medium,high}. No GPT model is available.
- The Tier 2 coordinator is Claude Code. An escalation step ("advisor ladder step 1") today runs a Claude Code Opus subagent on one focused question, read-only, and returns advice as evidence.
- scripts/usage_ledger.py on the workflow main branch already samples this bucket as subscription antigravity-3p; no route pool names it. Route tasks today: question, plan (antigravity, codex, claude), implement. The copy of scripts/usage_ledger.py in this checkout is older; read it for the general shape only.
- scripts/dispatch-worker.sh launches Tier 3 (modes draft and implement) and pins the model gemini-pro-orchestrator-neon. scripts/antigravity-tier3-hook.py is the PreToolUse hook. roles/tier-3.md, roles/tier-3-implementer.md and roles/tier-2.md (section "Tier 3 draft (D42)") are the contracts. tests/test_q186_tier3.py tests these.

Threat model: in scope are a Tier 3 worker that writes outside its registered target; a model outside an allowlist; Antigravity Claude used where the owner wants an independent Gemini plan; quota exhaustion mid-task. Out of scope: hostile actors, a compromised account, multi-user use.

## Task

Write an independent implementation plan:
1. Where the Antigravity Claude models should be used, and where Gemini must stay, with reasons.
2. The routing change (pools, tasks, order, fallback when the bucket is empty).
3. The dispatch, hook and role changes, with the model allowlist for each mode.
4. Split the work into commits of at most about 400 changed lines, in order, with the tests for each. Each denial needs a positive control.
5. Risks and open decisions.

## Output

Write one Markdown file with write_file at /home/james/orca/plan-drafts/workflow_optimisation/q189-agy-claude.md. If a permission prompt appears for that write, wait for it. Maximum 150 lines.

Then send worker_done once, with your model, the draft path and a three-line summary.

Stop if a forbidden command runs or if the hook is absent.
