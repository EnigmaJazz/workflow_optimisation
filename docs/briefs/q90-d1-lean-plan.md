# Q90-D1 plan r2 (lean route): make the orchestrator prompt smaller

Date: 21/12/26. Author: Tier 2. Replaces the unit plan in `docs/specs/q90-d1-prompt-reduction.md` (22/11/26).
The spec goal and its rule-preservation invariants stay in force where this plan does not change them.

## Why a new plan

- `feat/q90-d1` (U1a `3d77ff5`) predates Q182. A trial merge with `main` `5ac6896c` conflicts in 15 files, and two of its
  test files no longer exist. Do not port it. Use it as a reference only.
- The Planner and PM seats are gone. All spec text about them is obsolete.
- Native review works again (Q178), so the native-review exception for U1b may not be necessary.

## Outcome

- The assembled prompt has 45,000 characters maximum. Today it has 77,124.
- No rule is lost. Each removed sentence has a kept equivalent, a skill destination, or a stated reason.
- A change to one rule gives a diff of some lines, not one 77K-character JSON line.

## Base

Repository: `~/ai-workspace/workflow_optimisation-main`, `main` `5ac6896c`. New branch `feat/q90-d1-lean` in
`~/ai-workspace/worktrees/workflow_optimisation/q90-d1-lean`.

Risk class: high (shared prompt contract; consent and review rules).

Threat model: in scope: a missing or empty include that gives an empty prompt without a warning (proved in U0), a source
and live mismatch, a rule or consent boundary lost in a move, a procedure done from memory because its skill did not load.
Out of scope: a hostile process with the owner's user ID, symlink and path-escape attacks on the owner's own config tree.

## Facts

- U0 (22/11/26): V2 resolves `{file:}` exactly, but trims the final newline. A missing target gives an empty prompt,
  exit 0 and no warning. This was on V2 2.2.5; repeat the check on the installed version in U1.
- `derive-v2-config.py` copies `prompts` and `skills` (`COPY_DIRS`), and refuses a `{file:./x}` that does not resolve in
  `global-config/` (`:377`). Four prompt files are live in this way today.
- `base.md` is upstream text. Change it only through sha-bound `replace` or `remove` blocks in `overlay.md`.
- The orchestrator reads `WORKFLOW.md` on each request, so a rule that is complete there does not need a second full copy.

## Units

### U1. Include in place of the inline prompt (no change of behaviour)

1. The assembler gets `--write` and `--check` for `global-config/prompts/gentle-orchestrator/assembled.md`.
   Default stdout stays the same.
2. `opencode.json` `agent.gentle-orchestrator.prompt` becomes `{file:./prompts/gentle-orchestrator/assembled.md}`.
3. One Python test helper (`tests/orchestrator_prompt.py`) resolves the prompt. Each test that reads the prompt text uses it.
4. `verify/20-helpers.sh` and `check-runtime-agents.cjs` resolve the include before each content check. They fail on: an
   inline prompt, a different target, a missing or empty file, and bytes that differ from the assembler output.
5. A deployed check compares the live `assembled.md` with the source file.
6. RED first: missing, empty, stale and inline fixtures. `CURRENT_PROMPT_SHA256` does not change.

### U2. Move two event-only procedures to skills

| Skill (new, `global-config/skills/`) | Source sections | Approx. characters |
|---|---|---|
| `orchestrator-defect-handoff` | Gentle AI Provider Defect Handoff | 7,765 |
| `orchestrator-native-review` | Native Checking Contract; Delegated Verification Gate; route details, relay mapping and budget guards of Secure Native Review Boundary; the `ce:review` helper contract | 9,800 |

Each move leaves a stub of 1 to 4 lines: "Before <event>, load `<skill>`. If it does not load, do not <act>. Stop and report to
Tier 2." These stay in the prompt: all `CONSENT_*` rules, never synthesise a decline, no GitHub operation without consent
and a final privacy scan, never change RDD, `provider_task.prompt` unchanged, foreground relay lanes, never lower risk on a
failed assessment. The Tier 5 contract block stays complete (it equals `roles/tier-5.md`).

### U3. Remove duplicates and reach 45,000

