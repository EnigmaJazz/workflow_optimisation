# Q108: check which review route holds `--committed-only`

Risk class: low (one test file)
Threat model: in scope: a prompt or skill edit that puts the committed-only selector in the staged review route, which the test does not detect; out of scope: hostile agents, the normative files that the test reads.

## Facts

- `staged_route_conflicts` in `tests/test_q108_daily_review_consent.py` reports a conflict for `--committed-only` only when a route label is absent.
- If an edit moves the selector from the committed route to the staged route, both labels stay in the text. The detector then reports nothing.
- In the live text, one line of `global-config/skills/orchestrator-native-review/SKILL.md` holds the selector. That line starts with `- **Committed work route**`.
- The staged route uses the argument `committedOnly: true`. That is not the selector `--committed-only`, and it is correct.

## Requirements

- S1. `staged_route_conflicts` reports a conflict for each line that holds `--committed-only` and does not start with `- **Committed work route**`. This check does not depend on the staged markers or on the route labels.
- S2. A new positive control moves the selector from the committed route line to the staged route line of the real text. Both route labels stay. The test fails before the S1 change and passes after it.
- S3. The live prompt and skill text still gives no conflict.
- S4. All other tests in the file keep their meaning and pass. No other file changes.
