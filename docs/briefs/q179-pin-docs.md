# Q179 item 3: correct the stale plugin-pin docs (lean route)

Repository: workflow_optimisation. Worktree: ~/ai-workspace/worktrees/workflow_optimisation/q179-pin-docs.
Branch: fix/q179-pin-docs. Tier 2 made the branch from main 49016f3 (or later).

Outcome: the docs describe the live pin model. Docs only. Do not change code, tests or config.

Facts (main, Q179 U4a 49016f3, live since 14/12/26):
1. Every npm plugin in global-config/opencode.json has an exact version. No `~`, `^` or `@latest`.
   OpenCode 2.5.1 follows a range spec and reloads it every 24 h; it does not follow an exact version.
2. `V2_PLUGIN_VERSIONS` is deleted from scripts/derive-v2-config.py. V1 and V2 share one source version.
   AFT is 0.66.0 exact. Magic context 0.49.34. Systematic 3.31.4.
3. scripts/v2-plugin-autoupdate.py and its timer only report. They do not install. Updates come only from
   maintenance sessions every two weeks (docs/maintenance/checklist.md).
4. Rollback: set the previous exact pin in global-config/opencode.json, derive --apply, restart
   secure-opencode-v2.service. Do not restore a `~` range. Cached exact copies: AFT 0.62.0 and 0.66.0.
   AFT 0.63.5 is the earlier tested V2 rollback.
5. V1 is removed (Q184). Remove text that offers V1 as a rollback.

Stale text (read the current file before you edit):
- docs/upgrades/opencode-v2-operations.md lines near 102, 316-337, 373-379, 408-409, 430.
- docs/upgrades/opencode-v2-cutover.md line 39 (the AFT and V2_PLUGIN_VERSIONS sentence).
Search both files for `V2_PLUGIN_VERSIONS`, `~0.` and "auto-update"; fix each stale claim.

Constraints: keep headings and verifier anchors unchanged (grep verify/ and tests/ for any phrase you
change). Write in ASD-STE100. Under 120 changed lines.
Verification: run `python3 -m unittest discover -s tests` focused on tests that read these docs
(grep tests/ for the two file names); state which ran. Use gentle-ai-verify-lean.
Threat model: in scope: a doc that sends the owner to a rollback that no longer works. Out of scope:
hostile actors. Risk: low (docs only). Route: lean.
Commit on the branch with host_git_commit (Conventional Commits, suffix
"— ROUTED: global-tooling-change@lean (18/12/26)"). Then send worker_done with the commit id.
