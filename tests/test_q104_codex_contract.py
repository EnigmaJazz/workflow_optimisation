"""Q104: every Codex dispatch carries roles/tier-4.md, and no Codex session is re-prompted by terminal."""

import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECEIPT = '{"ok":true,"result":{"dispatch":{"dispatchId":"ctx_abc"}}}'


class CodexContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.path.expanduser("~"))
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        # A private copy of the scripts and roles, so a test can remove or empty roles/tier-4.md.
        self.tree = root / "tree"
        (self.tree / "scripts").mkdir(parents=True)
        shutil.copytree(ROOT / "roles", self.tree / "roles")
        for name in ("dispatch-worker.sh", "codegraph-ensure.sh", "release-settled-workers.py"):
            shutil.copy(ROOT / "scripts" / name, self.tree / "scripts" / name)
        self.script = self.tree / "scripts" / "dispatch-worker.sh"
        self.bin = root / "bin"
        self.bin.mkdir()
        self.log = root / "orca.json"
        fake = self.bin / "orca"
        fake.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, sys\n"
            "a = sys.argv[1:]\n"
            f"open({str(self.log)!r}, 'a').write(json.dumps(a) + '\\n')\n"
            "if a[:2] == ['terminal', 'list']:\n"
            "    print(os.environ.get('FAKE_TERMINAL_LIST', '')); sys.exit(int(os.environ.get('FAKE_TERMINAL_RC', '0')))\n"
            "if a[:2] == ['orchestration', 'worker-list']:\n"
            "    print(os.environ.get('FAKE_WORKER_LIST', '')); sys.exit(0)\n"
            "if a[:2] == ['orchestration', 'worker-start']:\n"
            f"    print({RECEIPT!r})\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        gentle = self.bin / "gentle-ai"
        gentle.write_text('#!/usr/bin/env bash\nmkdir -p "${@: -1}/.codegraph"\n')
        gentle.chmod(gentle.stat().st_mode | stat.S_IXUSR)
        self.repo = root / "repo"
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        (self.repo / ".codegraph").mkdir()
        self.tier4 = (ROOT / "roles" / "tier-4.md").read_text().rstrip("\n")

    def dispatch(self, *args, **env):
        e = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}",
             "WORKFLOW_DISPATCH_DRAFT_LOG": str(Path(self.tmp.name) / "dispatch-log.tsv"), **env}
        return subprocess.run([str(self.script), str(self.repo), *args], env=e, capture_output=True, text=True)

    def calls(self, *verb):
        rows = [json.loads(x) for x in self.log.read_text().splitlines()] if self.log.exists() else []
        return [r for r in rows if not verb or r[: len(verb)] == list(verb)]

    def terminals(self, handle, identity):
        return json.dumps({"ok": True, "result": {"terminals": [{"handle": handle, "agentIdentity": identity}]}})

    def test_inline_spec_is_prefixed_with_tier4_and_keeps_the_task(self):
        done = self.dispatch("--agent", "codex", "--spec", "REVIEW S1", "--run", "run_x")
        self.assertEqual(done.returncode, 0, done.stderr)
        start = self.calls("orchestration", "worker-start")[-1]
        self.assertEqual(start[start.index("--spec") + 1], self.tier4 + "\n\n## Task\nREVIEW S1")
        spec = start[start.index("--spec") + 1]
        for marker in ("# Tier 4: Codex", "## Command policy (Codex)", "Run without approval", "Always asks for approval"):
            self.assertIn(marker, spec)
        self.assertEqual(start[-3:], ["--run", "run_x", "--json"])
        self.assertNotIn("codex-commands", spec)

    def test_flag_value_spelled_spec_is_not_rewritten(self):
        done = self.dispatch("--agent", "codex", "--task-title", "--spec", "--spec", "BRIEF")
        self.assertEqual(done.returncode, 0, done.stderr)
        start = self.calls("orchestration", "worker-start")[-1]
        i = start.index("--task-title")
        self.assertEqual(start[i + 1], "--spec")  # the title value is kept verbatim
        self.assertEqual(start[i + 2], "--spec")
        self.assertEqual(start[i + 3], self.tier4 + "\n\n## Task\nBRIEF")
        self.assertEqual(sum(self.tier4 in a for a in start), 1)  # prefixed once

    def test_refusals_run_no_orca_command(self):
        spec_file = Path(self.tmp.name) / "brief.md"
        spec_file.write_text("BRIEF")
        for name, args in (
            ("no spec", ("--agent", "codex", "--run", "run_x")),
            ("spec file", ("--agent", "codex", "--spec-file", str(spec_file), "--run", "run_x")),
            ("spec and spec file", ("--agent", "codex", "--spec", "X", "--spec-file", str(spec_file))),
            ("repeated spec", ("--agent", "codex", "--spec", "X", "--spec", "Y")),
            ("title only spelled spec", ("--agent", "codex", "--task-title", "--spec")),
        ):
            with self.subTest(name):
                self.log.unlink(missing_ok=True)
                done = self.dispatch(*args)
                self.assertEqual(done.returncode, 2, done.stderr)
                self.assertEqual(self.calls(), [])
        # Positive control: the probe does see a worker-start when the dispatch is valid.
        self.log.unlink(missing_ok=True)
        self.assertEqual(self.dispatch("--agent", "codex", "--spec", "X").returncode, 0)
        self.assertEqual(len(self.calls("orchestration", "worker-start")), 1)

    def test_missing_or_empty_tier4_fails_closed(self):
        path = self.tree / "roles" / "tier-4.md"
        for name, setup in (("empty", lambda: path.write_text("")), ("missing", path.unlink),
                            ("whitespace only", lambda: path.write_text("\n\n  \n")),
                            ("no contract heading", lambda: path.write_text("some other text\n"))):
            with self.subTest(name):
                self.log.unlink(missing_ok=True)
                setup()
                done = self.dispatch("--agent", "codex", "--spec", "X")
                self.assertEqual(done.returncode, 2, done.stderr)
                self.assertIn("tier-4.md", done.stderr)
                self.assertEqual(self.calls(), [])
        # Positive control: other agents do not need the contract.
        done = self.dispatch("--agent", "opencode2", "--spec", "X", "--routine", "t")
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_other_agent_spec_is_untouched(self):
        self.dispatch("--agent", "opencode2", "--spec", "IMPLEMENT", "--routine", "t")
        start = self.calls("orchestration", "worker-start")[-1]
        self.assertEqual(start[start.index("--spec") + 1], "IMPLEMENT")

    def test_flag_values_spelled_terminal_or_agent_are_not_flags(self):
        # A title spelled --terminal must not make this a terminal dispatch, nor --agent change the agent.
        done = self.dispatch("--agent", "codex", "--task-title", "--terminal", "--spec", "X",
                             FAKE_TERMINAL_LIST=self.terminals("term_c", "codex"))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.calls("terminal"), [])
        self.log.unlink(missing_ok=True)
        done = self.dispatch("--task-title", "--agent", "--agent", "codex", "--spec", "X")
        self.assertEqual(done.returncode, 0, done.stderr)
        start = self.calls("orchestration", "worker-start")[-1]
        self.assertEqual(start[start.index("--spec") + 1], self.tier4 + "\n\n## Task\nX")
        # Positive control: a real --terminal after such a value is still seen and refused (codex).
        self.log.unlink(missing_ok=True)
        done = self.dispatch("--task-title", "--terminal", "--terminal", "term_c", "--spec", "X", "--routine", "t",
                             FAKE_TERMINAL_LIST=self.terminals("term_c", "codex"))
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertEqual(self.calls("orchestration", "worker-start"), [])

    def test_terminal_route_refuses_codex_and_unknown_lookups(self):
        refused = (
            ("codex terminal", ("--terminal", "term_c", "--spec", "X"), {"FAKE_TERMINAL_LIST": self.terminals("term_c", "codex")}),
            ("agent codex with terminal", ("--agent", "codex", "--terminal", "term_c", "--spec", "X"),
             {"FAKE_TERMINAL_LIST": self.terminals("term_c", "opencode2")}),
            ("lookup fails", ("--terminal", "term_c", "--spec", "X"),
             {"FAKE_TERMINAL_LIST": "", "FAKE_TERMINAL_RC": "1"}),
            ("lookup does not parse", ("--terminal", "term_c", "--spec", "X"), {"FAKE_TERMINAL_LIST": "not json"}),
            ("handle not found", ("--terminal", "term_c", "--spec", "X"),
             {"FAKE_TERMINAL_LIST": self.terminals("term_other", "opencode2")}),
            ("identity null", ("--terminal", "term_c", "--spec", "X"), {"FAKE_TERMINAL_LIST": self.terminals("term_c", None)}),
            ("identity missing", ("--terminal", "term_c", "--spec", "X"),
             {"FAKE_TERMINAL_LIST": json.dumps({"ok": True, "result": {"terminals": [{"handle": "term_c"}]}})}),
            ("lookup not ok", ("--terminal", "term_c", "--spec", "X"),
             {"FAKE_TERMINAL_LIST": json.dumps({"ok": False, "result": {"terminals": []}})}),
        )
        for name, args, env in refused:
            with self.subTest(name):
                self.log.unlink(missing_ok=True)
                done = self.dispatch(*args, "--routine", "t", **env)
                self.assertEqual(done.returncode, 2, done.stderr)
                self.assertEqual(self.calls("orchestration", "worker-start"), [])
        # Positive control: an OpenCode 2 terminal still starts.
        self.log.unlink(missing_ok=True)
        done = self.dispatch("--terminal", "term_c", "--spec", "X", "--routine", "t",
                             FAKE_TERMINAL_LIST=self.terminals("term_c", "opencode2"))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(len(self.calls("orchestration", "worker-start")), 1)


if __name__ == "__main__":
    unittest.main()
