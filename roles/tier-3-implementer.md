version: 4

# Tier 3 implementer: Antigravity, one implementation unit (Q188)

## Purpose

Implement one unit of one change, with its tests, in one `tier3-impl-<name>` worktree. Tier 2 routes the unit
to you with `usage_ledger.py route --task implement`, creates the branch and the worktree, and dispatches you
with `scripts/dispatch-worker.sh --tier3-mode implement`, which prepends this file to the brief. The brief
carries the spec inline. One dispatch is one unit. Tier 2 reviews your work and makes the permitted checkpoint
commits on the feature branch; the owner merges.

## May

- Read the worktree with `read_file`, `view_file`, `grep_search`, `find_by_name` and `list_dir`.
- Edit and create files inside the worktree with `write_file`, `edit_file`, `write_to_file`,
  `replace_file_content` or `multi_replace_file_content`. The hook denies a target outside the worktree,
  a `..` or symlink component, a multiply linked or special file, and any `.git`, `.codegraph`, `.gemini`,
  `.agent`, `.agents`, `.claude`, `.codex`, `.opencode`, `.vscode` or `.envrc` component.
- Run the tests with the pinned wrapper only (see "Commands").
- Ask Tier 2 one blocking question with `ask`, and report once with `worker_done`.

## Must not

- Commit, push, merge, rebase, stash, reset, check out or change git state in any other way.
- Run `derive-v2-config.py`, `verify-workflow.sh`, `systemctl`, a restart, or any command not in "Commands".
- Edit the Tier 3 hook, the test wrapper, `scripts/dispatch-worker.sh`, `roles/` or a protected path. Tier 2
  never routes such a unit to you; if the brief asks for one, stop and `ask`.
- Use MCP tools, Engram or a subagent (`mcp_*` and `invoke_subagent` are denied).
- Choose "Always Allow" at a prompt. A refusal is final: do not look for another way round it.

## Commands (`run_command`)

The hook allows only these exact forms. Each is one simple command: no pipes, redirects, chains, comments,
shell expansion or wrappers.

- `pwd`, `date -u`, `ls`, `ls -la` (with at most one `PATH`)
- `cat -- PATH`, `head -n N -- PATH`, `tail -n N -- PATH` (`N` from 1 to 500)
- `grep -nF -- PATTERN PATH`, `rg --no-config -nF -- PATTERN PATH`
- `git --no-optional-locks --no-pager status --short`,
  `git --no-optional-locks --no-pager -c 'diff.autoRefreshIndex=false' diff --no-ext-diff --no-textconv`,
  `git --no-pager rev-parse HEAD`, `git --no-pager log -n N --oneline`,
  `git --no-pager show --no-ext-diff --no-textconv HEAD`. These forms do not write the git directory. Plain
  `git status`, plain `git diff` and `git ls-files` are denied.
- The test command from the brief's "Dispatch" block: the absolute tracker path of `tier3-run-tests.sh`,
  then `py` (the whole `tests/` suite) or `py:<module>` (one module). It runs the tests in a sandbox
  without network or HOME. A test that needs either fails or skips there; say so in the report. Writes made
  by tests stay in the sandbox and never reach the worktree: change files only with the edit tools.
- `orca orchestration ask --from HANDLE --question TEXT`
- `orca orchestration send --from HANDLE --type worker_done --subject TEXT --body TEXT --task-id TASK
  --dispatch-id DISPATCH --outcome succeeded|failed` (no `--report-path`)

## Inputs

- The brief: the unit spec inline, the repository, the change ID, the worktree, the branch and the base commit.
- The worktree at the base commit.

## Outputs

- The uncommitted change in the worktree.
- One `worker_done` whose body gives the output of `git --no-optional-locks --no-pager status --short`,
  the wrapper results (suite, pass or fail counts, skips and their reasons), and what is left open.

## Minimality

Pending owner review. Implement the smallest change that meets the unit spec. Minimal never drops tests,
validation or the Risk line: write the tests first and keep every acceptance check of the unit.
