"""Q23: no orders to write, read back, verify, or resume from the suspended tracker mirror.

Run: python3 -m unittest tests.test_q23_mirror_text -v
"""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# Relative paths of the normative files that forbidden_mirror_lines checks for
# suspended tracker mirror orders, as listed in docs/specs/q23-mirror-text-spec.md.
S1_FILES = (
    "WORKFLOW.md",
    "global-config/AGENTS.md",
    "global-config/skills/workflow-odd-secure/SKILL.md",
    "global-config/skills/workflow-route/SKILL.md",
    "global-config/skills/workflow-route/references/session-decisions.md",
    "verify/checkers/routing-canonical.md",
)

SUSPENDED_STATEMENT = (
    "The Magic Context mirror (`ODD_TASKS key=odd/{project}/{feature-name}/tasks`) "
    "is suspended. The repository tracker is the record. A copy back from Magic "
    "Context is not permitted because it loses the line breaks."
)

# Phrases that order an agent to write, read back, verify, or resume from the
# suspended Magic Context mirror of a tracker. Legitimate mirror mentions
# (plugin/verifier mirror, `.atl` mirror, tiny-fix prohibition, suspension
# statement) contain none of these phrases.
FORBIDDEN_ORDER_PATTERNS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"(?:its|the)?\s*(?:complete |full |final )?(?:ODD )?(?:tracker )?Magic Context mirror",
        r"the (?:full|final|complete|ODD) tracker mirror",
        r"Magic Context is its recovery mirror",
        r"in the tracker and mirror",
        r"mirror write and verification|the mirror write is not performed|with mirror write",
        r"for mirror verification|read back the mirror|read back both|on long-chat resume read both",
        r"owns writing and verifying|writes and verifies the",
    )
)

# Synthetic old-text orders; each must be caught by the detector.
SYNTHETIC_OLD_ORDERS = (
    "record `route: delegated` in `odd/tasks/<feature-name>.md` and its complete Magic Context mirror. "
    "Record actual named Task dispatch and result after delegation; update and read back both",
    "The deterministic host tool owns writing and verifying the full tracker mirror in Magic Context",
    "the deterministic host tool writes and verifies the final tracker mirror",
    "with mirror write and verification owned by the deterministic host tool",
    "record a `review-size-exception` and its technical reason in the tracker and mirror",
    "record the closure assessment and acknowledged outcome in the tracker and Magic Context mirror",
    "actual Task dispatch plus verification afterward in the feature document and full Magic Context mirror",
    "create or update the task record and its Magic Context mirror before the first source edit",
)

# Legitimate mirror mentions that must not be flagged.
LEGITIMATE_MIRROR_MENTIONS = (
    "Any code/config change to the registration tool itself remains a **Global tooling change** "
    "and follows source -> native RDD review checkpoint (when enabled) -> verified mirror.",
    "The `.atl` mirror is the canonical agent-readable fallback evidence",
    "No tracker, advice record, or mirror is created by the orchestrator route.",
    "For understood, mechanically bounded few-line work with no contract/security effect, "
    "create no tracker, advice record, or mirror.",
    "verifier-owned exact mirror",
    "reviewed plugin mirrors",
    SUSPENDED_STATEMENT,
)


def forbidden_mirror_lines(text):
    """Return (line_number, line) for orders on the suspended Magic Context tracker mirror."""
    out = []
    for number, line in enumerate(text.splitlines(), 1):
        remaining = line.replace(SUSPENDED_STATEMENT, "")
        for pattern in FORBIDDEN_ORDER_PATTERNS:
            if pattern.search(remaining):
                out.append((number, line.strip()))
                break
    return out


class Q23MirrorText(unittest.TestCase):
    def test_no_forbidden_mirror_orders_in_s1_files(self):
        for relpath in S1_FILES:
            with self.subTest(path=relpath):
                path = REPO / relpath
                self.assertTrue(path.is_file(), f"{relpath} missing")
                found = forbidden_mirror_lines(path.read_text(encoding="utf-8"))
                self.assertEqual(found, [], f"forbidden mirror order in {relpath}: {found}")

    def test_order_after_suspended_statement_is_detected(self):
        sample = SUSPENDED_STATEMENT + " Record it in the tracker and its Magic Context mirror."
        found = forbidden_mirror_lines(sample)
        self.assertEqual(
            found,
            [(1, sample.strip())],
            f"detector missed order on suspended statement line: {found!r}",
        )

    def test_positive_control_catches_synthetic_old_orders(self):
        for sample in SYNTHETIC_OLD_ORDERS:
            with self.subTest(sample=sample[:60]):
                found = forbidden_mirror_lines(sample)
                self.assertTrue(found, f"detector missed old-text order: {sample!r}")

    def test_legitimate_mirror_mentions_are_not_flagged(self):
        for sample in LEGITIMATE_MIRROR_MENTIONS:
            with self.subTest(sample=sample[:60]):
                self.assertEqual(
                    forbidden_mirror_lines(sample),
                    [],
                    f"false positive on legitimate mirror mention: {sample!r}",
                )

    def test_suspended_statement_appears_once_in_workflow(self):
        text = (REPO / "WORKFLOW.md").read_text(encoding="utf-8")
        self.assertEqual(text.count(SUSPENDED_STATEMENT), 1)

    def test_route_declaration_keeps_the_tracker_readback(self):
        text = (REPO / "WORKFLOW.md").read_text(encoding="utf-8")
        line = next(line for line in text.splitlines() if line.startswith("- **Route declaration:**"))
        self.assertIn("read the tracker back before marking the task complete", line)

    def test_routing_block_matches_canonical(self):
        begin = "<!-- user:workflow-routing -->"
        end = "<!-- /user:workflow-routing -->"

        def block(path):
            text = (REPO / path).read_text(encoding="utf-8")
            return text[text.index(begin):text.index(end) + len(end)].rstrip("\n")

        self.assertEqual(block("global-config/AGENTS.md"), block("verify/checkers/routing-canonical.md"))


if __name__ == "__main__":
    unittest.main()
