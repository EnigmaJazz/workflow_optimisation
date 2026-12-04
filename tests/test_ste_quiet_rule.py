"""Q185: the owner:ste-quiet rule survives sync and stays in Simplified Technical English.

Every assertion has a mutation control: a check that cannot fail proves nothing.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
try:
    from tests.verifier_source import verifier_text
except ImportError:  # run as a script from tests/
    from verifier_source import verifier_text

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / "global-config" / "AGENTS.md"
OVERLAY = ROOT / "global-config" / "prompts" / "gentle-orchestrator" / "overlay.md"
CONFIG = ROOT / "global-config" / "opencode.json"
ASSEMBLER = ROOT / "global-config" / "prompts" / "gentle-orchestrator" / "assemble-orchestrator-prompt.py"
BEGIN = "<!-- owner:ste-quiet -->"
END = "<!-- /owner:ste-quiet -->"
HEADING = "### Owner Reporting and Simplified Technical English"
PERSONA = "This block overrides persona language and tone for reply text and for text between agents."
CUE = "Report per the `owner:ste-quiet` rule in `AGENTS.md`."
NAMES = ("pm-odd", "pm-systematic", "gentle-ai-worker", "gentle-ai-worker-local", "odd-apply")
LITERALS = (
    "20 words maximum",
    "25 words maximum",
    "the condition first",
    "before the instruction",
    "overrides persona language and tone",
    "the result in one sentence",
    'or "None"',
)

PAIR_NAMES = (
    "gentle-ai:codegraph-guidance",
    "gentle-ai:subagent-cancellation",
    "user:grep-tool-enforcement",
    "owner:ste-quiet",
)
REPORT_LINE = (
    "Report to the owner only when the owner must decide or act, or when work is complete or blocked. "
    "Send no progress update, delegation notice or answered-question notice; put them in the end summary."
)
WRITE_LINE = (
    "Write owner text and agent-to-agent text in ASD-STE100 Simplified Technical English. "
    "This block overrides persona language and tone for reply text and for text between agents."
)


def pair_markers(name):
    return "<!-- %s -->" % name, "<!-- /%s -->" % name


def bounded_compare_program():
    """Extract the real PY_COMPARE_BOUNDED heredoc body from the executing verifier text."""
    text = verifier_text()
    opener = "<<'PY_COMPARE_BOUNDED'\n"
    closer = "\nPY_COMPARE_BOUNDED\n"
    assert text.count(opener) == 1, "exactly one PY_COMPARE_BOUNDED open delimiter expected"
    assert text.count(closer) == 1, "exactly one PY_COMPARE_BOUNDED close delimiter expected"
    return text.split(opener, 1)[1].split(closer, 1)[0]


def bounded_fixture():
    """One text carrying all four marker pairs the verifier compares."""
    parts = []
    for name in PAIR_NAMES:
        body = "Report only when the owner must decide." if name == "owner:ste-quiet" else "fixture body for " + name
        begin, end = pair_markers(name)
        parts.append("%s\n%s\n%s\n" % (begin, body, end))
    return "".join(parts)


def block(text):
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise AssertionError("marker pair must occur exactly once")
    start = text.index(BEGIN)
    end = text.index(END, start) + len(END)
    if start >= end:
        raise AssertionError("end marker must follow begin marker")
    return text[start:end]


def prose(text):
    lines = block(text).splitlines()[1:-1]
    return [line for line in lines if line.strip() and not line.startswith("#")]


def managed_regions(text):
    regions = []
    for match in re.finditer(r"<!-- (gentle-ai:[\w-]+) -->", text):
        name = match.group(1)
        close = "<!-- /%s -->" % name
        if text.count(close) != 1:
            raise AssertionError("unbalanced managed pair %s" % name)
        regions.append((match.start(), text.index(close, match.end()) + len(close)))
    return regions


def overlaps(a, b):
    return a[0] < b[1] and b[0] < a[1]


def ste_errors(text):
    errors = []
    text = "\n".join(line for line in text.split("\n") if not line.lstrip().startswith("#"))
    if "!" in text:
        errors.append("exclamation")
    outside = re.sub(r"`[^`]*`", "", text)
    for token in re.findall(r"\b[A-Za-z][A-Za-z0-9-]*\b", outside):
        if len(token) >= 2 and token.isupper() and not any(c.isdigit() for c in token):
            errors.append("ALL-CAPS token " + token)
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        sentence = sentence.strip()
        if not sentence:
            continue
        words = re.findall(r"[A-Za-z0-9'-]+", sentence)
        if len(words) > 25:
            errors.append("sentence with %d words" % len(words))
    return errors


def cue_errors(prompt):
    errors = []
    if prompt.count(CUE) != 1 or not prompt.endswith(CUE):
        errors.append("cue missing, duplicated or not at end")
    if len("\n\n" + CUE) > 81:
        errors.append("appended length too large")
    return errors


def assemble():
    result = subprocess.run([sys.executable, str(ASSEMBLER)], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return result.stdout


V2_BIN_OPENCODE = Path("/home/james/.local/share/opencode-v2/prefix/node_modules/.bin/opencode")


class OwnerSteQuietTests(unittest.TestCase):
    def test_marker_pair_is_unique_and_ordered(self):
        text = AGENTS.read_text(encoding="utf-8")
        self.assertEqual(block(text).count(BEGIN), 1)
        self.assertEqual(text.index(BEGIN) + len(BEGIN), text.index("\n", text.index(BEGIN)))
        self.assertLess(text.index(BEGIN), text.index(END))
        with self.assertRaises(AssertionError):
            block(text.replace(END, ""))
        with self.assertRaises(AssertionError):
            block(text + "\n" + END)

    def test_block_lies_outside_every_managed_region(self):
        text = AGENTS.read_text(encoding="utf-8")
        start, end = text.index(BEGIN), text.index(END) + len(END)
        regions = managed_regions(text)
        self.assertTrue(regions, "positive control: managed pairs must exist")
        self.assertFalse([r for r in regions if overlaps((start, end), r)])
        overlapping = text.replace(BEGIN, "<!-- gentle-ai:probe -->\n" + BEGIN + "\n<!-- /gentle-ai:probe -->")
        a, b = overlapping.index(BEGIN), overlapping.index(END) + len(END)
        self.assertTrue([r for r in managed_regions(overlapping) if overlaps((a, b), r)],
                        "positive control: an overlapping managed pair must be detected")

    def test_required_literals_and_ste_shape(self):
        body = "\n".join(prose(AGENTS.read_text(encoding="utf-8")))
        for literal in LITERALS:
            self.assertIn(literal, body)
            self.assertNotIn(literal, body.replace(literal, "", 1))
        self.assertEqual(ste_errors(body), [])
        self.assertEqual(ste_errors("### " + "word " * 30, ), [], "headings are not sentences")
        self.assertTrue(ste_errors(body + "\nPlant a bang!"))
        self.assertTrue(ste_errors(body + "\nUse ALWAYS here."))

    def test_overlay_and_assembler_carry_the_rule_once(self):
        overlay = OVERLAY.read_text(encoding="utf-8")
        self.assertEqual(overlay.count("<!-- SECURE:BEGIN id=user:ste-quiet "), 1)
        self.assertEqual(overlay.count("<!-- SECURE:END id=user:ste-quiet -->"), 1)
        assembled = assemble()
        self.assertEqual(assembled.count(HEADING), 1)
        self.assertEqual(assembled.count(PERSONA), 1)
        self.assertEqual(assembled.count("no progress update"), 1)

    def test_overlay_body_matches_reviewed_source_body(self):
        source = block(AGENTS.read_text(encoding="utf-8")).splitlines()[2:-1]
        overlay_lines = OVERLAY.read_text(encoding="utf-8").splitlines()
        start = overlay_lines.index("<!-- SECURE:BEGIN id=user:ste-quiet kind=add after=### Core Role -->")
        end = overlay_lines.index("<!-- SECURE:END id=user:ste-quiet -->", start)
        overlay_body = overlay_lines[start + 2:end]
        self.assertEqual(overlay_body, source)
        # In-memory control: the exact comparison fails when the blank line between
        # the two paragraphs is removed, so it is not vacuous on blank-line drift.
        index = overlay_body.index(REPORT_LINE)
        self.assertEqual(overlay_body[index + 1], "")
        self.assertEqual(overlay_body[index + 2], WRITE_LINE)
        self.assertEqual(source[source.index(REPORT_LINE) + 1], "")
        blank_removed = overlay_body[:index + 1] + overlay_body[index + 2:]
        self.assertNotEqual(blank_removed, source)
        self.assertNotEqual(blank_removed, overlay_body)

    def test_verifier_bounded_compare_program_rejects_owner_drift(self):
        program = bounded_compare_program()
        with tempfile.TemporaryDirectory(prefix="q185-compare-") as tmp:
            script = Path(tmp) / "compare.py"
            script.write_text(program, encoding="utf-8")

            def run(active_text, source_text):
                active = Path(tmp) / "active.md"
                source_path = Path(tmp) / "source.md"
                active.write_text(active_text, encoding="utf-8")
                source_path.write_text(source_text, encoding="utf-8")
                result = subprocess.run(
                    [sys.executable, str(script), str(active), str(source_path)],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                return result.returncode

            source = bounded_fixture()
            begin, end = pair_markers("owner:ste-quiet")
            missing = source.replace(begin + "\n", "").replace(end + "\n", "")
            duplicate = source.replace(begin + "\n", begin + "\n" + begin + "\n", 1)
            changed = source.replace("must decide.", "must decidX.", 1)
            self.assertNotEqual((missing, duplicate, changed), (source, source, source))
            rc_identical = run(source, source)
            rc_missing = run(missing, source)
            rc_duplicate = run(duplicate, source)
            rc_changed = run(changed, source)
            reviewed = AGENTS.read_text(encoding="utf-8")
            rc_identity = run(reviewed, reviewed)
            print(
                "PY_COMPARE_BOUNDED rcs: identical=%d missing_owner=%d duplicate_begin=%d changed_body=%d identity=%d"
                % (rc_identical, rc_missing, rc_duplicate, rc_changed, rc_identity)
            )
            self.assertEqual(rc_identical, 0)
            self.assertEqual(rc_missing, 1)
            self.assertEqual(rc_duplicate, 1)
            self.assertEqual(rc_changed, 1)
            self.assertEqual(rc_identity, 0)

    @unittest.skipIf(shutil.which("gentle-ai") is None, "gentle-ai is not installed")
    def test_isolated_sync_survival(self):
        scratch = tempfile.mkdtemp(prefix="q185-ste-")
        try:
            source = Path(scratch) / "global-config"
            shutil.copytree(ROOT / "global-config", source)
            home = Path(scratch) / "home"
            xdg_config = home / "config"
            env = {
                "HOME": str(home),
                "XDG_CONFIG_HOME": str(xdg_config),
                "XDG_DATA_HOME": str(home / "data"),
                "XDG_CACHE_HOME": str(home / "cache"),
                "XDG_STATE_HOME": str(home / "state"),
                "PATH": os.environ.get("PATH", ""),
            }
            if V2_BIN_OPENCODE.exists():
                env["PATH"] = str(V2_BIN_OPENCODE.parent) + os.pathsep + env["PATH"]
            else:
                self.skipTest("trusted V2 opencode binary is absent: " + str(V2_BIN_OPENCODE))
            real_home = Path.home().resolve()
            for key, value in env.items():
                if key == "PATH":
                    continue
                self.assertNotEqual(Path(value).resolve(), real_home, key + " must stay in scratch")
                self.assertFalse(Path(value).resolve().is_relative_to(real_home), key + " must not be under the live home")
            deployed = xdg_config / "opencode" / "AGENTS.md"
            self.assertFalse(deployed.resolve().is_relative_to(real_home), "deployed copy must not be the live config")
            deployed.parent.mkdir(parents=True, exist_ok=True)

            reviewed = AGENTS.read_bytes()
            seed = reviewed.replace(
                (REPORT_LINE + "\n\n" + WRITE_LINE).encode("utf-8"),
                (REPORT_LINE + "\n" + WRITE_LINE).encode("utf-8"),
            )
            self.assertNotEqual(seed, reviewed, "drift seed must differ by exactly the blank line")

            def run_sync():
                return subprocess.run(
                    ["gentle-ai", "sync"], cwd=source, env=env,
                    capture_output=True, text=True, timeout=120,
                )

            def assert_pairs(text, label):
                for name in PAIR_NAMES:
                    begin_marker, end_marker = pair_markers(name)
                    self.assertEqual(text.count(begin_marker), 1, "%s: %s begin" % (label, name))
                    self.assertEqual(text.count(end_marker), 1, "%s: %s end" % (label, name))

            reviewed_text = reviewed.decode("utf-8")
            deployed.write_bytes(reviewed)
            baseline = run_sync()
            # On V2, gentle-ai sync needs @opencode/plugin installed in the config dir (network npm).
            # V2 deploys through derive --apply, which owns the owner block; skip only on this exact refusal.
            if baseline.returncode != 0 and "requires installed @opencode/plugin" in (baseline.stdout + baseline.stderr):
                self.skipTest("gentle-ai sync on V2 needs @opencode/plugin in the config dir; derive --apply is the V2 deploy path")
            self.assertEqual(baseline.returncode, 0, baseline.stderr)
            self.assertEqual(block((source / "AGENTS.md").read_bytes().decode("utf-8")), block(reviewed_text))
            self.assertEqual(block(deployed.read_bytes().decode("utf-8")), block(reviewed_text))
            assert_pairs(deployed.read_bytes().decode("utf-8"), "baseline")

            deployed.write_bytes(seed)
            drifted = run_sync()
            self.assertEqual(drifted.returncode, 0, drifted.stderr)
            # gentle-ai sync rewrites only its own managed blocks: it keeps the owner
            # block byte for byte (drift included). derive --apply repairs owner drift.
            self.assertEqual(block(deployed.read_bytes().decode("utf-8")), block(seed.decode("utf-8")), "sync must keep the owner block unchanged")
            self.assertNotEqual(block(seed.decode("utf-8")), block(reviewed_text), "control: the seed differs inside the owner block")
            assert_pairs(deployed.read_bytes().decode("utf-8"), "repaired")
            print("gentle-ai sync rc: baseline=%d drift_seeded=%d" % (baseline.returncode, drifted.returncode))
        finally:
            shutil.rmtree(scratch)

    def test_all_five_prompts_end_with_one_cue(self):
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
        for name in NAMES:
            prompt = config["agent"][name]["prompt"]
            self.assertEqual(cue_errors(prompt), [], name)
            self.assertTrue(prompt.endswith("\n\n" + CUE), name)
            self.assertNotEqual(cue_errors(prompt.replace(CUE, "")), [], name + " control")
        for name in ("pm-odd", "pm-systematic"):
            length = len(config["agent"][name]["prompt"])
            print("%s decoded prompt: %d chars" % (name, length))
            self.assertLess(length, 6000)


if __name__ == "__main__":
    unittest.main()
