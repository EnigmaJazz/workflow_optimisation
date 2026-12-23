# Q23: simplify the detector of the mirror text test

Risk class: low (one test file)
Threat model: in scope: an order to use the suspended tracker mirror that the test does not detect; out of scope: hostile agents, the normative files that the test reads.

## Facts

The native review of `61ad6a01..a3e32f9a` (lineage `review-4ab8b7f3dd65d1de`) gave three advisories on `tests/test_q23_mirror_text.py`:

- The first pattern in `FORBIDDEN_ORDER_PATTERNS` matches each text that contains `Magic Context mirror`. Later patterns that contain the same words have no effect.
- `forbidden_mirror_lines` skips the complete line that holds `SUSPENDED_STATEMENT`. An order in the same line is not found.
- The name `S1_FILES` has no explanation.

## Requirements

- S1. `forbidden_mirror_lines` removes only the text of `SUSPENDED_STATEMENT` from a line and then checks the remaining text. A new test fails before the change: a line that holds the statement and an old order is reported.
- S2. `FORBIDDEN_ORDER_PATTERNS` has no pattern that only matches text that the first pattern also matches. Each synthetic old order is still detected.
- S3. A comment says what `S1_FILES` holds and names the spec `docs/specs/q23-mirror-text-spec.md`.
- S4. All other tests in the file keep their meaning and pass. No other file changes.
