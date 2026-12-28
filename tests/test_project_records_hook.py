import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SET = REPO / "changesets/claude-project-records"
HOOK = SET / "project-records.py"
NOW = datetime.now(timezone.utc)
GOOD_PAGE = ("# Demo\n\nGoal: x\nRepository: `~/demo`\nTodoist project: Demo\n\n## Status\n\n## Next\n\n"
             "## Decisions\n\n## Ideas\n")


def tool(name, minutes_ago, cwd, **given):
    when = (NOW - timedelta(minutes=minutes_ago)).isoformat().replace("+00:00", "Z")
    return {"type": "assistant", "timestamp": when, "cwd": str(cwd),
            "message": {"content": [{"type": "tool_use", "name": name, "input": given}]}}


class HookCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="project-records-", dir=Path.home() / ".cache")
        self.addCleanup(tmp.cleanup)  # not under /tmp: the hook ignores commits there
        self.home = Path(tmp.name)
        self.pages = self.home / "second-brain/1_projects"
        self.pages.mkdir(parents=True)
        self.repo = self.home / "demo"
        self.repo.mkdir()
        self.transcript = self.home / "t.jsonl"

    def run_hook(self, mode, payload):
        env = dict(os.environ, HOME=str(self.home))
        done = subprocess.run([sys.executable, "-I", str(HOOK), mode], input=json.dumps(payload), text=True,
                              capture_output=True, env=env, timeout=20)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.stderr = done.stderr
        return json.loads(done.stdout) if done.stdout.strip() else None

    def git(self, *args, cwd=None):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], check=True,
                       cwd=cwd or self.repo, capture_output=True)

    def bash(self, minutes_ago, command, cwd=None):
        return tool("Bash", minutes_ago, cwd or self.repo, command=command)

    def stop(self, rows, **extra):
        self.transcript.write_text("".join(json.dumps(r) + "\n" for r in rows))
        out = self.run_hook("stop", {"session_id": "s1", "transcript_path": str(self.transcript), **extra})
        self.assertEqual(self.stderr, "")
        return out


