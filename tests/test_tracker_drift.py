import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "tracker_drift.py"
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]


def run(todo_body, subjects, *extra, repo=None, done_body=None):
    """Build a temp git repo (branch main) with `subjects` as commits, run the tool."""
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "r").mkdir()
        subprocess.run(["git", "-C", str(d / "r"), "init", "-q", "-b", "main"], check=True)
        for s in subjects:
            subprocess.run([*GIT, "-C", str(d / "r"), "commit", "-q", "--allow-empty", "-m", s], check=True)
        (d / "TODO.md").write_text(todo_body)
        if done_body is not None:
            (d / "TODO-DONE.md").write_text(done_body)
        p = subprocess.run([sys.executable, str(SCRIPT), "--todo", str(d / "TODO.md"), "--repo",
                            repo or f"{d / 'r'}:main", "--since", "2000-01-01", *extra],
                           capture_output=True, text=True)
        return p.returncode, p.stdout, p.stderr


def todo(*items):
    return "".join(f"### {i}. Title\n" + (f"- **Status:** {s}\n" if s else "- **Source:** x\n") for i, s in items)


class TrackerDrift(unittest.TestCase):
    def test_stale_and_done_control(self):
        rc, out, _ = run(todo(("Q7", "PLANNED.")), ["feat: thing (Q7)"])
        self.assertEqual(rc, 1)
        self.assertRegex(out, r"STALE Q7 status=PLANNED merged=r@[0-9a-f]+ feat: thing \(Q7\)")
        self.assertEqual(run(todo(("Q7", "**DONE** (2026)")), ["feat: thing (Q7)"])[0], 0)

    def test_missing(self):
        rc, out, _ = run(todo(("Q7", "DONE")), ["feat: x (Q8)"])
        self.assertEqual(rc, 1)
        self.assertRegex(out, r"MISSING Q8 merged=r@")

    def test_done_file_items_are_known(self):
        # Closed items live in the sibling TODO-DONE.md; they must not read as MISSING.
        self.assertEqual(run(todo(("Q7", "PLANNED")), ["feat: x (Q8)"], done_body=todo(("Q8", "DONE")))[0], 0)
        # Positive control: the same commit without the done file is MISSING.
        rc, out, _ = run(todo(("Q7", "PLANNED")), ["feat: x (Q8)"])
        self.assertEqual((rc, "MISSING Q8" in out), (1, True))
        # The open queue wins when an id appears in both files.
        rc, out, _ = run(todo(("Q8", "PLANNED")), ["feat: x (Q8)"], done_body=todo(("Q8", "DONE")))
        self.assertEqual((rc, "STALE Q8" in out), (1, True))

    def test_docs_commits_skipped(self):
        self.assertEqual(run(todo(("Q7", "PLANNED")), ["docs(todo): Q7"])[0], 0)
        self.assertEqual(run(todo(("Q7", "PLANNED")), ["chore(todo): Q7"])[0], 1)

    def test_lettered_falls_back_to_base(self):
        rc, out, _ = run(todo(("Q9", "PLANNED")), ["fix: x (Q9a)"])
        self.assertEqual((rc, "STALE Q9a status=PLANNED" in out), (1, True))
        self.assertEqual(run(todo(("Q9a", "DONE"), ("Q9", "PLANNED")), ["fix: x (Q9a)"])[0], 0)

    def test_merge_and_routed_subjects(self):
        _, out, _ = run(todo(("Q12", "QUEUED"), ("Q13", "OPEN")),
                        ["Merge branch 'feat/q12-x'", "feat: y ROUTED: z@q13"])
        self.assertIn("STALE Q12", out)
        self.assertIn("STALE Q13", out)

    def test_ignore(self):
        self.assertEqual(run(todo(("Q7", "PLANNED")), ["feat: thing (Q7)"], "--ignore", "Q7")[0], 0)
        self.assertEqual(run(todo(("Q9a", "PLANNED")), ["fix: x (Q9a)"], "--ignore", "Q9a")[0], 0)
        self.assertEqual(run(todo(("Q9a", "PLANNED")), ["fix: x (Q9a)"])[0], 1)

    def test_no_status_not_flagged(self):
        self.assertEqual(run(todo(("Q7", None)), ["feat: thing (Q7)"])[0], 0)

    def test_bad_repo_exits_2(self):
        rc, _, err = run(todo(("Q7", "PLANNED")), [], repo="/nonexistent/path:main")
        self.assertEqual(rc, 2)
        self.assertTrue(err)


if __name__ == "__main__":
    unittest.main()