| Group | Action |
|---|---|
| Always-Delegate Rules, Delegation Triggers, Inline Boundary, Simple Delegation, Cost Balance, Lightweight Workflows, Read-only Boundary | One section: the authority boundary, the evidence budget, the trigger list, parallel and background dispatch |
| Advisory Lifecycle | Keep the budget numbers, the cap, the order and the ledger fields; refer to `WORKFLOW.md` for the full text |
| Magic Context Contract, Sub-Agent Context Protocol, Key Learnings | One section; state each rule one time |
| ODD protocol, Writer unit brief | Remove the text about the suspended mirror; keep one line that the tracker is the record |
| Skill Discovery, Launch Pattern, Skill Resolution, Launch Deduplication | One section |
| Project Registration, Fixed Host Tools, Allowed edit surfaces, Language, Frontend, Visibility | Shorter wording, same rules |

A removal table in `normative-ledger.md` lists each removed sentence group with its destination. A new test fails above
45,000 characters. Tests that pin old wording move to the new wording in the same commit; no assertion is dropped
without a row in the table.

### U4. Deploy and prove

1. Owner merges, runs `derive --apply` and restarts V2.
2. Compare the live resolved prompt with the source.
3. One real lean unit on the live prompt: route skill load, writer, `gentle-ai-verify-lean`, native review skill load, report.
   Q111's probe or the Q195 first live call can be this unit.

## Route

Claude-direct window (until 25/12/26 12:00): a Sonnet implementer for each unit, Tier 2 checks each diff, Codex reviews each
unit (high effort, SECURITY section). Focused tests in each unit; one full suite on the final candidate. Merge all units
together, so there is one deploy.

## r2: changes from the Opus review (22/12/26, ACCEPT WITH CHANGES)

These points override the text above. Tier 2 accepted all 12 changes.

1. **`WORKFLOW.md` is never the only location of a rule.** The live orchestrator cannot read it: `nono why` gives
   `path_not_granted` (Tier 2 check 22/12/26). Keep the operative rule in the prompt or in a skill. The read defect is Q199.
2. **Skill stubs hold the safe default**, not only the pointer, and say "load it again after compaction". Do not write a
   parameter name for the skill tool in a stub. Move only rare, event-driven procedures.
3. **Delegated Verification Gate:** keep in the prompt the two brief inputs (`## Verification`, `## Known environmental
   failures`), writer self-verification, the spot check, all `CONSENT_*` lines, and "normalise before the commit and before
   START". Move only the detail. Correct `WORKFLOW.md:246`, which conflicts with the gate.
4. **Defect Handoff:** keep the classification test, "another component produced the failure: no report, no handoff", and
   the default "no GitHub operation, no decline invocation, preserve the state, stop". Move only the steps after consent.
5. **Live check on V2:** `check-runtime-agents.cjs` does not run on V2 (`verify/59-section-8-9-config-runtime.sh:196`). Put
   the check in the V2 branch of that file, with the prompt that `v2-agents-shim.cjs` resolves. Compare after `rstrip()`.
6. **`resolve_file_refs`** in `derive-v2-config.py` refuses an empty include.
7. **`scripts/install-multi-tier-v2.sh:25-26`** searches `assembled.md`, not `opencode.json`.
8. **Size test:** change `PROMPT_CHARACTER_LIMIT`; do not add a second test.
9. **Base sections** (Defect Handoff, Native Checking Contract, Delegation Visibility) change only through sha-bound blocks.
10. **Contradictions:** remove Delegation Visibility (Owner Reporting forbids delegation notices). Keep the Advisory rule of one
    `gentle-ai-verify-lean` pass for each unit that is not tiny or simple-docs; remove "stays on-demand only" from the gate.
11. **Stale text:** the assembler docstring and `--report-file-substitution` (`UNVERIFIED`), and the comment in
    `test_q182_no_retired_agents.py:28-34`. `check-q182-v2.cjs:93` must also search the resolved prompt.
12. **New skills** get an entry in `verify/58-section-7-recipe.sh` and `ROUTE_SKILL_PATHS`. Do not copy the `ce:review` contract a
    third time; point to `workflow-odd-secure/references/odd-and-review.md`.

**Size:** "no lost rule" is the hard condition; 45,000 is the target. The estimate is 44,000 to 48,000. If U3 ends at 48,000 or
less with a complete removal table, the limit is the actual size.

**Order of U3:** skills, Magic Context, ODD, Advisory, short wording, then the delegation group alone with a
sentence-by-sentence check.

**U4** also repeats the U0 probe for an empty and a missing include on the installed V2 version.
