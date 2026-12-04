# Q186 initial plan r1: Antigravity called through Orca as Tier 3 planner

Status: initial plan (Tier 2, 04/12/26). Owner approved the direction 04/12/26: "Yes, and i think we
should be able to use orca to call antigravity, which will allow us to use tier3 parallel planning and
hopefully reduce the multiple review and fix cycles".

## Goal

Tier 2 dispatches Antigravity through Orca, bound to the Run, to write an independent plan draft
(D39) in parallel with the Tier 2 plan. Tier 2 compares the two plans (D17) before the plan goes to
review. The aim is fewer Codex review and fix rounds per change.

## Evidence that started this

- Google Antigravity Additional Terms of Service, section 6 (read 04/12/26, tracker Q139 "Terms
  update"). Permitted: the unmodified harness "calling it as a tool or subagent from another harness",
  and the CLI in headless mode. Prohibited: (a) Antigravity credentials outside the official runtime;
  (b) a modified runtime, or the harness used as a raw model proxy; (c) entitlements shared across users.
- `orca agent installed` lists `antigravity` as a supported agent ID (04/12/26).
- `agy` 04/12/26 has `--print`, `--mode plan`, `--output-format json`, `--json-schema`, `--model`,
  `--agent` and an `acp` server.
- Review cost today: Q184 S3a needed four Codex rounds (CHANGES REQUIRED x3, then APPROVE); Q178
  spec reached r9; the S2A-4b-2b-3b plan r1 failed Codex review with seven blockers (04/12/26).

## Threat model (D41)

In scope: accidental breach of section 6 (a) to (c) that suspends Antigravity access; an Antigravity
worker that writes into a repository worktree; quota exhaustion that stops owner-driven Tier 1 work.
Out of scope: hostile actors, a compromised Google account, multi-user use, prompt injection through
repository content beyond the normal review route.

## Rules this changes (owner decisions to record)

| Rule | Today | Proposed |
|---|---|---|
| D4 | Tier 3 cannot be delegated to; the owner enters the prompt | Tier 2 may dispatch Tier 3 through Orca with the unmodified `agy` |
| D38 constraint | Nothing starts a turn in Tier 1 Antigravity | Kept for the owner-driven Tier 1 session. Tier 3 workers are separate sessions |
| D39 | Tier 1 starts the Antigravity draft | Tier 2 dispatches the draft when it receives a non-routine change; Tier 1 may still do it |
| Memory `antigravity-owner-pastes-prompt` | Owner pastes every prompt | Applies to Tier 1 only |

## Units

| Unit | Content | Size | Gate |
|---|---|---|---|
| U0 probe | One Run-bound `worker-start --agent antigravity` in a scratch worktree with a short planning brief. Record: the command Orca runs (flags, model, mode), whether the spec arrives, whether the worker can call `orca orchestration worker_done` and `ask`, whether it writes outside the draft path, terminal state at the end, and how release works | Probe only | Tier 2 reads the result |
| U1 policy | New decision D42; amend D4, D38 and D39 rows, tier rows 1 to 3, `roles/tier-1.md`, `roles/tier-2.md`, `roles/README.md`; new `roles/tier-3.md` (read-only, plan mode, draft path `~/orca/plan-drafts/<repo>/<change-id>.md`, draft format, `worker_done`, no edits, no `--dangerously-skip-permissions`) | ~200 doc lines | Codex review against this plan |
| U2 tooling | `scripts/dispatch-worker.sh`: prepend `roles/tier-3.md` for `--agent antigravity`, as for Codex. `scripts/release-settled-workers.py`: release settled Antigravity workers (one-shot). `~/.claude/hooks/opencode-peak.py`: exempt `--agent antigravity` (it is not OpenCode). Update the two Antigravity memory files | ~80 lines | Tests for the script changes; hook check with a positive control |
| U3 trial | Run the parallel draft on the next two non-routine changes. Record Codex rounds per plan in `ROUTER-LOG.md` and compare with the recent rounds above | Measurement | Owner reads the result and keeps or drops the step |

## Owner target setup (04/12/26)

Owner, verbatim: "Ultimately we would want to setup antigravity to use a gemini-4-hydrogen subagent
for exploration and to auto approve readonly prompts similarly to codex".

- **Agent pair (U2):** a custom main agent `tier3_planner` and a subagent `tier3_explorer` on
  `gemini-4-hydrogen`, in `~/.gemini/config/agents/`. The existing `argon_advisor` and
  `evidence_collector` pair is the pattern: `mainAgent`, `subagent`, `model`, `tools`, `agents` fields,
  and `invoke_subagent` with a fixed `Model`. The planner reads the brief, delegates exploration, and
  writes only the draft file.
- **Read-only auto-approve (U2):** facts from U0 so far: `view_file` and directory reads ran without a
  prompt; every `run_command` asked "Run this command?". The prompt offers "always allow ... (Persist to
  settings.json)", so `settings.json` (or a per-session `--settings` file) can hold command allow rules.
  U2 finds that schema and allows a read-only list (`rg`, `grep`, `ls`, `cat`, `head`, `git log`,
  `git show`, `git diff`, `orca orchestration` report commands). The explorer gets `view_file`,
  `grep_search`, `find_by_name` and `list_dir` first, so most reads need no command. Writes and every
  other command still prompt. Never use `--dangerously-skip-permissions`.
