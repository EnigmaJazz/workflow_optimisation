# Q104 part plan (Tier 2, r3, 10/12/26 (Codex plan r1 CHANGES REQUIRED msg_fdcb092544e0 folded in); adopts parts of the Tier 3 draft, D17 verdict read): Tier 4 contract in every Codex dispatch

Repository: workflow_optimisation, tracker branch `Enigmajazz/multi-tier-orchestration-spec`, base 2c6b978. Route: direct (D40), Codex review (dispatch contract others consume). U3 trial 2.

Threat model: in scope: a Codex dispatch without its contract (reviews drift from the spec verdict form), or the approval list lost so Codex stalls on prompts. Out of scope: hostile actors.

## Facts
- `scripts/dispatch-worker.sh:340-347` prepends `roles/codex-commands.md` (35 lines) then `## Task` to an inline Codex `--spec`.
- `roles/tier-4.md` (81 lines) holds the contract. Overlap and conflict: both have a "Threat model (D41)" section. tier-4 says return `NOT_REVIEWED: threat model missing`; codex-commands says review against a local-tooling default. Verdict names: tier-4 `PASS`/`FLAWS_FOUND`; briefs and memory use `APPROVE`/`CHANGES REQUIRED`.
- Tests pinning the prefix: `tests/test_q186_tier3.py:1238-1248` (exact `policy + "\n\n## Task\nX"`), `tests/test_codegraph_ensure.py:119-123`, `tests/test_paperclip_orca_bridge.py:191`.

## Change
1. `roles/tier-4.md`: `version: 2`. Add section `## Command policy (Codex)` with the content of `roles/codex-commands.md` lines 1-27 (approval lists and operational bullets), minus the duplicate "do not run tests" and D40 diff bullets that tier-4 already holds. State in "Review against the specification" that test results come from the Tier 5 terminal report (test counts, known failures, RED evidence, build exit code) in the Tier 2 handoff; missing evidence gives `NOT_VERIFIABLE`.
2. Delete `roles/codex-commands.md` (one source; its D41 default conflicts with tier-4 `NOT_REVIEWED`). Update references: `AGENTS.md:11`, `roles/README.md`, header comment of `scripts/dispatch-worker.sh`.
3. `scripts/dispatch-worker.sh` Codex branch: prefix `roles/tier-4.md` (fail closed, exit 2 before `orca`, if missing or empty). Scan arguments with an owner state for value-taking flags (as the D42 scan at :38-58), so a value spelled `--spec` is not rewritten. Refuse `--spec-file` and a Codex dispatch with no `--spec` (exit 2), so no Codex launch runs without the contract.
4. Tests: `tests/test_q186_tier3.py:1239` reads `roles/tier-4.md`; `tests/test_codegraph_ensure.py:121-122` assert `# Tier 4: Codex` and `## Command policy (Codex)`; `tests/test_roles.py` Tier4 checks the command policy markers and absence of "local-tooling default"; new cases: no `--spec` -> exit 2 and no `orca` call; `--spec-file` -> exit 2; `--task-title --spec` value kept verbatim; positive control: opencode2 spec untouched (existing test :133-136).

5. Codex r1 BLOCKER (terminal route): a `--terminal <handle>` dispatch without `--agent` reaches `worker-start` (:356) with no identity check, so a Codex terminal could be re-prompted without the contract. Fix: before launch, a terminal-only dispatch resolves the handle through `orca orchestration worker-list --json` (all dispatches whose terminal handle equals it). If any is agent `codex`, refuse (exit 2): Codex is one-shot, start a fresh `--agent codex` dispatch. If the lookup fails or does not parse, refuse (fail closed). `--agent codex` with `--terminal` is refused too. Tests: stub worker-list with a codex entry -> exit 2, no worker-start; with an opencode2 entry -> start goes ahead (positive control); lookup failure -> exit 2.
6. Docs: `roles/README.md:20-24` says to dispatch Codex only through `scripts/dispatch-worker.sh` (no raw `worker-start` for Codex); `docs/specs/paperclip-orca-bridge.md:189` and `docs/TODO.md:933` name `roles/tier-4.md` in place of `roles/codex-commands.md`.
7. Tests assert the exact argv (contract + `## Task` + brief), the approval-list markers, and refusal when `roles/tier-4.md` is missing or empty.

Not changed (Tier 2 decisions on draft questions): no literal `SECURITY` heading (tier-4 wording suffices); verdict names `PASS`/`FLAWS_FOUND` vs `CHANGES REQUIRED` left as is (risk below); no redirect file for codex-commands.md (no reference outside this repo found).

Size: about 90 authored lines.

## Verify
- `python3 -m unittest tests.test_q186_tier3 tests.test_codegraph_ensure tests.test_paperclip_orca_bridge -v`; full `python3 -m unittest discover -s tests`.
- Live: next real Codex dispatch shows the `# Tier 4` heading in its prompt (orca terminal read).

## Risks
- Larger prefix (about 115 lines) on every Codex dispatch: token cost per review.
- Verdict vocabulary mismatch (`PASS`/`FLAWS_FOUND` vs `APPROVE`/`CHANGES REQUIRED`) may confuse watchers that match verdict text.
- tier-4 "Author the specification" purpose applies to spec briefs; review briefs still name their task.
