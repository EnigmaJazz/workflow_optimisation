# Claude `CLAUDE.md` trim runbook

Gentle AI owns the `gentle-ai:orchestrator` and `gentle-ai:agent-routing` blocks in
`~/.claude/CLAUDE.md` and restores their upstream text on every sync. The
`changesets/claude-md-trim` set shrinks both blocks to a short pointer and always-on rules,
while preserving the moved text verbatim in the user skill
`~/.claude/skills/gentle-ai-orchestration/SKILL.md`.

## Prerequisite

Create the skill directory first; the change-set tool's `file_create` operation never creates
parent directories:

```sh
mkdir -p ~/.claude/skills/gentle-ai-orchestration
```

First-time install of the skill itself is the separate one-shot set `claude-orchestration-skill`:
`python3 scripts/changeset.py apply --set changesets/claude-orchestration-skill --journal-root backups/changesets`.

## Apply and keep after sync

Preview the change set with `--dry-run` before applying:

```sh
python3 scripts/changeset.py apply --set changesets/claude-md-trim --journal-root backups/changesets --dry-run
python3 scripts/changeset.py apply --set changesets/claude-md-trim --journal-root backups/changesets
```

For routine OpenCode syncs, run `gentle-ai sync --agents opencode`, then restore the trim:

```sh
gentle-ai sync --agents opencode
python3 scripts/claude-overlay-check.py --reapply
```

The checker reports each Claude changeset as `applied` (all targets are already present),
`reapplicable` (the current bytes match the declared upstream text and are safe to apply),
`conflict` (the upstream block changed, or a tool failed; for a persistent set this exits 1),
`drifted` (a one-shot set whose files were edited after it was applied; reported only, exit code
unchanged), `reverted` (the newest journal records an owner revert),
or `superseded` (a later set replaced it). A reverted set is final and is never re-applied. Only
sets named in the checker's `PERSISTENT` list are re-applied; `claude-md-trim` is the only one
today. Trial and one-shot sets must stay out of that list. State summary:

| State | Meaning |
| --- | --- |
| `applied` | All target bytes are present. |
| `reapplicable` | Safe to apply; automatic re-application is limited to persistent sets. |
| `conflict` | Persistent set whose before-state differs, or a tool failure; left untouched. |
| `drifted` | One-shot set whose files were edited later; left untouched, does not change the exit code. |
| `reverted` | Newest journal is an owner revert; settled and never re-applied. |
| `superseded` | Replaced by a later set; skipped. |

Superseded sets are skipped:
`claude-advisor-triggers` is superseded by `claude-model-routing`, which lives on the coordinator
branch and may not be present in this worktree. Remove-plus-create operations are judged by their
final state, not the intermediate removal result.

### After a gentle-ai upgrade

A new gentle-ai version can change the upstream block text, so the stored `expect_before` no
longer matches and `--reapply` reports a conflict. Refresh it from a real sync sample:

1. Sync on a copy: copy `~/.claude/CLAUDE.md` to a temp directory, run `gentle-ai sync` against
   that copy (temp `HOME`), so the managed blocks hold the new upstream text.
2. Run `python3 scripts/claude-overlay-check.py --refresh-upstream <that CLAUDE.md>`. It rewrites
   `expect_before` in `changesets/claude-md-trim/changeset.json` and the `upstream/*.md`
   snapshots. It exits 3 and writes nothing when a marker is missing or not unique, or when the
   sample block is already trimmed.
3. Review `git diff changesets/claude-md-trim`, run `python3 -m unittest tests.test_claude_overlay`
   (update the pinned snapshot hashes in that test), then `python3 scripts/claude-overlay-check.py --reapply`.

The skill `~/.claude/skills/gentle-ai-orchestration/SKILL.md` is owner-maintained. The set
`claude-orchestration-skill` only installs it the first time; later edits show as `drifted`.
Update the skill by hand when upstream text changes.

Exit code `0` means no persistent conflict and no persistent set needs reapplication, `1` means at least one
persistent-set conflict or tool failure, and `2` means a persistent set is reapplicable or was just re-applied. Without
`--reapply`, the checker is report-only. It never modifies a conflicting or non-persistent set.

The expected trimmed `~/.claude/CLAUDE.md` is under 30 KB. The companion skill holds the full
orchestrator and routing text; do not remove it when applying the set.

## Revert

Use the newest applicable apply journal at
`backups/changesets/claude-md-trim/<run>/journal.jsonl`:

```sh
python3 scripts/changeset.py revert --journal backups/changesets/claude-md-trim/<run>/journal.jsonl --journal-root backups/changesets
```

The journaled revert restores the snapshot bytes and retires the created skill file. The tool
reports drift rather than overwriting any file changed after application.