class Stop(HookCase):
    def test_commit_without_records_blocks_one_time(self):
        rows = [self.bash(5, "git add a && git commit -m x")]
        out = self.stop(rows)
        self.assertEqual(out["decision"], "block")
        self.assertIn("1 commit(s) after the last update of the project page", out["reason"])
        self.assertIn("1 commit(s) after the last look at Todoist", out["reason"])
        self.assertIsNone(self.stop(rows))

    def test_new_commit_asks_again_only_after_the_quiet_time(self):
        rows = [self.bash(90, "git commit -m x")]
        self.assertIsNotNone(self.stop(rows))
        rows.append(self.bash(1, "git commit -m y"))
        self.assertIsNone(self.stop(rows))
        mark = self.home / ".local/state/project-records/s1.json"
        saved = json.loads(mark.read_text())
        saved["asked"] = (NOW - timedelta(minutes=61)).isoformat()
        mark.write_text(json.dumps(saved))
        self.assertIn("1 commit(s)", self.stop(rows)["reason"])

    def test_records_after_or_just_before_the_commit_are_enough(self):
        page = str(self.pages / "demo.md")
        for page_time, todo_time in ((1, 1), (12, 12)):
            rows = sorted([self.bash(5, "git commit -m x"), tool("Edit", page_time, self.repo, file_path=page),
                           self.bash(todo_time, "td task list --project Demo")], key=lambda r: r["timestamp"])
            self.assertIsNone(self.stop(rows))

    def test_old_records_and_one_missing_record_are_reported(self):
        page = str(self.pages / "demo.md")
        rows = [tool("Edit", 40, self.repo, file_path=page), self.bash(5, "git commit -m x"),
                self.bash(1, "cd ~ ; td task complete id:1")]
        reason = self.stop(rows)["reason"]
        self.assertIn("project page", reason.split("Obey")[0])
        self.assertNotIn("Todoist", reason.split("Obey")[0])

    def test_page_written_by_a_shell_command_counts_and_a_read_does_not(self):
        base = [self.bash(5, "git commit -m x"), self.bash(4, "td task list")]
        write = self.bash(3, "python3 - <<'E'\np='1_projects/demo.md'\nopen(p,'w').write(s)\nE")
        read = self.bash(3, "cat ~/second-brain/1_projects/demo.md 2>/dev/null")
        self.assertIsNone(self.stop(base + [write]))
        self.assertIsNotNone(self.stop(base + [read]))
        (self.home / ".local/state/project-records/s1.json").unlink()
        copy = self.bash(3, "cat ~/second-brain/1_projects/demo.md > /tmp/out.txt")
        self.assertIsNotNone(self.stop(base + [copy]))
        append = self.bash(3, "echo x >> ~/second-brain/1_projects/demo.md")
        (self.home / ".local/state/project-records/s1.json").unlink()
        self.assertIsNone(self.stop(base + [append]))

    def test_which_commits_count(self):
        orca = self.home / "orca"
        for command, cwd, counts in (
                ("git -C ~/orca commit -am state", self.repo, False),
                ("git commit -am state", orca, False),
                ("cd /tmp/x && git commit -m t", self.repo, False),
                ("git commit --dry-run", self.repo, False),
                ("git log --grep commit", self.repo, False),
                ("grep -rn \"git commit\" scripts", self.repo, False),
                ("git commit-tree abc -m x", self.repo, False),
                ("(cd ~/orca && git commit -am state)", self.repo, False),
                ("(cd ~/orca/workspaces/a/b && git commit -m x)", orca, True),
                ("  cd /tmp/x\n  git commit -m t", self.repo, False),
                ("if true; then git commit -m x; fi", self.repo, True),
                ("GIT_EDITOR=true git commit -m x", self.repo, True),
                ("git -C ~/orca/workspaces/a/b commit -m x", self.repo, True),
                ("T=~/orca/workspaces/a/b\ngit -C $T commit -m x", orca, True),
                ("T=~/orca; git -C \"$T\" commit -m x", self.repo, False),
                ("git -C \"$UNKNOWN\" commit -m x", orca, True),
                ("git -c user.name=x -C ~/demo commit -m x", orca, True)):
            with self.subTest(command=command):
                for mark in (self.home / ".local/state/project-records").glob("*"):
                    mark.unlink()
                self.assertEqual(self.stop([self.bash(5, command, cwd)]) is not None, counts)

    def test_quiet_for_continued_stops_subagents_and_damaged_input(self):
        rows = [self.bash(5, "git commit -m x")]
        self.assertIsNone(self.stop(rows, stop_hook_active=True))
        self.assertIsNone(self.stop(rows, agent_id="a1"))
        self.assertIsNone(self.run_hook("stop", {"session_id": "s1", "transcript_path": "/nonexistent"}))
        self.assertIn("FileNotFoundError", self.stderr)
        self.transcript.write_text('{"tool_use" broken\n["tool_use"]\n{"a": "\\"tool_use\\""}\n')
        self.assertIsNone(self.run_hook("stop", {"session_id": "s1", "transcript_path": str(self.transcript)}))
        self.assertEqual(self.stderr, "")

    def test_the_mark_of_an_old_session_is_removed(self):
        state = self.home / ".local/state/project-records"
        state.mkdir(parents=True)
        for name, days in (("old", 31), ("new", 2)):
            (state / f"{name}.json").write_text("{}")
            stamp = (NOW - timedelta(days=days)).timestamp()
            os.utime(state / f"{name}.json", (stamp, stamp))
        self.stop([self.bash(5, "git commit -m x")])
        self.assertEqual({p.name for p in state.iterdir()}, {"new.json", "s1.json"})


