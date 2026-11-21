"""Structural contract for the one-week usage-ledger baseline documentation.

Read-only checks over the active docs; preserved historical quotations and dated
records are not targets. Run: python3 -m unittest tests.test_usage_ledger_docs -v
"""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CRITERIA = ROOT / "docs" / "specs" / "multi-tier-orchestration-criteria.md"
SPEC = ROOT / "docs" / "specs" / "multi-tier-orchestration.md"
BRAINSTORM = ROOT / "docs" / "brainstorms" / "usage-ledger-design.md"
TODO = ROOT / "docs" / "TODO.md"
EXAMPLE = ROOT / "scripts" / "usage-ledger.example.json"
THRESHOLDS = {
    "claude": {"unit": "tokens", "window_hours": 5, "limit": 1000000, "downgrade_at": 0.7, "skip_tier3_at": 0.9},
    "openai": {"unit": "tokens", "window_hours": 5, "limit": 1000000, "downgrade_at": 0.7, "skip_tier3_at": 0.9},
    "google": {"unit": "calls", "window_hours": 24, "limit": 50, "downgrade_at": 0.7, "skip_tier3_at": 0.9},
}


def read(path):
    return path.read_text(encoding="utf-8")


def row(document, key):
    rows = [line for line in document.splitlines() if line.startswith("| %s |" % key)]
    if len(rows) != 1:
        raise AssertionError("expected one %s row, found %r" % (key, rows))
    return rows[0].lower()


def body(document, heading):
    start = document.index("\n" + heading) + 1
    rest = document[len(heading) + start:]
    end = rest.find("\n## ")
    return (rest if end < 0 else rest[:end]).lower()


class UsageLedgerDocsTests(unittest.TestCase):
    def test_s9_is_a_representative_week(self):
        text = row(read(CRITERIA), "S9")
        self.assertIn("seven consecutive local dates", text)
        self.assertIn("weekday", text)
        self.assertNotIn("one-day baseline with per-subscription feasibility calculations", text)

    def test_s3_and_s4_verifications_are_one_week(self):
        document = read(CRITERIA)
        for key, subscription in (("S3", "claude"), ("S4", "codex")):
            with self.subTest(key=key):
                text = row(document, key)
                self.assertIn(subscription, text)
                self.assertIn("one-week", text)
                self.assertNotIn("one-day", text)

    def test_section_10_is_a_measured_representative_week(self):
        text = body(read(SPEC), "## 10. Usage monitoring and feasibility")
        for needle in ("representative week", "seven consecutive local dates", "weekday spread", "measured one-week baseline"):
            self.assertIn(needle, text)
        self.assertNotIn("one representative day", text)

    def test_section_12_item_3_is_one_week(self):
        text = body(read(SPEC), "## 12. Proving the design before building")
        item = next(line for line in text.splitlines() if line.startswith("3. "))
        self.assertIn("one-week", item)
        self.assertNotIn("a one-day usage baseline per subscription", item)

    def test_q120_description_is_one_week(self):
        text = body(read(TODO), "### Q120.")
        description = next(line for line in text.splitlines() if line.startswith("- **description:**"))
        self.assertIn("one-week", description)
        self.assertNotIn("capture a one-day baseline per subscription", description)

    def test_q120_status_records_merged_code(self):
        text = body(read(TODO), "### Q120.")
        status = next(line for line in text.splitlines() if line.startswith("- **status:**"))
        self.assertIn("d57becb", status)
        self.assertIn("2026-11-23..29", status)
        self.assertIn("pending", status)

    def test_q101_track_a_bullet_is_one_week(self):
        bullet = next(line for line in read(TODO).splitlines() if "usage ledger and a" in line).lower()
        self.assertIn("one-week", bullet)
        self.assertNotIn("one-day baseline per subscription", bullet)

    def test_brainstorm_heading_is_retitled(self):
        heading = next(line for line in read(BRAINSTORM).splitlines() if line.startswith("## 5.")).lower()
        self.assertIn("one-week", heading)
        self.assertNotIn("one-day baseline procedure (one day per subscription)", heading)

    def test_brainstorm_states_the_seven_date_rule(self):
        text = body(read(BRAINSTORM), "## 5. One-week baseline procedure (seven consecutive local dates)")
        for needle in ("seven consecutive local dates", "from and to are dates", "to is inclusive", "monday", "europe/london"):
            self.assertIn(needle, text)

    def test_brainstorm_retrospective_is_not_live(self):
        text = body(read(BRAINSTORM), "## 5. One-week baseline procedure (seven consecutive local dates)")
        for needle in ("retrospective", "2026-11-13", "2026-11-19", "not the live baseline"):
            self.assertIn(needle, text)

    def test_example_note_is_one_week_and_limits_are_unchanged(self):
        config = json.loads(read(EXAMPLE))
        self.assertIn("one-week", config["_note"].lower())
        self.assertNotIn("one-day", config["_note"].lower())
        expected = {
            "tier_map": [
                {"project": "/path/to/a/tier-2-checkout", "tier": "2"},
                {"subscription": "openai", "model": "gpt-example", "tier": "4"},
            ],
            "thresholds": THRESHOLDS,
        }
        self.assertEqual({key: value for key, value in config.items() if key != "_note"}, expected)
