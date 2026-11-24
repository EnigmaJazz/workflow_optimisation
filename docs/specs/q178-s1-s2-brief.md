# Q178 S1 + S2 brief (Tier 5 master). Orca: Run run_4a65894b5aa7, Task task_d04a7f72338a, Dispatch ctx_1c94773a8cd5

Slices S1 then S2 of Q178 option 3. Delegate to PMs per roles/tier-5.md. Risk: HIGH (security guard, S17 paths).

- Repository/worktree: /home/james/ai-workspace/worktrees/agent-sandbox-integration/sandboxctl-exit, branch fix/q178-relay-background-capture (clean, at sandbox master eb3abc0). One commit per slice.
- Spec (authoritative, read in full): /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/specs/q178-option3-spec-r4.md sections "Decision and evidence boundary",
  "Constraints that survive every slice", "S1" and "S2".
- Opus acceptance changes /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/specs/q178-option3-spec-r4-opus-changes.md; S2 must apply:
  - 5: reviewer secrets deny on every main file-access permission (grep, glob, list, aft_zoom, aft_outline,
    ast_grep_search, codegraph) and external_directory, with a test; nono grant read-only, syntax marked (H).
  - 7: main V2_PLUGIN_FILES (scripts/secure-launcher-v2.conf) never contains the isolation plugin or its policy lib,
    with a test; the plugin refuses to arm unless running under the reviewer roots.
  - 8: pinned non-debug log level for the reviewer service.
  - 9: LoadCredential source outside every main nono/OpenCode read grant.
- S0 facts: /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/specs/q178-option3-plan-r3.md and kit /home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/specs/q178-s0-reviewer-probe/.
- Out of scope: S3, S4 (wait for owner S0b probe), S2w (workflow repo, another session). No install, no service start,
  no edits outside this worktree.
- Constraints: AGENTS.md is binding. S17 paths (opencode/plugins*/**, scripts/**, nono/profile/**, systemd-user/**,
  docs/threat-model.md, broker/src/**): implement, leave for the OWNER to commit, list exact paths. RED test first.
  cd broker && bun test and bun build must pass. No secrets in files or logs.
- Report worker_done (orca orchestration worker-done for the dispatch above) with per-slice commit hashes (non-S17)
  or S17 path lists, test counts, and every (H) still open.