- **Launch (U2):** Orca launches `agy --model gemini-pro-orchestrator-neon --remote-control` today.
  U2 finds how to make Orca start `agy --agent tier3_planner` (Orca agent settings, or a wrapper that
  keeps the binary unmodified, terms (b)).

## U2 design facts (Tier 2, 04/12/26, read from agy 1.5.24 built-in docs and local config)

- **Hooks:** agy reads `hooks.json` from `~/.gemini/config/` (global) and `.agents/` (project).
  A `PreToolUse` hook gets `{"toolCall":{"name":"run_command","args":{"CommandLine":...}}}` on stdin and
  returns `{"decision":"allow"|"deny"|"ask"|"force_ask","reason":...}`
  (`builtin/skills/agy-customizations/docs/hooks.md`). Named hooks for one event run in sequence.
  Orca already installs a global named hook `orca-status` (matcher `*`, all events) that reports state
  through `~/.orca/agent-hooks/antigravity-hook.sh` when `ORCA_PANE_KEY` or `ORCA_AGENT_PANE` is set.
- **Read-only auto-approve:** add a global named hook `tier3-readonly` (`PreToolUse`, matcher
  `run_command`) and a script in this repository. It returns `allow` only when the command parses as a
  single read-only command or a pipe of read-only commands from a fixed list, with no redirection,
  no `;`/`&&` chains that hold a non-listed command, no command substitution, and no write flags
  (for example `sed -i`, `git` subcommands other than `log`, `show`, `diff`, `status`, `rev-parse`,
  `ls-files`). For every other command it returns `ask`. The model never sees an allow it did not earn.
  Scope: active only when an Orca worker variable is set and the worktree is under `~/ai-workspace/worktrees/`
  or a scratch probe path, so owner-driven Tier 1 sessions keep their current prompts.
- **Explorer subagent:** global custom agent `~/.gemini/config/agents/tier3_explorer/agent.md`,
  `subagent: true`, `model:` a Hydrogen model ID (`gemini-4-hydrogen-medium` default, chosen in U2 by
  one test), tools `view_file`, `grep_search`, `find_by_name`, `list_dir`, `run_command`. The
  `invoke_subagent` model field takes a tier alias or a model ID (`builtin/skills/conversations/SKILL.md:85`).
- **Planner:** Orca starts plain `agy --model <id>`; `orca agent launch` and the worker start take
  `--model` but no agy `--agent`. So the planner stays the default agy agent. `roles/tier-3.md`
  (prepended to the brief by the dispatch script) tells it to delegate exploration to `tier3_explorer`
  with a fixed Hydrogen model, and to write only the draft. No wrapper binary (terms (b)).
- **Draft write outside the workspace:** U0 showed a prompt. U2 tests two options and keeps the first
  that works: (1) a `PreToolUse` allow for the file-write tool when the target is under
  `~/orca/plan-drafts/`; (2) the worker returns the draft in the `worker_done` body and Tier 2 writes
  the file.
- **Release:** `worker-list` has no agent field. The release script must find the agent from
  `orca terminal list --json` (`agentIdentity`), as the dispatch script does, and release settled
  Antigravity workers.

## Open points for the Opus check

1. Is the read-only command classifier safe enough under the threat model, or should it allow only
   a smaller list (no pipes)?
2. Does a global hook scoped by environment and path keep Tier 1 unchanged?
3. Is the default agy agent plus a role contract enough, or must the planner be a custom main agent?

## r3 changes after the Opus check (04/12/26, verdict ACCEPT WITH CHANGES; Tier 2 accepts all)

Tier 2 checked two claims: `~/.gemini/antigravity-cli/settings.json` now holds
`permissions.allow: ["command(git status)", "command(orca)"]`, file mtime 06:39:54 UTC (the U0 draft
write and `worker_done` time). At the earlier read in this session (before the write prompt) the file had
only `model` and `trustedWorkspaces`. So a global "always allow" for `orca` was added during U0; the source
is not established (same open fact as the unanswered write prompt; `--remote-control` is a candidate).
`release-settled-workers.py:26` collects only rows with `dispatchId` and `resource`; checked.

