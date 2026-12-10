"""Queue Q126: section 9c checks the V2 nono profile still grants the worktree .codegraph path."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CHECKER = REPO / "verify" / "checkers" / "v2-codegraph-grant-check.py"
SECTION = REPO / "verify" / "60-section-9a-9b-secure-service.sh"
ENV = REPO / "verify" / "10-env.sh"
GRANT = "$HOME/ai-workspace/worktrees/*/*/.codegraph"


def profile(text):
    d = tempfile.mkdtemp()
    p = Path(d) / "profile.json"
    if text is not None:
        p.write_text(text if isinstance(text, str) else json.dumps(text))
    return str(p)


def check(path):
    r = subprocess.run([sys.executable, "-B", str(CHECKER), path], capture_output=True, text=True)
    return r.returncode, r.stdout.strip(), r.stderr


class Checker(unittest.TestCase):
    def test_grant_present_is_clean(self):  # positive control
        code, out, err = check(profile({"filesystem": {"allow": ["/x", GRANT]}}))
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.startswith("clean\t"), out)

    def test_each_defect_is_an_error(self):
        cases = {
            "dropped": {"filesystem": {"allow": ["/x"]}},
            "wrong key": {"filesystem": {"allow": ["/x"], "read": [GRANT]}},
            "no filesystem": {"other": 1},
            "allow not list": {"filesystem": {"allow": GRANT}},
            "root not dict": [GRANT],
            "invalid json": "{nope",
            "NaN": '{"filesystem": {"allow": ["%s"]}, "x": NaN}' % GRANT,
            "Infinity": '{"filesystem": {"allow": ["%s"]}, "x": Infinity}' % GRANT,
            "missing file": None,
        }
        for name, content in cases.items():
            with self.subTest(name):
                code, out, err = check(profile(content))
                self.assertEqual(code, 1, out)
                self.assertTrue(out.startswith("error\t"), out)
                self.assertEqual(err, "")


def run_env(override):
    env = {k: v for k, v in os.environ.items() if k != "WORKFLOW_VERIFY_V2_NONO_PROFILE"}
    env["HOME"] = "/tmp/q126-home"
    if override:
        env["WORKFLOW_VERIFY_V2_NONO_PROFILE"] = override
    r = subprocess.run(["bash", "-c", f'cd "{REPO}"; source "{ENV}"; printf %s "$V2_NONO_PROFILE"'],
                       capture_output=True, text=True, env=env)
    return r.stdout.splitlines()[-1] if r.stdout else "", r.stderr


class EnvInit(unittest.TestCase):
    def test_real_env_module_default_and_override(self):
        out, _ = run_env(None)
        self.assertEqual(out, "/tmp/q126-home/.config/nono/profiles/opencode-v2-secure.json")
        out, _ = run_env("/some/where.json")
        self.assertEqual(out, "/some/where.json")


def run_9c(major, path):
    text = SECTION.read_text()
    block = text[text.index("# --- 9c."):]
    # The profile path reaches 9c only through the real 10-env.sh override.
    script = (f'cd "{REPO}"; source "{ENV}"; FAIL=0; FAIL_MESSAGES=(); fail() {{ FAIL=1; echo "FAILMSG $*"; }}; '
              f'TMP_DIR="{tempfile.mkdtemp()}"; VERIFY_MODULE_DIR="{REPO}/verify"; OC_MAJOR={major}\n' + block + '\necho "FAIL=$FAIL"')
    env = {**os.environ, "WORKFLOW_VERIFY_V2_NONO_PROFILE": str(path)}
    r = subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env)
    return r.stdout, r.stderr


class Wiring(unittest.TestCase):
    def test_syntax(self):
        self.assertEqual(subprocess.run(["bash", "-n", str(SECTION)]).returncode, 0)

    def test_v2_clean_and_failing(self):
        out, err = run_9c(2, profile({"filesystem": {"allow": [GRANT]}}))
        self.assertIn("FAIL=0", out)
        self.assertNotIn("FAILMSG", out)
        self.assertEqual(err, "")
        out, err = run_9c(2, profile({"filesystem": {"allow": []}}))
        self.assertIn("FAIL=1", out)
        self.assertIn("V2_CODEGRAPH_WORKTREE_GRANT_MISSING", out)
        self.assertEqual(err, "")

    def test_v1_runs_no_check(self):
        out, _ = run_9c(1, profile({"filesystem": {"allow": []}}))
        self.assertIn("FAIL=0", out)
        self.assertNotIn("FAILMSG", out)


if __name__ == "__main__":
    unittest.main()
