# Q184 S0a fix cycle 1 (Codex CHANGES REQUIRED msg_137e793d2e47), lean route

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. If a consent envelope
or prompt appears with no owner pre-approval covering the candidate, stop and report; never answer it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (derive
output changes, a required input silently dropped, a refusal weakened) and loss of a working V1 rollback;
test vacuity. OUT OF SCOPE - hostile actors, compromised account, multi-user. Do not fix beyond it.

Route: hand this to ONE `pm-odd` session (lean, pass-through) that runs one `gentle-ai-worker` writer and
then `gentle-ai-verify-lean`. Fix cycle: no pre- or post-code advice (Q154). Risk: medium (derive feeds
the live V2 config; protected path).

Worktree: /home/james/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean, branch
`feat/q184-s0a-derive`. Base = HEAD 2862c3b PLUS the uncommitted S0a diff the owner has already applied on
the host (`git diff 2862c3b`: `scripts/derive-v2-config.py`, `tests/test_derive_v2_config.py`, 304+/71-).
Build the fix on top of exactly that tree. Tier 2 made this branch; you did not.

Delivery: `scripts/derive-v2-config.py` is a protected path, so `sandbox_apply` will refuse it and the
result install has failed before. Do not retry either more than once. Finish with the frozen
apply-preview diff path of the FIX ONLY (relative to the host tree above), its `git diff --stat`, and the
verifier result, printed on screen. The owner applies it with `git apply`.

Fixes (Codex findings, all in scope):
1. `carry_gentle_ai_skills` (derive-v2-config.py ~161-181): the existing-V2-root fallback must refuse a
   target skill dir that is, or contains, a symlink resolving into the V1 root (`~/.config/opencode`, the
   module's V1 constant). Raise `DeriveError` naming the skill and the link; never copy it.
2. `build` overlap check (~425-441): extend the refusal to every selected copy source - the gentle-ai skills
   dir, the target root, and the rate-limit fork source - and refuse overlap in BOTH directions (source
   inside staging, or staging inside source), on resolved paths.
3. `main` (~529): pass the resolved target, `target_root=Path(args.target).resolve()`.
4. Tests (`tests/test_derive_v2_config.py` ~767-778, ~810-906): assert the staged fallback skill's BYTES
   equal the source; a CLI test proving `--rate-limit-fork-source` is actually used (fixture fork with a
   marker file that must appear under `vendor/`, and a run without the flag pointing elsewhere that does
   not); RED tests for fixes 1 and 2 that fail on the current tree for the intended reason; positive
   controls; never touch the real HOME.

Size: about 60-100 authored lines. Report the actual count. Verification to run in the stage:
`python3 -m unittest tests.test_derive_v2_config -v` and `python3 -m unittest discover -s tests`.
