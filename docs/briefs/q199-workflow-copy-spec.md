# Q199 fix: put a copy of WORKFLOW.md in the V2 config root

Outcome: the live OpenCode orchestrator reads the current `WORKFLOW.md`.
Repository: workflow repo. Base: `main` after the merges of `fix/routing-guard-subagent-keys` and `feat/host-git-read-grant`
(those branches move the same digest pins).
Risk class: global tooling change. Codex review is necessary (prompt text and derive).
Threat model: in scope: a master that reads an absent or stale recipe. Out of scope: secrets in the file (it has none by rule),
a hostile writer in the V2 config root (the sandbox has read access only).

## Cause (checked 22/12/26)

The OpenCode `read` tool (aft 0.66.0) opens the parent directory before the file. The nono profile grants the file only.
Probe with `nono run --profile opencode-v2-secure`:

| Path | Result |
|---|---|
| `~/ai-workspace/workflow_optimisation-main` | error 13 |
| `~/ai-workspace/workflow_optimisation-main/WORKFLOW.md` | opens |
| `~/.local/share/opencode-v2/config/opencode` | opens |
| `~/.local/share/opencode-v2/config/opencode/AGENTS.md` | opens |

## Requirements

- S1: `build()` in `scripts/derive-v2-config.py` copies the `WORKFLOW.md` beside the source directory to `<staging>/WORKFLOW.md`.
  If the file is absent, the derive refuses with a clear message. The reviewer projection does not get the file.
- S2: the orchestrator prompt, `AGENTS.md`, the `workflow-route` skill and `verify/checkers/routing-canonical.md` name
  `/home/james/.local/share/opencode-v2/config/opencode/WORKFLOW.md` for the read. They state that the source is in the
  workflow repository. No text orders a read of the old path. Assemble the prompt again and move the digest pins.
- S3: the verifier fails if the deployed copy differs from the source file or is absent.
- S4: the prompt size stays at or below 48,000 characters.
- S5: tests, written first: copy present and equal; absent source refused; reviewer projection has no copy; no old path in the
  deployed text; the verifier check fails for a changed copy.

## After the deploy

1. One master reads the file with its `read` tool. Read in ranges: a read stops at 50 KB and the file has about 101 KB.
2. Then remove the unused exact-file grant from the nono profile (sandbox repository, separate change).

Result: a merge that changes `WORKFLOW.md` needs a derive, not a V2 restart for the grant.
