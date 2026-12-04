Q186: write the implementation spec (D1) from the accepted plan.

Input: `docs/specs/q186-antigravity-orca-tier3-plan.md` in this worktree (plan r3, Opus check ACCEPT WITH
CHANGES, all changes accepted by Tier 2; read it whole, including "U0 result", "U2 design facts" and
"r3 changes").

Output: one new file `docs/specs/q186-spec.md`. Do not edit any other file. Do not commit.
Then report with `worker_done`, body = verdict line (READY or BLOCKED) and the open questions.

Threat model (D41): in scope = accidental breach of Antigravity terms section 6 (a)-(c), an Antigravity
worker that writes into a repository worktree, quota exhaustion that blocks owner Tier 1 work.
Out of scope = hostile actors, a compromised account, multi-user use, prompt injection beyond the normal
review route. Put findings beyond this under OUT_OF_SCOPE; they do not block.

Spec contents:
1. Units U1 (rules: D42; D4, D38, D39 rows; tier rows 1-3; `roles/tier-1.md`, `roles/tier-2.md`,
   `roles/README.md`; new `roles/tier-3.md`) and U2 (tooling). For each unit: exact files, behaviour,
   tests first (with a positive control for every absence or deny assertion), size forecast, done means.
2. U2 surfaces: the agy hook script (location in this repository, how `~/.gemini/config/hooks.json`
   references it, the registry file format and path, the read-only command grammar as an exact allow
   list, the write-tool rule, the `mcp_*` and `invoke_subagent` rules, behaviour when the registry is
   absent or unreadable); `scripts/dispatch-worker.sh` changes for `--agent antigravity` (prepend
   `roles/tier-3.md`, registry entry, `--model`, one-live-worker cap, hooks.json presence warning);
   `scripts/release-settled-workers.py` redesign from real `worker-list` fields (take a live fixture with
   `orca orchestration worker-list --run run_8a1f55dffe37 --json`); the `tier3_explorer` agent file.
3. The owner-run positive-control checklist from r3 item 9, as exact commands, before U3.
4. Which surfaces are outside this repository (`~/.gemini/config/...`) and how they are installed and
   reverted (the change-set tool `scripts/changeset.py` is the mechanism for files git cannot reach).

Facts to check yourself before you rely on them: agy docs under
`~/.gemini/antigravity-cli/builtin/skills/agy-customizations/docs/hooks.md`; `~/.gemini/config/hooks.json`;
`~/.orca/agent-hooks/antigravity-hook.sh`. Do not run `agy`. Do not start any agent or worker.
