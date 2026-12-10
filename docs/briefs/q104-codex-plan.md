# Q104 part plan (Tier 2, r1, 10/12/26): Tier 4 contract in every Codex dispatch

Repository: workflow_optimisation, tracker branch `Enigmajazz/multi-tier-orchestration-spec`, base 2c6b978. Route: direct (D40), Codex review (dispatch contract others consume). U3 trial 2.

Threat model: in scope: a Codex dispatch without its contract (reviews drift from the spec verdict form), or the approval list lost so Codex stalls on prompts. Out of scope: hostile actors.

## Facts
- `scripts/dispatch-worker.sh:340-347` prepends `roles/codex-commands.md` (35 lines) then `## Task` to an inline Codex `--spec`.
- `roles/tier-4.md` (81 lines) holds the contract. Overlap and conflict: both have a "Threat model (D41)" section. tier-4 says return `NOT_REVIEWED: threat model missing`; codex-commands says review against a local-tooling default. Verdict names: tier-4 `PASS`/`FLAWS_FOUND`; briefs and memory use `APPROVE`/`CHANGES REQUIRED`.
- Tests pinning the prefix: `tests/test_q186_tier3.py:1238-1248` (exact `policy + "\n\n## Task\nX"`), `tests/test_codegraph_ensure.py:119-123`, `tests/test_paperclip_orca_bridge.py:191`.

## Change
1. `roles/codex-commands.md`: delete its "Threat model (D41)" section (tier-4 owns it). Keep the command policy unchanged.
2. `scripts/dispatch-worker.sh`: prefix = `roles/tier-4.md` + blank line + `roles/codex-commands.md` + `## Task`. One extra `cat`; update the header comment.
3. Tests: `test_q186_tier3.py:1239` builds the expected prefix from both files; `test_codegraph_ensure.py` adds asserts for `# Tier 4: Codex` and `## Command policy (Codex)` (positive control: an opencode2 dispatch has neither, existing test at :133-136 extended).
4. Threat-model conflict resolved for tier-4 (`NOT_REVIEWED`); Tier 2 briefs always carry the line (D41), so no default is needed.
5. Verdict names: leave as is in this unit; list as a risk (no behaviour change).

Size: about 20 authored lines plus test edits.

## Verify
- `python3 -m unittest tests.test_q186_tier3 tests.test_codegraph_ensure tests.test_paperclip_orca_bridge -v`; full `python3 -m unittest discover -s tests`.
- Live: next real Codex dispatch shows the `# Tier 4` heading in its prompt (orca terminal read).

## Risks
- Larger prefix (about 115 lines) on every Codex dispatch: token cost per review.
- Verdict vocabulary mismatch (`PASS`/`FLAWS_FOUND` vs `APPROVE`/`CHANGES REQUIRED`) may confuse watchers that match verdict text.
- tier-4 "Author the specification" purpose applies to spec briefs; review briefs still name their task.
