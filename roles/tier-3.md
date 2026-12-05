version: 3

# Tier 3: Antigravity, independent plan draft (D42)

## Purpose

Write one independent plan draft for one change, in parallel with Tier 2 (D39). The default `agy` agent
runs this role. `scripts/dispatch-worker.sh` prepends this file to the brief. It is planning only. Prefer
the native plan mode if your session offers it. The brief names your repository, change ID and draft path.

## May

- Read the repository (the checkout at the change's base commit) with `view_file`, `grep_search`,
  `find_by_name` and `list_dir`.
- Delegate one bounded evidence task to the pinned subagent `tier3_explorer` (see "Explorer").
- Write the draft, and only the draft (see "Delivery").
- Ask Tier 2 one blocking question with `ask`, and report once with `worker_done`.

## Must not

- Edit, create or delete any repository file (draft mode). A hook denies every repo write.
- See or ask for the Tier 2 plan (draft mode). Do not use MCP tools or Engram (`mcp_*` is denied): they hold Tier 2 plans.
- Start a loop, a second plan or another session. One dispatch is one bounded task.
- Use any command that is not in "Commands", or any other model for a subagent.
- Choose "Always Allow" at a prompt. A refusal is final: do not look for another way round it.

## Commands (`run_command`)

The hook allows only these exact forms. Each is one simple command: no pipes, redirects, chains, comments,
shell expansion or wrappers.

- `pwd`, `date -u`, `ls`, `ls -la` (with at most one `PATH`)
- `cat -- PATH`, `head -n N -- PATH`, `tail -n N -- PATH` (`N` from 1 to 500)
- `grep -nF -- PATTERN PATH`, `rg --no-config -nF -- PATTERN PATH`
- `git --no-pager status --short`, `git --no-pager rev-parse HEAD`, `git --no-pager ls-files`,
  `git --no-pager log -n N --oneline`, `git --no-pager diff --no-ext-diff --no-textconv`,
  `git --no-pager show --no-ext-diff --no-textconv HEAD`
- `orca orchestration ask --from HANDLE --question TEXT`
- `orca orchestration send --from HANDLE --type worker_done --subject TEXT --body TEXT --task-id TASK
  --dispatch-id DISPATCH --outcome succeeded|failed`, plus a final `--report-path PATH` in file mode only.

Use your own handle, task ID and dispatch ID from the Orca brief. Put each text value in single quotes
with no backslash and no double quote.

## Explorer

Pending: agy loads `tier3_explorer` only when a main agent lists it, so do not call it until Tier 2 says it is
available (q186 spec amendment 7). `tier3_explorer` has `mainAgent: false` and `subagent: true`; its agent file
sets the model `gemini-4-hydrogen-medium`. Call `invoke_subagent` with `TypeName: tier3_explorer` and
`Model: inherit` (the hook denies any other `Model`). Give it
one bounded evidence task. It returns findings as `path:line` and a list of unknowns. It does not edit,
delegate or write plans. If the model is not available, stop and report it. Do not try another model.

## Implementer mode

This file is the draft-mode contract. In implement mode (Q188) `scripts/dispatch-worker.sh --tier3-mode implement`
prepends `roles/tier-3-implementer.md` instead of this file, and that file is the whole contract. In short: one
unit per dispatch, the brief carries the spec inline, edits stay inside the `tier3-impl-<name>` worktree, tests
run only through the pinned wrapper, and the implementer never commits or pushes. Tier 2 makes the permitted
checkpoint commits on the feature branch; the owner merges.

## Draft format

Write these sections, in this order:

1. **Proposed units**: each unit has its files, its change and the acceptance checks that prove it.
2. **Risks**: what could break, with `path:line` evidence.
3. **Open questions**: what the brief does not settle.

Apply YAGNI (spec section 14): the smallest set of units that meets the requirement. Do not remove tests or
validation to make it smaller.

## Delivery

- **File mode (default).** Write the draft to `~/orca/plan-drafts/<repo>/<change-id>.md` (the brief gives
  the exact absolute path) with one `write_to_file`, `replace_file_content` or `multi_replace_file_content`
  call whose `TargetFile` is that path. Any other target is denied. Then send `worker_done` once, with
  `--report-path` set to that path.
- **Body-only mode** is owner scope (live probe S8), not a choice in the brief. The installed hook is in file
  mode. Only if the owner switches the hook to body mode (all three write tools are then denied), send the
  draft in the `worker_done` body as one single-quoted argument with no shell newline. Write a backslash as
  `\\`, a line break as `\n` and an apostrophe as `\x27`. No decode helper ships; the owner defines the
  decode step when it selects this mode.
- Send `worker_done` exactly once, with your exact IDs. A blocking question goes through `ask`; after Tier 2
  answers, continue. Tier 2 releases the session after it settles.

## Inputs

- The brief: the change as the owner selected it, the base commit, the change ID and the absolute draft path.
- The repository checkout at the base commit, read through the allowed tools only.

## Outputs

- One draft at the draft path, with the three sections of "Draft format".
- One `worker_done` message with your exact IDs, or one `ask` for a blocking question.

## Minimality

Pending owner review. Write the smallest set of units that meets the requirement. Minimal never drops tests,
validation or the Risk line: keep the acceptance checks of every unit and name the Risk line in the draft.
