# Q186 Tier 4 review 7 (Codex): U2 fix cycle 4, real agy schema

Review commit `b67f8c7` in this worktree (`git show b67f8c7`). Do not run tests.

Live S8 evidence: the hook denied every call because the real agy 1.5.24 schema differs. `run_command` has WaitMsBeforeAsync and toolSummary. The write tool is `write_file` (Path, Content). The session starts in plan mode (`exit_plan_mode`). `invoke_subagent` Model is one of inherit|flash_lite|flash|pro. A non-Tier-3 worker also reported hook denials.

Fix: accept the two run_command keys without interpreting them. Apply the draft-only write rule to write_file/Path. Allow exit_plan_mode. Permit the explorer only with Model inherit or omitted. A realpath error outside the reserved namespace now gives {}. A diagnostic log records tool name, argument keys, cwd and decision, never argument values. Spec amendments 6-8.

Check: no new path lets a Tier 3 worker write into a repository worktree or run a command outside the allow list; non-Tier-3 workspaces always get {}; the log never stores argument values.

Threat model (D41): in scope = accidental breach of Antigravity terms section 6(a)-(c), a Tier 3 worker writing into a repository worktree, quota exhaustion that blocks owner Tier 1 work. Out of scope = hostile actors, compromised account, multi-user, injection beyond the normal review route. Put findings beyond this under OUT_OF_SCOPE; they do not block.

Consent for any native review or merge belongs to the owner. This brief does not carry consent.

Report with `worker_done`: APPROVE or CHANGES REQUIRED, with file:line.
