# Codex plan review: Q184 S0a, derive stops depending on the V1 config root (lean route)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (derive
output changes, a required input silently dropped, a refusal weakened) and loss of a working V1 rollback;
test vacuity. OUT OF SCOPE - hostile actors, a compromised account, multi-user or enterprise concerns.
Findings beyond it go under OUT_OF_SCOPE, one line each, never blocking.

Review a PLAN (no code yet). Do not run tests. Do not edit.

- Plan: `cat ~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q184-s0a-master-plan.md`
- Brief the master planned from: `~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q184-s0a-derive.md` (same directory).
- Tier 2's parent plan and inventory: `~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/briefs/q184-s0-plan.md`, `~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/inventories/q184-v1-removal.md`.
- Code at HEAD 2862c3b in this worktree: `scripts/derive-v2-config.py`, `tests/test_derive_v2_config.py`,
  `verify/checkers/v2-config-check.py` (calls derive), `global-config/opencode.json:2857` (fork entry).

Context: OpenCode V1 is being retired; V2 is live and its config is produced by `derive-v2-config.py`.
S0a removes no V1 code; it makes derive stop treating the V1 root as an implicit source, leaving the
gentle-ai skills dir and the rate-limit fork as two named settings (defaults unchanged).

Check, with file:line evidence:
1. Behaviour preservation: with default flags, is derive output on this host byte-identical to today
   (skills notes, fork vendor tree, plugin entries)? Anything the plan changes silently?
2. The new V2-target-copy fallback for skills: is `root_path` the right source in both `--out` and
   `--target` modes; can it copy a stale or self-referential tree; does `--apply` then rewrite the same
   files safely?
3. `{file:}` refs becoming a hard error: any current or plausible caller (including
   `v2-config-check.py`) that breaks.
4. Test plan: RED claims correct; positive controls real; the F-b note-wording guard
   (`tests/test_derive_v2_config.py:37-47`, `:244`) handled; no test touches the real HOME.
5. Size: forecast 130-160 authored lines under a 200 cap - realistic?

Verdict: APPROVE or CHANGES REQUIRED, numbered findings with severity, then OUT_OF_SCOPE. Under 600 words.
