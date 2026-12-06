"""Q182: no retired agent name remains in the source surfaces.

Each Q182 unit adds the agent names it removes to ``RETIRED_AGENT_NAMES`` in
``verify/checkers/check-runtime-agents.cjs``; U7 runs the final all-name check.
This module runs the verifier's own predicate, ``retiredAgentPresentFailures``,
over the tracked source surfaces: ``global-config/`` (config, fallback, guard,
prompts, skills), ``verify/`` and ``scripts/derive-v2-config.py``. The verifier
applies the same predicate to the deployed config and fallback policy.

Names match as whole agent names only: a retired ``gentle-ai-verify`` must not
match ``gentle-ai-verify-lean``. The PositiveControl class proves the sweep can
fail (a planted exact name and a real name in the real files) and that it does
not match by prefix.

Run: python3 -m unittest tests/test_q182_no_retired_agents.py -v
"""

import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CHECKER = REPO / "verify" / "checkers" / "check-runtime-agents.cjs"
SURFACE_PATHS = ("global-config", "verify", "scripts/derive-v2-config.py")
DECLARATION = "const RETIRED_AGENT_NAMES="
# Vendored upstream gentle-ai text. overlay.md replaces the sections that name
# agents, and the assembled prompt in opencode.json stays in the sweep.
VENDORED_UPSTREAM = (
    "global-config/prompts/gentle-orchestrator/base.md",
    "global-config/prompts/gentle-orchestrator/upstream/orchestrator.template.md",
)
BACKTICK_NAME_RE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")


def doc_and_prompt_surfaces():
    """Return {relative path: text} for WORKFLOW.md, CLAUDE.md, roles/*.md, and prompts."""
    candidates = [
        REPO / "WORKFLOW.md",
        REPO / "CLAUDE.md",
        *sorted((REPO / "roles").glob("*.md")),
        *sorted(
            p
            for p in (REPO / "global-config" / "prompts").rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        ),
    ]
    surfaces = {}
    for path in candidates:
        relative = path.relative_to(REPO).as_posix()
        if relative in VENDORED_UPSTREAM or not path.is_file():
            continue
        try:
            surfaces[relative] = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
    return surfaces


def backtick_retired_agent_failures(names, surfaces):
    """Return failures for any backtick-quoted retired agent name in surfaces."""
    retired = set(names)
    failures = []
    for relative, text in sorted(surfaces.items()):
        for line_no, line in enumerate(text.splitlines(), 1):
            for match in BACKTICK_NAME_RE.finditer(line):
                name = match.group(1)
                if name in retired:
                    failures.append(f"RETIRED_AGENT_BACKTICK: {relative}:{line_no}: `{name}`")
    return failures


