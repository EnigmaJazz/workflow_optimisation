# Q184 S0: V2 independence from V1 state (Tier 2 initial plan, 28/11/26)

Repository: workflow (`~/ai-workspace/workflow_optimisation-main`, main `2862c3b`).
Inventory: tracker `docs/inventories/q184-v1-removal.md`.

**Threat model (owner accepted 28/11/26):** in scope, accidental breakage of the live V2 stack
(derive, verifier, plugins) and loss of a working rollback; V2's known-good point is the rollback, so
the unit must leave V2 derive and verify green. Out of scope: hostile actors, multi-user or enterprise
concerns. Findings beyond it go under OUT_OF_SCOPE and do not block.

**Risk:** high (verifier gating, derive inputs, digest pin). Route: lean (master plans, Codex reviews
the plan, one writer, `gentle-ai-verify-lean`, Codex diff review). Budget: under ~400 authored lines.

## Outcome

After S0, V2 derive (`scripts/derive-v2-config.py --apply`) and the V2 verifier run correctly with
the V1 tree (`~/.config/opencode`) and the V1 binary absent. No V1 code is removed in S0; V1 branches
stay as they are, so S0 is purely additive or redirecting on the V2 path.

## Changes

1. **Skills.** `derive-v2-config.py:134-162` copies gentle-ai skills `work-unit-commits` and
   `chained-pr` from the live V1 root. Carry them in `global-config/skills/` (repo-owned copy, with
   their source recorded) so derive never needs the V1 root for them. Keep the existing refusal when a
   required skill is missing everywhere.
2. **`{file:./x}` refs.** `derive-v2-config.py:168-183`, `:438` may resolve refs from the live V1 root.
   Resolve from `global-config/` only; a ref that exists only in the V1 root becomes a derive error.
3. **Major detection.** `verify/21-opencode-major.sh:5-24` reads `opencode --version`, which is V1 on
   this host. Prefer `opencode2 --version` when present; with neither binary, stop with a typed error
   on V2-only hosts rather than behaving as V1. `WORKFLOW_VERIFY_OPENCODE_MAJOR` override stays.
   (Whether unknown should still mean V1 until S1 is a planning question for the master; S1 removes V1.)
4. **Verifier reads of V1 files on the V2 path** (each redirected to V2 state, V1 branch untouched):
   - `write_cache_prune_approval` (`verify/30-recover-config.sh:1-59`, caller `62:9`) reads
     `$OPENCODE_CONFIG_FILE` and `$TUI_CONFIG_FILE`.
   - probe-list extraction (`verify/59:113-118`) reads the runtime-agent checker copy written by V1
     module 42 (`42:1`).
   - `CAN_RUNTIME_PROBE` gating (`verify/59:34`) is fed by the V1 health-plugin re-check
     (`57:361-375`, `$SELF_SHA` from `57:40`, `$HEALTH_PLUGIN_DEPLOYED` from `10:84`).
   - retired-model grep (`verify/50:183-190`) reads `$OPENCODE_CONFIG_FILE` unguarded.
5. **Health plugin verifier path.** `global-config/plugins/workflow-health-check.ts:84` points at the
   stale checkout `~/ai-workspace/workflow_optimisation`. Point the V2 launch at the deployable source,
   consistent with how `21-opencode-major.sh:27-36` derives the V2 workspace (absorbs cancelled Q143).
6. Regenerate the manifest and pin (`python3 scripts/verifier_manifest.py update`).

## Verification (Tier 2 on the host)

- `python3 -m unittest discover -s tests`, `HOME="$(mktemp -d)" bun test tests/routing-guard`,
  `python3 scripts/verifier_manifest.py check`.
- New tests per change, each with a positive control: derive with a fixture V1 root absent succeeds
  and carries both skills; a `{file:}` ref present only in a fixture V1 root fails derive; major
  detection picks V2 when both binaries exist (fixture PATH); each of the four verifier reads uses V2
  paths under `OC_MAJOR=2` with fixture V1 files absent.
- Live: derive dry-run against the real target reports no drift beyond the two skills' source note;
  the V2 verifier run passes.

## Not in S0

Removing any V1 branch, module, plugin `server` export, test or doc (S1-S3); host cleanup (S4).