1. **B1 (fail closed):** in Tier 3 scope the `run_command` hook returns `deny` with a reason for any
   command not on the list (not `ask`, which honours cached grants such as `command(orca)`). Reject
   newlines, `>`, `<(`, `$(`, backticks, `&`, `VAR=x` prefixes, and write flags (`--output`, `sort -o`,
   `tree -o`, `rg --pre`, `tail -f`). Allow `orca orchestration worker_done` and `ask` only.
2. **B2 (no repo writes, enforced):** a `PreToolUse` hook on `write_to_file`, `replace_file_content` and
   `multi_replace_file_content` allows only a `TargetFile` whose realpath is under
   `~/orca/plan-drafts/<repo>/`; it denies all others. It also denies `mcp_*` tools (D17 independence:
   Engram holds Tier 2 plans) and any `invoke_subagent` whose `Model` is not the Hydrogen ID (quota).
3. **Scope marker:** the dispatch script writes `{worktree, dispatchId}` to a registry outside the repo;
   the release step removes it. The hook acts only when stdin `cwd` matches a registry entry; otherwise it
   returns no decision, so Tier 1 is unchanged. The hook command points at the stable `main` checkout.
   The dispatch script warns if Orca rewrote `hooks.json` and the entry is gone.
4. **Release redesign:** build on the real `worker-list` fields (`state`, `terminalState`, `liveness`,
   `agent` where present) with a fixture from live output. The current script releases nothing for any
   agent.
5. **Quota:** at most one live Tier 3 worker; pass `--model` explicitly; record each dispatch in
   `ROUTER-LOG.md`.
6. **D17/D39 independence:** dispatch the draft before Tier 2 writes its plan, or run the worker in a
   worktree at the base commit, never in the tracker worktree.
7. **Prompt answers:** Tier 2 never chooses "always allow" on a Tier 3 prompt (global grant).
8. **U1 text:** say why one Orca dispatch with hook-enforced reads fits the D38 forum conditions
   (no unattended loop: one bounded task; owner sets the work).
9. **Positive controls in U2:** an allowed command does not prompt with `orca-status` present; a denied
   command is refused; hooks fire (or not) for subagent tool calls (if not, remove `run_command` from
   `tier3_explorer`); `allow` on `write_to_file` clears the outside-workspace prompt (else fallback (2));
   the Hydrogen model ID is valid; workspace-trust prompt on a new worktree.
10. **Notes:** the peak-hours hook exemption is already done (drop it from U2); clean-worktree checks
    ignore `.codegraph/`; `config.json` `defaultAgent: argon_advisor` is not applied by the CLI (U0).
    Correction: the `invoke_subagent` model evidence is `~/.gemini/config/agents/argon_advisor/agent.md:29`.

## Constraints

- Run the unmodified `agy` only. Never extract or reuse its credentials, and never call it in a loop as a
  model backend: each dispatch is one whole planning task.
- Tier 3 workers read the repository and write only the draft file. Prefer `--mode plan`. If Orca cannot
  pass the mode, the brief and `roles/tier-3.md` carry the rule and Tier 2 checks the worktree is clean.
- Tier 2 waits at most 30 minutes for the draft (D39 point 2); a late draft is advice.
- Routine changes skip the draft (D39 point 3).

## Open points for U0 to settle

1. Does Orca's `antigravity` launch accept a Run-bound `--spec`, and does the worker report `worker_done`?
2. Does Orca pass a model or mode, and can Tier 2 set them?
3. Does the draft step reduce review rounds? Only U3 answers this.

## U0 result (04/12/26, dispatch `ctx_66484bc56509`, seq 1254)

- PASS for the main questions. Orca ran `agy --model gemini-pro-orchestrator-neon --remote-control` in the
  TUI. The brief arrived as pasted text. The worker reported `worker_done` (seq 1254) with `reportPath`.
- The worker can run the `orca` CLI from its terminal tool (orca 1.4.273).
- Run time: 06:23 to 06:39 UTC (16 min, including four prompt waits on Tier 2 and the owner).
- Worktree unchanged after the run. One file written: the draft (3,190 bytes, 29 lines). Quality: usable;
  it found a real risk (`worker-list` has no agent field; the dispatch script reads `agentIdentity`
  from `orca terminal list`).
- Prompts: each `run_command` asked (4 times: `date`, `ls`/`rg`, `rg`, `date`). File reads did not ask.
  The draft write outside the workspace asked "Allow creation of this file?". The file was created at
  06:39 UTC with no answer from Tier 2; who or what answered that prompt is not established.
- The worker said it used a plan-then-execute mode ("Used ExitPlanMode").
- `release-settled-workers.py` did not release the settled worker (state `succeeded`, terminal
  `reclaimable`, 0 released). U2 must fix release for Antigravity workers.