def extract_function(source, signature):
    start = source.index(signature)
    brace = source.index("{", start)
    depth = 0
    for index in range(brace, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[start : index + 1]
    raise AssertionError(f"unterminated function: {signature}")


def retired_names(source):
    """Return the production retired-name list (one JSON array on one line)."""
    start = source.index(DECLARATION) + len(DECLARATION)
    return json.loads(source[start : source.index("\n", start)])


def source_surfaces():
    """Return {relative path: text} for every tracked file under the surfaces.

    The line that declares the retired-name list is dropped, so the list does
    not match itself.
    """
    listed = subprocess.run(
        ["git", "-C", str(REPO), "ls-files", "-z", "--", *SURFACE_PATHS],
        capture_output=True, check=True,
    ).stdout.decode("utf-8").split("\0")
    surfaces = {}
    for relative in filter(None, listed):
        path = REPO / relative
        if relative in VENDORED_UPSTREAM or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        surfaces[relative] = "\n".join(
            line for line in text.splitlines() if DECLARATION not in line
        )
    return surfaces


class SweepHarness(unittest.TestCase):
    """Load the production predicate and the source surfaces once."""

    @classmethod
    def setUpClass(cls):
        cls.runtime = shutil.which("node") or shutil.which("bun")
        if cls.runtime is None:
            raise unittest.SkipTest("no JavaScript runtime found (node or bun)")
        source = CHECKER.read_text(encoding="utf-8")
        cls.names = retired_names(source)
        cls.program = (
            extract_function(source, "function retiredAgentPresentFailures(")
            + "\nconst input=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            + "process.stdout.write(JSON.stringify(retiredAgentPresentFailures(input.names,input.surfaces)))"
        )
        cls.surfaces = source_surfaces()

    def sweep(self, names, surfaces):
        result = subprocess.run(
            [self.runtime, "-e", self.program],
            input=json.dumps({"names": names, "surfaces": surfaces}),
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)


class RetiredAgentSweep(SweepHarness):
    def test_the_retired_list_is_a_list_of_unique_names(self):
        self.assertIsInstance(self.names, list)
        self.assertTrue(all(isinstance(name, str) and name for name in self.names), self.names)
        self.assertEqual(len(set(self.names)), len(self.names))
        self.assertIn("pm-odd", self.names)
        self.assertIn("pm-systematic", self.names)
        self.assertIn("planner", self.names)
        self.assertIn("planner-evidence", self.names)
        for name in (
            "advisor-design-pre", "advisor-design-post",
            "advisor-integration-pre", "advisor-integration-post",
            "advisor-maintainability-pre", "advisor-maintainability-post",
            "advisor-security-pre", "advisor-security-post",
            "advisor-spec-pre", "advisor-spec-post",
            "advisor-testing-pre", "advisor-testing-post",
            "advisor-evidence",
            "gentle-ai-verify", "gentle-ai-verify-routine", "odd-apply",
        ):
            self.assertIn(name, self.names)

    def test_vendored_exclusions_are_real_files(self):
        for relative in VENDORED_UPSTREAM:
            self.assertTrue((REPO / relative).is_file(), relative)
        self.assertIn("global-config/opencode.json", self.surfaces)

    def test_the_sweep_reads_every_surface_root(self):
        for root in SURFACE_PATHS:
            with self.subTest(root=root):
                self.assertTrue(any(path == root or path.startswith(root + "/") for path in self.surfaces))

    def test_no_retired_name_in_the_source_surfaces(self):
        self.assertEqual(self.sweep(self.names, self.surfaces), [])


class PositiveControl(SweepHarness):
    """Prove the sweep can fail and does not match by prefix."""

    def test_planted_exact_retired_name_is_reported(self):
        surfaces = {"planted.json": '{"task":{"synthetic-retired-agent":"allow"}}'}
        self.assertEqual(
            self.sweep(["synthetic-retired-agent"], surfaces),
            ["RETIRED_AGENT_PRESENT: planted.json: synthetic-retired-agent"],
        )

    def test_real_name_in_the_real_files_is_reported(self):
        failures = self.sweep(["gentle-ai-verify-lean"], self.surfaces)
        self.assertIn(
            "RETIRED_AGENT_PRESENT: global-config/opencode.json: gentle-ai-verify-lean",
            failures,
        )

    def test_a_longer_agent_name_is_not_a_match(self):
        surfaces = {"probe.md": "`gentle-ai-verify-lean`, gentle-ai-verify-astra and x-gentle-ai-verify"}
        self.assertEqual(self.sweep(["gentle-ai-verify"], surfaces), [])

    def test_a_stale_astra_alias_is_reported_and_the_lean_verifier_is_not(self):
        retired = self.names
        for alias in ("gentle-ai-verify-astra", "gentle-ai-verify-routine-astra", "odd-apply-astra"):
            self.assertIn(alias, retired)
        surfaces = {"config": '{"agent":{"gentle-ai-verify-astra":{},"gentle-ai-verify-lean":{}}}'}
        failures = self.sweep(retired, surfaces)
        self.assertIn("RETIRED_AGENT_PRESENT: config: gentle-ai-verify-astra", failures)
        self.assertFalse(any(f.endswith(": gentle-ai-verify-lean") for f in failures))

    def test_an_unreadable_surface_is_reported(self):
        self.assertEqual(
            self.sweep([], {"missing": None}),
            ["RETIRED_AGENT_SURFACE_UNREADABLE: missing"],
        )


class DocAndPromptRetiredAgentSweep(SweepHarness):
    """Final absence sweep over docs, roles, and prompts for backtick-quoted retired names."""

    def test_doc_and_prompt_surfaces_cover_all_required_roots(self):
        surfaces = doc_and_prompt_surfaces()
        for required in (
            "WORKFLOW.md",
            "CLAUDE.md",
            "roles/tier-5.md",
            "global-config/prompts/gentle-orchestrator/overlay.md",
        ):
            self.assertIn(required, surfaces)

    def test_no_backtick_quoted_retired_name_in_docs_roles_and_prompts(self):
        self.assertEqual(backtick_retired_agent_failures(self.names, doc_and_prompt_surfaces()), [])

    def test_positive_control_planted_backtick_quoted_name_fails(self):
        failures = backtick_retired_agent_failures(
            self.names,
            {"probe.md": "Use `pm-odd` and `gentle-ai-verify`."},
        )
        self.assertEqual(
            failures,
            [
                "RETIRED_AGENT_BACKTICK: probe.md:1: `pm-odd`",
                "RETIRED_AGENT_BACKTICK: probe.md:1: `gentle-ai-verify`",
            ],
        )

    def test_negative_control_prose_words_and_lean_verifier_pass(self):
        failures = backtick_retired_agent_failures(
            self.names,
            {"probe.md": "The planner and advisor hand off to `gentle-ai-verify-lean` and `gentle-ai-worker`."},
        )
        self.assertEqual(failures, [])


if __name__ == "__main__":
    unittest.main()
