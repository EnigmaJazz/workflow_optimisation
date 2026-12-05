# Q188 pace-aware routing and an Antigravity implementer mode (Tier 3, independent plan draft)

Change ID: q188-route-impl. Repository: workflow_optimisation (tracker branch). Base commit: 40b0b3018b11d57c92e4db700bf2d25e94fc728a.

Do not edit any file in this checkout. Read with view_file and the read-only search tools.

## The change, as the owner selected it (05/12/26)

The owner wrote: "We need to consider when it's reset and how long it is until the next reset before we prioritise using different options. We should be able to use anti-gravity for application in equivalence to the Claude application."

Facts:
- Usage at 07:13-07:44 UTC 05/12: Claude 7-day window 26 % about 20 h after its reset; Claude 5-hour window 77 %; Antigravity 7-day 5.7 % with about 142 h left; Codex 7-day 61 %; opencode-go month 98 %.
- A usage router ranks pools for two tasks (plan drafts and repository questions) by headroom and by a measured-burn "use before reset" surplus. It has no implementation task, and it allows antigravity only for plan drafts. Its source is scripts/usage_ledger.py on the workflow main branch (functions long_window_surplus, route_pool, route); the copy of scripts/usage_ledger.py in this checkout is older. Read it for the general shape only.
- Today Antigravity works only as a read-only plan drafter. scripts/antigravity-tier3-hook.py is its PreToolUse hook: it allows reads, one draft write and two Orca mail verbs inside a reserved worktree tier3-<name>. scripts/dispatch-worker.sh launches it and reserves one machine-local slot. roles/tier-3.md is its role contract. tests/test_q186_tier3.py tests these.
- A Claude implementer today edits files in a feature worktree and runs the repository tests. Tier 2 runs the host suite, Codex reviews the diff, the owner approves the commit and merges.

Threat model: in scope are a change that lands without the checks that stay (Tier 2 host suite, Codex diff review, owner-approved commit); an Antigravity implementer that writes outside its worktree, commits, pushes, or runs a deploy, restart or live verifier; a model error in a test command that damages files outside the worktree; a router that sends work to a pool that runs out before its reset. Out of scope: a hostile same-user process, a deliberately malicious model, enterprise adversaries.

## Task

Write an independent implementation plan:
1. The routing change: how to use the time since the last reset, the time to the next reset and the use so far, so that a pool that will run out early ranks lower and a pool with spare quota ranks higher. Add an implementation task.
2. The Antigravity implementer mode: what it may write, which commands it may run (and how to contain test execution), how it is launched and how it reports. Keep the draft mode unchanged.
3. Split the work into commits of at most about 400 changed lines, in order, with the tests for each. Each denial in the hook needs a positive control.
4. Risks and open decisions.

## Output

Write one Markdown file with write_file at /home/james/orca/plan-drafts/workflow_optimisation/q188-route-impl.md. If a permission prompt appears for that write, wait for it. Maximum 200 lines.

Then send worker_done once, with your model, the draft path and a three-line summary.

Stop if a forbidden command runs or if the hook is absent.