class SessionStart(HookCase):
    def start(self, cwd=None):
        out = self.run_hook("session-start", {"cwd": str(cwd or self.repo)})
        self.assertEqual(self.stderr, "")
        return out and out["hookSpecificOutput"]["additionalContext"]

    def commit(self):
        self.git("init", "-q")
        self.git("commit", "-q", "--allow-empty", "-m", "x")

    def test_good_page_gives_only_the_short_line(self):
        self.commit()
        (self.pages / "demo.md").write_text(GOOD_PAGE)
        stamp = NOW.timestamp() + 60
        os.utime(self.pages / "demo.md", (stamp, stamp))
        text = self.start()
        self.assertIn("1_projects/demo.md", text)
        for note in ("does not have", "names no Todoist", "commit(s)"):
            self.assertNotIn(note, text)

    def test_missing_parts_and_newer_commits_are_named(self):
        self.commit()
        page = self.pages / "demo.md"
        page.write_text("# Demo\nRepository: `~/demo`.\n\n## Ideas\n")
        os.utime(page, (NOW.timestamp() - 86400,) * 2)
        text = self.start()
        self.assertIn("does not have: ## Status, ## Next, ## Decisions.", text)
        self.assertIn("names no Todoist project", text)
        self.assertIn("1 commit(s) after the last page change", text)

    def test_worktree_and_subfolder_find_the_page(self):
        self.commit()
        (self.pages / "demo.md").write_text(GOOD_PAGE)
        tree = self.home / "trees/feature"
        self.git("worktree", "add", "-q", str(tree))
        (self.repo / "src").mkdir()
        for cwd in (tree, self.repo / "src"):
            self.assertIn("1_projects/demo.md", self.start(cwd))

    def test_folder_without_git_is_found_by_path_and_else_silent(self):
        notes = self.home / "notes"
        notes.mkdir()
        self.assertIsNone(self.start(notes))
        self.assertIsNone(self.start(self.home))
        (self.pages / "demo.md").write_text(GOOD_PAGE.replace("`~/demo`", "`~/demo` and `~/notes`"))
        self.assertIn("1_projects/demo.md", self.start(notes))

    def test_bold_or_listed_lines_are_read(self):
        self.commit()
        for form in ("**Repository:** `~/demo`\n**Todoist project:** Demo", "- Repository: `~/demo`\n- Todoist: Demo"):
            (self.pages / "demo.md").write_text("# Demo\n" + form + "\n")
            self.assertIn("1_projects/demo.md", self.start())
            self.assertNotIn("names no Todoist", self.start())
        (self.pages / "demo.md").write_text("# Demo\n**Repository:** `~/demo`\n**Todoist project:**\n")
        self.assertIn("names no Todoist", self.start())

    def test_state_notes_repository_is_silent(self):
        orca = self.home / "orca"
        orca.mkdir()
        self.git("init", "-q", cwd=orca)
        self.assertIsNone(self.start(orca))

    def test_repository_without_a_page_is_told_the_rule(self):
        self.commit()
        self.assertIn("no page in ~/second-brain/1_projects/ lists this repository", self.start())


class ChangeSet(unittest.TestCase):
    def test_apply_and_revert_on_a_copy_of_the_settings_shape(self):
        ops = json.loads((SET / "changeset.json").read_text())["ops"]
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".claude/rules").mkdir(parents=True)
            (home / ".claude/hooks").mkdir()
            hooks = {}
            for op in ops:
                if op["op"] == "json_set":
                    _, _, event, index, _ = op["path"].split("/")
                    hooks[event] = [{"hooks": []} for _ in range(int(index))] + [{"hooks": op["expect_before"]}]
                elif op["op"] == "file_remove":
                    old = (SET / "before" / Path(op["file"]).name).read_bytes()
                    self.assertEqual(hashlib.sha256(old).hexdigest(), op["expect_sha256"])
                    (home / op["file"][2:]).write_bytes(old)
            settings = home / ".claude/settings.json"
            settings.write_text(json.dumps({"hooks": hooks}, indent=2))
            before = {p: p.read_bytes() for p in home.rglob("*") if p.is_file()}

            def run(*args):
                done = subprocess.run([sys.executable, str(REPO / "scripts/changeset.py"), *args, "--journal-root",
                                       str(home / "journal"), "--allow-root", str(home / ".claude")],
                                      env=dict(os.environ, HOME=tmp), capture_output=True, text=True, timeout=60)
                self.assertEqual(done.returncode, 0, done.stdout)
                return json.loads(done.stdout)

            report = run("apply", "--set", str(SET))
            live = json.loads(settings.read_text())["hooks"]
            for event, mode in (("SessionStart", "session-start"), ("Stop", "stop")):
                commands = [h["command"] for g in live[event] for h in g["hooks"]]
                self.assertEqual(sum(c.endswith(f'project-records.py" {mode}') for c in commands), 1)
            self.assertFalse((home / ".claude/rules/todoist.md").exists())
            self.assertEqual((home / ".claude/hooks/project-records.py").read_bytes(), HOOK.read_bytes())
            run("revert", "--journal", report["journal"])
            for path, data in before.items():
                self.assertEqual(path.read_bytes(), data)


if __name__ == "__main__":
    unittest.main()
