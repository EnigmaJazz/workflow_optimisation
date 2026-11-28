# Q184 S0: V2 independence from V1 state (Tier 2 initial plan, rev 2, 28/11/26)

Repository: workflow (`~/ai-workspace/workflow_optimisation-main`, main `2862c3b`).
Inventory: tracker `docs/inventories/q184-v1-removal.md`. Rev 2 folds in the Opus plan review
(verdict REVISE; claims spot-checked by Tier 2 on the host).

**Threat model (owner accepted 28/11/26):** in scope, accidental breakage of the live V2 stack
(derive, verifier, plugins) and loss of a working rollback; V2's known-good point is the rollback, so
each unit must leave V2 derive and verify green. Out of scope: hostile actors, multi-user or enterprise
concerns. Findings beyond it go under OUT_OF_SCOPE and do not block.

**Risk:** high (verifier gating, derive inputs, digest pin). Route: lean (master plans, Codex reviews
the plan, one writer, `gentle-ai-verify-lean`, Codex diff review). Two units, each under ~400 authored lines.

## Outcome

After S0, V2 derive and the V2 verifier never read or write the V1 *config* (`~/.config/opencode`
`opencode.json`, `tui.json`, `plugins/` mirror, `commands/`) and never run the V1 binary. No V1 code
is removed; the V1 branches keep working when V1 is selected explicitly.

Three assets under `~/.config/opencode` are **not** V1 config and stay where they are in S0, each read
through one named setting so S4 can re-home it: the gentle-ai skills dir (`skills/`, which
`gentle-ai sync` still writes for agent `opencode`), the rate-limit fork
(`plugins/opencode-rate-limit-fallback-mapped`, local git, no remote, head `94a04fb`), and
`github-review.env` (read by the V2 unit drop-in, `changesets/opencode-v2-units/github-review.conf:2`).

## S0a: derive (`scripts/derive-v2-config.py`)

1. **gentle-ai skills** (`:134-162`, `:437`): do not vendor (a repo copy would win at `:145-146` and
   freeze V2 against gentle-ai updates). Read from the gentle-ai skills dir first; fall back to the
   existing copy in the V2 target root with a note; refuse only when neither has the skill.
2. **`{file:./x}` refs** (`:168-183`, `:438`): resolve from `global-config/` only (dormant today:
   all three refs exist in the repo).
3. **Rate-limit fork** (`:411-418`, plugin entry `global-config/opencode.json:2857`): the source path
   becomes one named setting (default unchanged) instead of being derived from the V1 root.

## S0b: verifier

4. **Major detection** (`verify/21-opencode-major.sh:5-24`): the override wins; else if
   `$V2_BASE_DIR/prefix/node_modules/.bin/opencode --version` reports 2, set major 2 and put that
   directory first on PATH (so `oc-probe.sh`, `59:36`, `61:7` run V2); else if `opencode` on PATH
   reports 1, major 1; else exit 2 with `OPENCODE_MAJOR_UNKNOWN`. Never treat unknown as V1. Do not
   use `~/.local/bin/opencode2` (attach wrapper). A V1 rollback run then needs
   `WORKFLOW_VERIFY_OPENCODE_MAJOR=1`: record it in the rollback docs.
5. **Module 57 on V2** (`57:51-212` unguarded): stop copying plugins into the V1 `$PLUGINS_DIR`
   (`:79`, `:97`, `:129`, `:151`), the load check there (`:158`) and the lock removal (`:206`) when
   major is 2; feed `CAN_RUNTIME_PROBE` (`57:361-375`) from V2 state, not `$PLUGINS_DIR`
   (`10:40`, `10:84`).
6. **Smaller V2 reads of V1 state:** retired-model grep (`50:183-190`) reads `$RUNTIME_CONFIG_FILE`
   on V2; `20-helpers.sh:134` advisory load check and `55:70` `$COMMANDS_DIR` (`10:38`) skip or
   use V2 paths on V2.
7. Regenerate manifest and pin (`python3 scripts/verifier_manifest.py update`).

## Dropped from S0 (with reason)

- `write_cache_prune_approval` (`30:1-59`): unreachable on V2 (`59:173` skips, `62:5` exits before
  `62:9`) and its output has no V2 reader. S1/S3.
- Probe-list extraction via module 42 (`59:113-118`): code coupling to a repo file, not V1 state. S1.
- Health plugin `VERIFY_SCRIPT` (`workflow-health-check.ts:84`): `setupV2` launches only with
  `WORKFLOW_HEALTH_CHECK_V2=1` (`:308`), which the V2 unit does not set; the path is shared with
  `serverV1`. S2.

## Verification (Tier 2 on the host)

- `python3 -m unittest discover -s tests`, `HOME="$(mktemp -d)" bun test tests/routing-guard`,
  `python3 scripts/verifier_manifest.py check`.
- Tests set `WORKFLOW_VERIFY_V2_BASE_DIR` (the `10:72` default points at the real install).
- New tests with positive controls: derive with a fixture V1 config absent succeeds; skills fall
  back to the V2 root copy and refuse when both are missing; a `{file:}` ref only in a fixture V1
  root fails; fork path setting honoured; detection picks 2 from a fixture V2 prefix with a V1
  `opencode` on PATH, picks 1 only by override or with no V2 prefix, exits 2 when neither; module 57
  writes nothing under a fixture V1 dir on V2; retired-model grep reads the V2 file.
- Live: derive dry-run shows no drift; a bare V2 verifier run passes and touches nothing under
  `~/.config/opencode` (mtime check before/after).

## S4 additions (owner host cleanup, later)

Re-home the gentle-ai skills dir (or point gentle-ai at V2), the rate-limit fork and
`github-review.env` before archiving `~/.config/opencode`.
