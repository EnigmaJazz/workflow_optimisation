# Q199 read-only grant for WORKFLOW.md: Codex review of the staged diff

Review the staged, uncommitted diff `git diff --cached` in the worktree
`~/ai-workspace/worktrees/agent-sandbox-integration/q199-workflow-read` (branch `fix/q199-workflow-read`, base `b63328be`).
Tier 2 (Claude Code) wrote this diff. The owner approved the grant on 22/12/26. There is no Tier 5 report.

Outcome: the confined OpenCode V2 orchestrator can read `~/ai-workspace/workflow_optimisation-main/WORKFLOW.md`. Its prompt
orders this read on each request, and the installed profile refuses it (`path_not_granted`).

- S1: `nono/profile/opencode-v2-secure.json` gets one `read_file` entry for that exact file, plus the description text.
- S2: there is no write grant and no grant on the checkout or on another file in it.
- S3: the profile tests pin the exact two `read_file` entries. A wider grant on the checkout fails a test.
- S4: no other test or script that compares, installs or edits this profile breaks with a second `read_file` entry.

Risk class: high (sandbox permission change)
Threat model: in scope: a grant that is wider than the one file, a write path to the recipe, a test that no longer finds a wider
grant; out of scope: a hostile local user, secrets in `WORKFLOW.md` (it has none by rule), enterprise threats.

Evidence:

- RED before the profile change: 3 failures of 54 tests in `v2-launch.test.ts`. GREEN: 99 tests pass in `v2-launch`,
  `r3-engram-profile`, `register-project-profile-grants` and `register-project-autocommit`.
- `nono why` with the new profile: read ALLOWED `granted_path`; write DENIED `insufficient_access`; `AGENTS.md` in the same
  checkout DENIED `path_not_granted`. With the installed profile, the read is DENIED.
- A `nono run` probe shows that an exact-file grant stops when the file is replaced. A merge that changes `WORKFLOW.md` thus needs
  a V2 restart, which the deploy step already includes. Tier 2 accepts this limit; the alternative is a wider directory grant.
- Known failures: none. Not done: the full broker suite.

Do not edit, commit, run tests or build. Return a verdict for each `S#`, then `PASS` or `FLAWS_FOUND`, findings with
`file:line` and a SECURITY section. Put findings beyond the threat model under `OUT_OF_SCOPE`.
