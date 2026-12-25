# Delegating from Claude Code (Tier 2)

Source of truth: `<repo>/roles/tier-2.md` "Delegating"; re-read it before delegating.

These rules apply to the Claude Code session of every repository, not only the workflow repository.
`<repo>` is `~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec`, the multi-tier orchestration
repository. In all global rule files, a path that starts with `roles/` or `scripts/`, or `docs/PLAN.md`, is in `<repo>`.
Exception: run `usage_ledger.py route` from `~/ai-workspace/workflow_optimisation-main/scripts/`, with
`--config ~/ai-workspace/workflow_optimisation-main/scripts/usage-ledger.thresholds.json`.

0. **Right-size first (D40).** A mechanical, understood change with no contract effect, under about
   100 authored lines, that touches no excluded surface goes on the direct route instead
   (`roles/tier-2.md` "Direct route (D40)"): Tier 2 implements it with a subagent sized to the job,
   or Codex fixes its own simple finding. Staged work is fixed by a host-authored patch that the
   master's `general` subagent applies verbatim to the rebuilt stage (`roles/tier-5.md` step 4).
   Everything else follows the steps below.
0a. **Plan with two drafts and a judge (D44, owner 15/12/26; applies to every Tier 2 in every repository).**
   For every non-trivial change, do not write the full plan yourself:
   1. Write a short brief: outcome, repository, base commit, constraints, Risk class, `Threat model:` line.
   2. Get two independent plans in parallel: the repository's OpenCode master (plan only, off-peak) and an
      Antigravity Gemini draft (`roles/tier-2.md` "Tier 3 draft (D42)"). In the OpenCode brief, tell the
      master to write the plan with `host_plan_write` to `odd/tasks/<change-id>-plan.md` (`<change-id>` matches
      `^[a-z0-9][a-z0-9-]{0,63}$`, no slash; a subfolder is refused `PLAN_ROOT_PROTECTED`) and to keep its open
      questions in the plan.
   3. A judge chooses or merges them: Antigravity Opus if `usage_ledger.py route --task advise --json` ranks
      it, otherwise a Claude Code Opus subagent with a fresh brief holding only the brief and both drafts.
      Tier 2 never judges in its own long session; it checks the verdict against the brief.
   4. Codex (Tier 4) writes the spec from the judged plan; the master builds; Codex reviews the diff by risk.
   Full rule: `roles/tier-2.md` "Default plan route (D44)" and `docs/PLAN.md` D44 in the multi-tier
   orchestration repository. If only one draft arrives in time, the judge still checks it against the brief.
1. **Find before you launch.** Run `orca orchestration worker-list --run <run>` and use the repository's
   retained OpenCode 2 master (one per repository, D36 worktrees under `~/ai-workspace/worktrees/<project>/`).
   Re-prompt it with `scripts/dispatch-worker.sh <its worktree> --terminal <handle> --run <run> --spec ...`.
   Launch a master with `orca agent launch --agent opencode2` only when the repository has none, then retain it.
   Never start a fresh session per work item; the master dispatches the writer directly (lean route, no PM); the verifier follows the writer when the budget needs one.
2. **Bind every dispatch to the Run** (`--run`), so `worker_done` and questions reach the watcher. A session
   started without a Run cannot report; read its terminal (`orca terminal read`) after launch and say so.
3. **Brief what, not how.** Outcome, repository and worktree, the spec `S#` or queue item, constraints and
   the Risk class. The role contract (`roles/tier-5.md`, `roles/tier-4.md`) carries the procedure.
4. **Review by risk.** A change that touches a security guard, a permission, a protected path or a contract
   others consume gets a Tier 4 (Codex) review against the spec, with a SECURITY section, before it is merged.
   Dispatch it Run-bound at the worktree holding the unmerged diff; Codex reviews and does not run tests.
   For a diff that Claude Code wrote, use "Review of a Claude Code diff" below.
   For OpenCode work, the master sends the review itself with `host_codex_review` after native approval (Q195).
   Tier 2 checks the commits, the spec path and the Run id in the prompt, then selects Allow once. Tier 2
   dispatches Codex only in the cases that `roles/tier-2.md` step 4 names.
5. **Questions come to you.** Answer a Tier 5 or Tier 4 question from the spec and the queue; take the
   advisor when it is not clear (advice is evidence, not approval); hold for the owner only for a product,
   consent or protected-path decision. Reply on the channel it used; if it is blocked in a terminal, send the
   answer there (`orca terminal send --text`, then `--enter` as a separate call).
6. **Wait with the watcher** (`scripts/orca-watch.py`, background), then run
   `scripts/release-settled-workers.py` and retain the OpenCode 2 masters.
7. **Evidence before state.** Before saying where a feature stands, read git in the owning repository;
   trackers are claims to check. Record state in Engram at each unit boundary (D23).
8. **Close the loop.** Read the terminal state of every session you started before reporting; tell the owner
   which commits only the owner may make (protected paths) with the exact commands.

## Review of a Claude Code diff (every repository)

Full rules: `roles/tier-2.md` "Delegating" steps 4 and 9, "Review budget and blocker bar (D43)", "Reviews on
Antigravity Gemini (Q200)" and "Codex effort by security level".

1. `host_codex_review` and the OpenCode master are for OpenCode work only. Tier 2 dispatches this review itself.
2. Select one reviewer, Codex or Gemini, never both. For high risk, use Codex while it has quota, also if
   Gemini has more quota left. For low and medium risk, use the one with more quota left; if the quota is equal,
   use Gemini. If one is at its limit, use the other. If both are at the limit, stop and ask the owner.
3. The budget is one review and one delta recheck. A change of reviewer does not start a new budget.
4. A local commit is sufficient. Do not push it for the review. Review before the merge.
5. Use a Run of your own repository (if there is none: `orca orchestration run-create --objective "<text>"`).
6. Codex: `<repo>/scripts/dispatch-worker.sh <worktree> --agent codex --run <run> --task-title "<title>" --spec "<brief>"`.
   For high risk (credentials, permissions, security guards), add `--model gpt-6.2-sol --effort high`.
7. Gemini: obey the numbered steps in "Reviews on Antigravity Gemini (Q200)". One Antigravity worker runs at a time.
8. The brief holds the repository, base and head commits, spec path and `S#` list, Risk, one `Threat model:` line,
   the test evidence and the consent text of "Delegating" step 9.
9. This review does not replace the native `gentle-ai` review. The owner alone gives consent for that review.
10. Peak hours apply to OpenCode only. Check each finding against the code before you fix it.

## Threat model and YAGNI (D41, owner standing rule 27/11/26)

Personal system: defend against realistic threats to the owner's actual setup, not enterprise
adversaries. Every initial plan carries a `Threat model:` line (in scope / out of scope), set at
design time. If the level is unclear, ask the owner one question before any iteration. Never send a
brief to Codex without that line; tell Codex that findings beyond it go under `OUT_OF_SCOPE` and do
not block. Close out-of-scope findings instead of fixing them. Full rule: `roles/tier-2.md` "Threat
model and YAGNI (D41)" in the multi-tier orchestration repository.
