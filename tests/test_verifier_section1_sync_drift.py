"""Section 51 sync drift is a non-fatal warning, not a verifier failure."""
import json, os, shutil, subprocess, tempfile, unittest
from pathlib import Path

SECTION = Path(__file__).resolve().parent.parent / "verify/51-section-1-gentle-ai.sh"
GENTLE = """#!/usr/bin/env bash
case "$1" in
  --version) echo 'gentle-ai 4.2.0' ;;
  review) echo 'receipt-driven development: on (decided by default)' ;;
  telemetry) echo 'telemetry: ok' ;;
  *) exit 1 ;;
esac
"""
# No node in the isolated worker; bun runs the production -e snippet unchanged.
NODE = '#!/usr/bin/env bash\nexec bun "$@"\n'

class SyncVersionDrift(unittest.TestCase):
    def run_section(self, state):
        d = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        b = d / "bin"; b.mkdir()
        for name, body in (("gentle-ai", GENTLE), ("node", NODE)):
            p = b / name; p.write_text(body); p.chmod(0o755)
        s = d / "skills"
        for name in ("work-unit-commits", "chained-pr"):
            (s / name).mkdir(parents=True); (s / name / "SKILL.md").write_text("# stub\n")
        if state is not None:
            (d / "state.json").write_text(state)
        script = ('FAIL=0\nFAIL_MESSAGES=()\nC_RED=""\nC_RESET=""\n'
                  'command_exists() { command -v "$1" >/dev/null 2>&1; }\n'
                  'fail() { FAIL_MESSAGES+=("$*"); echo "   !! $*"; FAIL=1; }\n'
                  f'WORKSPACE={json.dumps(str(d))}\n'
                  f'GENTLE_STATE_FILE={json.dumps(str(d / "state.json"))}\n'
                  f'SKILLS_DIR={json.dumps(str(s))}\n'
                  f'source {json.dumps(str(SECTION))}\n'
                  'echo "FINAL_FAIL=$FAIL"\necho "FINAL_FAIL_MESSAGES=${FAIL_MESSAGES[*]}"\n')
        env = dict(os.environ)
        env["PATH"] = str(b) + os.pathsep + env.get("PATH", "")
        return subprocess.run(["bash", "-c", script], capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, env=env)

    def test_drift_is_a_nonfatal_warning_without_sync_advice(self):
        state = json.dumps({"last_synced_at": "2026-12-18T00:00:00Z", "installed_binary_version": "4.0.0"})
        out = self.run_section(state).stdout
        self.assertIn("GENTLE_AI_V4_SYNC_VERSION_DRIFT", out)
        self.assertIn("FINAL_FAIL=0", out)
        self.assertNotIn("run gentle-ai sync", out)

    def test_missing_state_still_fails(self):
        out = self.run_section(None).stdout
        self.assertIn("GENTLE_AI_V4_SYNC_STATE_MISSING", out)
        self.assertIn("FINAL_FAIL=1", out)

    def test_invalid_last_synced_at_still_fails(self):
        state = json.dumps({"last_synced_at": "not-a-date", "installed_binary_version": "4.2.0"})
        out = self.run_section(state).stdout
        self.assertIn("GENTLE_AI_V4_SYNC_NOT_CONFIRMED", out)
        self.assertIn("FINAL_FAIL=1", out)

if __name__ == "__main__":
    unittest.main()
