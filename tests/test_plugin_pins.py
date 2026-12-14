"""Pinned plugin set in global-config/ must be consistent (OpenCode V2 Phase A).

V1's tui.json is retired; opencode.json is the only canonical pin source.
"""
import json
import re
import unittest
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "global-config"
SHARED = ("@fro.bot/systematic", "@cortexkit/opencode-magic-context", "@cortexkit/aft-opencode")


def split_spec(spec):
    m = re.fullmatch(r"(@[^@/]+/[^@]+|[^@/][^@]*)(?:@(.+))?", spec)
    return (m.group(1), m.group(2)) if m else (spec, None)


def registry_unpinned(entries):
    out = []
    for e in entries:
        if e.startswith(("/", ".", "~", "file:")):
            continue
        name, version = split_spec(e)
        if version is None or not re.fullmatch(r"\d+\.\d+\.\d+", version):
            out.append(e)
    return out


def versions(entries):
    return {split_spec(e)[0]: split_spec(e)[1] for e in entries if not e.startswith(("/", ".", "~", "file:"))}


class PinTests(unittest.TestCase):
    def setUp(self):
        self.server = json.loads((CONFIG / "opencode.json").read_text())["plugin"]

    def test_detector_flags_unpinned_entry(self):
        # positive control: the detector can see an unversioned and a @latest entry
        self.assertEqual(registry_unpinned(["a-plugin", "@x/y@latest", "@x/z@1.2.3", "/abs/path.tsx"]),
                         ["a-plugin", "@x/y@latest"])

    def test_tui_json_is_retired(self):
        # Positive control: the same scan finds the surviving canonical source.
        self.assertTrue((CONFIG / "opencode.json").is_file())
        self.assertFalse((CONFIG / "tui.json").exists())

    def test_target_versions(self):
        s = versions(self.server)
        # Systematic and Magic Context are updated by the guarded update flow (plugin_pins.py), so only the exact-pin shape is asserted.
        for name in ("@fro.bot/systematic", "@cortexkit/opencode-magic-context"):
            self.assertRegex(s[name], r"^\d+\.\d+\.\d+$", name)
        self.assertEqual(s["@cortexkit/aft-opencode"], "0.66.0")

    def test_every_registry_entry_is_an_exact_pin(self):
        self.assertEqual(registry_unpinned(self.server), [])

    def test_systematic_config_has_no_workflow_guard(self):
        text = (CONFIG / "systematic.jsonc").read_text()
        self.assertNotIn("workflow_guard", text)


if __name__ == "__main__":
    unittest.main()
