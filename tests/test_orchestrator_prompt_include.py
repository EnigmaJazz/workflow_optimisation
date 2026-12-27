"""Q90-D1 U1: the orchestrator prompt is an include of the generated assembled.md.

Each consumer must refuse an inline prompt, a different target, a missing or
empty file and stale bytes. OpenCode V2 gives an empty prompt with no warning
for a missing include target, so each of these must fail loudly here.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
try:
    from tests.orchestrator_prompt import CONFIG, INCLUDE, TARGET, orchestrator_prompt
    from tests.verifier_source import verifier_text
except ImportError:  # run as a script from tests/
    from orchestrator_prompt import CONFIG, INCLUDE, TARGET, orchestrator_prompt
    from verifier_source import verifier_text

ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT / "global-config" / "prompts" / "gentle-orchestrator"
ASSEMBLER = SOURCE_DIR / "assemble-orchestrator-prompt.py"
CHECKERS = ROOT / "verify" / "checkers"
V2_PROMPT_CHECK = CHECKERS / "check-orchestrator-prompt-v2.py"


def assemble(*args, script=ASSEMBLER):
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, timeout=30)


def fixture_root(tmp, prompt=INCLUDE, content=None):
    """A copy of the prompt sources. content: None = assembled, False = no file."""
    root = Path(tmp)
    target_dir = root / "global-config" / "prompts" / "gentle-orchestrator"
    target_dir.mkdir(parents=True)
    for name in ("assemble-orchestrator-prompt.py", "base.md", "overlay.md"):
        shutil.copy(SOURCE_DIR / name, target_dir / name)
    (root / "global-config" / "opencode.json").write_text(
        json.dumps({"agent": {"gentle-orchestrator": {"prompt": prompt}}}), encoding="utf-8")
    if content is not False:
        (target_dir / "assembled.md").write_bytes(assemble().stdout if content is None else content)
    return root


# label -> (fixture arguments, expected failure code)
BAD_FIXTURES = {
    "inline": ({"prompt": "inline text"}, "ORCHESTRATOR_PROMPT_INCLUDE_INVALID"),
    "wrong target": ({"prompt": "{file:./prompts/stage-review.md}"}, "ORCHESTRATOR_PROMPT_INCLUDE_INVALID"),
    "missing": ({"content": False}, "ORCHESTRATOR_PROMPT_FILE_MISSING"),
    "empty": ({"content": b"\n"}, "ORCHESTRATOR_PROMPT_FILE_EMPTY"),
}


class CommittedPromptTests(unittest.TestCase):
    def test_config_holds_the_exact_include(self):
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
        self.assertEqual(config["agent"]["gentle-orchestrator"]["prompt"], INCLUDE)

    def test_committed_file_equals_the_assembler_output(self):
        self.assertEqual(orchestrator_prompt().encode("utf-8"), assemble().stdout)
        self.assertEqual(assemble("--check").returncode, 0)

    def test_installer_searches_the_assembled_file(self):
        script = (ROOT / "scripts" / "install-multi-tier-v2.sh").read_text(encoding="utf-8")
        needle = "Run independent implementation units in parallel"
        self.assertIn('grep -q "%s" "$WORKFLOW/global-config/%s"' % (needle, TARGET), script)
        self.assertIn(needle, orchestrator_prompt())


class HelperTests(unittest.TestCase):
    def test_helper_refuses_each_bad_fixture(self):
        for label, (arguments, _code) in BAD_FIXTURES.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                root = fixture_root(tmp, **arguments)
                with self.assertRaises(AssertionError):
                    orchestrator_prompt(root / "global-config" / "opencode.json")


class AssemblerWriteCheckTests(unittest.TestCase):
    def test_write_then_check_and_stale_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "assembled.md"
            missing = assemble("--check", "--output", str(output))
            self.assertEqual(missing.returncode, 1, missing.stderr)
            self.assertFalse(output.exists())
            written = assemble("--write", "--output", str(output))
            self.assertEqual(written.returncode, 0, written.stderr)
            self.assertEqual(output.read_bytes(), assemble().stdout)
            self.assertEqual(assemble("--check", "--output", str(output)).returncode, 0)
            output.write_bytes(output.read_bytes() + b"drift\n")
            self.assertEqual(assemble("--check", "--output", str(output)).returncode, 1)

    def test_failed_assembly_keeps_the_valid_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "assembled.md"
            output.write_bytes(b"valid\n")
            overlay = Path(tmp) / "overlay.md"
            overlay.write_text("no blocks\n", encoding="utf-8")
            result = assemble("--write", "--overlay", str(overlay), "--output", str(output))
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(output.read_bytes(), b"valid\n")
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["assembled.md", "overlay.md"])

    def test_write_and_check_are_mutually_exclusive(self):
        result = assemble("--write", "--check", "--output", "/nonexistent/assembled.md")
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"not allowed with", result.stderr)


class VerifierStaticCheckTests(unittest.TestCase):
    """The python block of check_embedded_orchestrator_prompt on fixture roots."""

    def run_check(self, root):
        check = verifier_text().split("check_embedded_orchestrator_prompt() {", 1)[1].split("\n}", 1)[0]
        block = check.split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
        return subprocess.run([sys.executable, "-c", block, str(root)], capture_output=True, text=True, timeout=40)

    def test_good_fixture_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_check(fixture_root(tmp))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_bad_fixtures_fail(self):
        cases = dict(BAD_FIXTURES, stale=({"content": b"old\n"}, "ORCHESTRATOR_PROMPT_ASSEMBLER_DRIFT"))
        for label, (arguments, code) in cases.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                result = self.run_check(fixture_root(tmp, **arguments))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(code, result.stdout)


    def test_a_failed_check_reaches_the_shell_function(self):
        body = verifier_text().split("check_embedded_orchestrator_prompt() {", 1)[1].split("\n}", 1)[0]
        for arguments, expected in (({}, "OK"), ({"content": b"old\n"}, "FAIL")):
            with self.subTest(expected), tempfile.TemporaryDirectory() as tmp:
                script = ("fail() { echo FAIL; }\ncheck_embedded_orchestrator_prompt() {" + body +
                          "\n}\nout=$(check_embedded_orchestrator_prompt)\ncase \"$out\" in FAIL*) echo FAIL;; *) echo OK;; esac\n")
                result = subprocess.run(["bash", "-c", script], env={**os.environ, "WORKSPACE": str(fixture_root(tmp, **arguments))},
                                        capture_output=True, text=True, timeout=40)
                self.assertEqual(result.stdout.strip(), expected, result.stderr)


class RuntimeAgentsResolverTests(unittest.TestCase):
    """resolveOrchestratorPromptInclude from check-runtime-agents.cjs."""

    @classmethod
    def setUpClass(cls):
        cls.runtime = shutil.which("node") or shutil.which("bun")
        if cls.runtime is None:
            raise unittest.SkipTest("no JavaScript runtime found (node or bun)")
        cls.source = (CHECKERS / "check-runtime-agents.cjs").read_text(encoding="utf-8")

    def resolve(self, root):
        start = self.source.index("const ORCHESTRATOR_PROMPT_INCLUDE=")
        end = self.source.index("\n}\n", start) + 3
        config = root / "global-config" / "opencode.json"
        script = (
            'const fs=require("fs"),path=require("path")\n' + self.source[start:end]
            + "const config=JSON.parse(fs.readFileSync(%s,'utf8'))\n" % json.dumps(str(config))
            + "const failures=resolveOrchestratorPromptInclude(config.agent,%s)\n" % json.dumps(str(config.parent))
            + "console.log(JSON.stringify({failures,prompt:config.agent['gentle-orchestrator'].prompt}))\n"
        )
        result = subprocess.run([self.runtime, "-e", script], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_good_fixture_resolves_to_the_file_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            got = self.resolve(fixture_root(tmp))
        self.assertEqual(got["failures"], [])
        self.assertEqual(got["prompt"].encode("utf-8"), assemble().stdout)

    def test_bad_fixtures_fail_and_leave_no_prompt_text(self):
        for label, (arguments, code) in BAD_FIXTURES.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                got = self.resolve(fixture_root(tmp, **arguments))
                self.assertEqual([f.split(":")[0] for f in got["failures"]], [code])
                self.assertEqual(got["prompt"], "")

    def test_checker_resolves_before_the_content_checks(self):
        call = self.source.index("of resolveOrchestratorPromptInclude(deployed.agent,path.dirname(openCodeConfigPath))) fail(failure)")
        self.assertLess(call, self.source.index("hostToolPromptFailures(orchPrompt)"))
        self.assertLess(call, self.source.index("orchestratorBriefContractFailures(deployedAgents)) fail"))
        self.assertLess(call, self.source.index("promptBudgetFailures(deployedAgents)) fail"))


class V2RuntimePromptTests(unittest.TestCase):
    """The V2 live check: the prompt the runtime resolved is the assembled text."""

    def run_check(self, prompt):
        with tempfile.TemporaryDirectory() as tmp:
            debug = Path(tmp) / "gentle-orchestrator.json"
            if prompt is not None:
                debug.write_text(json.dumps({"name": "gentle-orchestrator", "prompt": prompt}), encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(V2_PROMPT_CHECK), str(debug), str(SOURCE_DIR / "assembled.md")],
                capture_output=True, text=True, timeout=30)

    def test_trimmed_runtime_prompt_passes(self):
        result = self.run_check(orchestrator_prompt().rstrip())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_empty_different_and_unreadable_fail(self):
        for label, prompt, code in (
            ("empty", "", "ORCHESTRATOR_PROMPT_V2_EMPTY"),
            ("include string", INCLUDE, "ORCHESTRATOR_PROMPT_V2_DRIFT"),
            ("no debug file", None, "ORCHESTRATOR_PROMPT_V2_UNREADABLE"),
        ):
            with self.subTest(label):
                result = self.run_check(prompt)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(code, result.stderr)

    def test_section_9_calls_the_check_in_the_v2_branch(self):
        text = (ROOT / "verify" / "59-section-8-9-config-runtime.sh").read_text(encoding="utf-8")
        branch = text[text.index('RUNTIME_CHECK_CONFIG="$RUNTIME_CONFIG_FILE"'):text.index("SECTION_9_RUNTIME_AGENT_CHECKER_NOT_RUN")]
        self.assertIn('"$VERIFY_MODULE_DIR/checkers/check-orchestrator-prompt-v2.py" "$DEBUG_AGENT_DIR/gentle-orchestrator.json"', branch)
        self.assertIn('fail "ORCHESTRATOR_PROMPT_V2_CHECK_FAILED"', branch)


class Q182V2IncludeSweepTests(unittest.TestCase):
    """check-q182-v2.cjs searches the included prompt for retired names."""

    KEEP = object()

    def run_entry(self, content, prompt=KEEP, extra=None):
        runtime = shutil.which("node") or shutil.which("bun")
        if runtime is None:
            self.skipTest("no JavaScript runtime found (node or bun)")
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "opencode.json"
            shutil.copy(CONFIG, config)
            if prompt is not self.KEEP:
                data = json.loads(config.read_text(encoding="utf-8"))
                data["agent"]["gentle-orchestrator"].pop("prompt")
                if prompt is not None:
                    data["agent"]["gentle-orchestrator"]["prompt"] = prompt
                config.write_text(json.dumps(data), encoding="utf-8")
            for name, text in (extra or {}).items():
                other = Path(tmp) / name
                other.parent.mkdir(parents=True, exist_ok=True)
                other.write_text(text, encoding="utf-8")
            if content is not None:
                target = Path(tmp) / TARGET
                target.parent.mkdir(parents=True)
                target.write_text(content, encoding="utf-8")
            return subprocess.run(
                [runtime, str(CHECKERS / "check-q182-v2.cjs"), str(config),
                 str(ROOT / "global-config" / "rate-limit-fallback.json"), str(CHECKERS / "check-runtime-agents.cjs")],
                capture_output=True, text=True, timeout=30)

    def test_retired_name_in_the_included_prompt_fails(self):
        result = self.run_entry("dispatch `pm-odd`\n")
        self.assertIn("RETIRED_AGENT_PRESENT: prompt: pm-odd", result.stderr)

    def test_missing_or_empty_include_is_an_input_error(self):
        for content in (None, "\n"):
            with self.subTest(content=content):
                result = self.run_entry(content)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("Q182_V2_INPUT_INVALID", result.stderr)

    def test_positive_control_the_exact_include_is_swept_and_passes_when_clean(self):
        result = self.run_entry("clean prompt\n", prompt=INCLUDE)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_a_prompt_the_sweep_cannot_read_is_an_input_error(self):
        for label, prompt in (
            ("trailing space", INCLUDE + " "),
            ("leading space", " " + INCLUDE),
            ("different target", "{file:./prompts/other.md}"),
            ("blank", "  \n"),
            ("missing", None),
        ):
            with self.subTest(label):
                result = self.run_entry("dispatch `pm-odd`\n", prompt=prompt, extra={"prompts/other.md": "clean\n"})
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("Q182_V2_INPUT_INVALID", result.stderr)


if __name__ == "__main__":
    unittest.main()
