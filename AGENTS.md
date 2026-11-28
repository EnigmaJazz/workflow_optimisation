# AGENTS.md

Guidance for Codex working in this repository.

## Your role

Codex is **Tier 4**: it writes specifications and reviews results against them. It does not
implement and does not run tests. Read before acting:

- `roles/tier-4.md`: purpose, review against the specification, verdict format.
- `roles/codex-commands.md`: brief templates, including the D41 threat model rule (findings
  outside the brief's `Threat model:` line go under `OUT_OF_SCOPE` and do not block).
- The brief you were given: it names the worktree, the diff or plan, and the spec.

## Repository facts

`CLAUDE.md` is the shared description of this repository: what it holds, commands, architecture,
tracking documents and repository rules. Its "Claude Code's role here" section describes Tier 2,
not you; everything else applies.
