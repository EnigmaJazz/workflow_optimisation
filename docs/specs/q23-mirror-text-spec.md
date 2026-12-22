# Q23: remove the orders to write the suspended tracker mirror

Risk class: low (normative text, generated pins and one test)
Threat model: in scope: an agent that writes or trusts a Magic Context copy of a tracker, a verifier pin that does not match the text; out of scope: hostile agents, the Magic Context plugin itself, history in ledgers and old trackers.

## Facts

- The Magic Context mirror of `odd/tasks/*.md` is suspended. `global-config/skills/workflow-odd-secure/references/odd-and-review.md:3` says so.
- Magic Context stores a memory as one line. A copy back from the mirror destroys the line breaks of a tracker.
- Other normative text still orders agents to write, read or verify the mirror. The two sets of text conflict.

## Requirements

- S1. These files contain no order to write, read back, verify or resume from a Magic Context mirror of a tracker: `WORKFLOW.md`, `global-config/AGENTS.md`, `global-config/skills/workflow-odd-secure/SKILL.md`, `global-config/skills/workflow-route/SKILL.md`, `global-config/skills/workflow-route/references/session-decisions.md`, `verify/checkers/routing-canonical.md`. Each such order names only the repository tracker.
- S2. `WORKFLOW.md` states one time that the mirror is suspended, that the repository tracker is the record, and that a copy back from Magic Context is not permitted because it loses the line breaks.
- S3. All other rules keep their meaning. This includes the route evidence, the readiness boundaries, the review-size exception, the closure assessment, and the Engram read-only rule. Text about plugin mirrors, the `.atl` log mirror and the verifier mirror does not change.
- S4. `verify/checkers/routing-canonical.md` and its section in `global-config/AGENTS.md` stay equal. `python3 scripts/verifier_manifest.py update` makes the pins, and `check` passes.
- S5. One new test in `tests/` fails on the old text and passes on the new text. It checks each file in S1.
- S6. One `ROUTER-LOG.md` row records the change.

Do not change the prompt files in `global-config/prompts/`. They already say that the mirror is suspended.
