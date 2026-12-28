#!/usr/bin/env python3
"""Reminders for the project records: second-brain page and Todoist (owner, 2026-12-28).

Rule text: ~/.claude/rules/second-brain-projects.md. Modes (argv[1]):
  session-start  name the page of this project, and say what is missing or old
  stop           if this session made commits after its last page update or Todoist look, ask one time for the records

The stop mode reads only the transcript of this session. A commit is reported one time, and reports are at least
QUIET apart. The hook never changes a record, and any error leaves the session alone.
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOME = Path(os.environ.get("HOME") or Path.home())
PAGES = HOME / "second-brain/1_projects"
STATE = HOME / ".local/state/project-records"
RULE = "~/.claude/rules/second-brain-projects.md"
GRACE = timedelta(minutes=10)  # records written just before the commit of the same work count
QUIET = timedelta(minutes=60)
KEEP = timedelta(days=30)

START = r"(?:^|[;&|\n({]|\b(?:then|do|else)\s)\s*"  # a command position, not text inside an argument
COMMIT = re.compile(START + r"(?:\w+=[^\s;&|]*\s+)*git\b(?P<opts>(?:\s+-[cC]\s*(?:\"[^\"]*\"|'[^']*'|\S+))*)\s+commit(?![\w-])"
                    r"(?![^\n;|&]*--dry-run)")
CD = re.compile(START + r"cd\s+(\"[^\"]*\"|'[^']*'|[^\s;&|)]+)")
PAGE_WRITE = re.compile(r"\bwrite(?:_text)?\(|\bsed\s+-i|(?:>|\btee\b)[^\n;|&<>]*1_projects/|\bfact\.py\s+commit\b")
TODOIST = re.compile(r"(?:^|[\s;&|(])td\s+(?:task|project|add|today|section)\b")
IGNORED = (HOME / "orca", Path("/tmp"))  # Tier 2 state notes and scratch repositories


def git(path, *args):
    try:
        done = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def repository(path):
    """The shared git folder, so that a worktree and its main checkout are the same repository."""
    return git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")


def expand(text):
    text = text.strip("\"'")
    for prefix in ("~", "$HOME", "${HOME}"):
        if text == prefix or text.startswith(prefix + "/"):
            return str(HOME) + text[len(prefix):]
    return text


# --- session start -------------------------------------------------------------------------------------------------

def page_paths(text):
    line = next((l for l in text.splitlines() if re.match(r"[\s*-]*repository", l, re.I)), "")
    return [Path(expand(p)) for p in re.findall(r"`([^`]+)`", line)]


def find_page(cwd):
    here, repo = Path(cwd), repository(cwd)
    folder_match = None
    for page in sorted(PAGES.glob("*.md")):
        for path in page_paths(page.read_text(errors="replace")):
            if repo and path.is_dir() and repository(path) == repo:
                return page
            if path != HOME and (here == path or path in here.parents):
                folder_match = folder_match or page
    return folder_match


def start_text(cwd):
    if not PAGES.is_dir():
        return None
    page = find_page(cwd)
    if page is None:
        if repository(cwd) is None or Path(cwd) == HOME or ignored(Path(cwd)):
            return None
        return (f"Project records: no page in ~/second-brain/1_projects/ lists this repository. If this is a development "
                f"project of the owner, obey {RULE} before the first commit: look for a page with the same subject and "
                "correct its `Repository:` line, or make the page and the Todoist project. If it is not, ignore this.")
    text = page.read_text(errors="replace")
    changed = datetime.fromtimestamp(page.stat().st_mtime, timezone.utc)
    notes = []
    missing = [h for h in ("## Status", "## Next", "## Decisions", "## Ideas") if h not in text.splitlines()]
    if missing:
        notes.append("The page does not have: " + ", ".join(missing) + ".")
    if not re.search(r"^[\s*-]*todoist[^:\n]*:[\s*]*[^\s*]", text, re.I | re.M):
        notes.append("The page names no Todoist project. Look for it, or make it.")
    count = git(cwd, "rev-list", "--count", f"--since={changed.isoformat()}", "HEAD")
    if count and count != "0":
        notes.append(f"This repository has {count} commit(s) after the last page change. Check that the page is correct.")
    return " ".join([f"Project records: the page of this project is ~/second-brain/1_projects/{page.name} (changed "
                     f"{changed.astimezone():%d/%m/%Y}). Read it when you start work. Before the final report of work "
                     f"that made a commit or changed the status, update it and look at Todoist ({RULE}).", *notes])


# --- stop ----------------------------------------------------------------------------------------------------------

def commit_folder(command, match, cwd):
    """The folder of one commit, or None if it depends on a variable that the command does not set."""
    folder = Path(cwd)
    values = dict(re.findall(r"(?:^|[;&\s])([A-Za-z_]\w*)=([^\s;&|]+)", command[:match.start()]))
    moves = [m.group(1) for m in CD.finditer(command, 0, match.start())]
    options = re.findall(r"-C\s*(\"[^\"]*\"|'[^']*'|\S+)", match.group("opts"))
    for step in moves + options:
        step = re.sub(r"\$\{?(\w+)\}?", lambda m: values.get(m.group(1), m.group(0)), expand(step))
        step = expand(step)
        if "$" in step:
            return None
        folder = folder / step
    return Path(os.path.normpath(folder))


def ignored(folder):
    if folder is None:
        return False
    if folder == IGNORED[0] / "workspaces" or IGNORED[0] / "workspaces" in folder.parents:
        return False
    return any(folder == p or p in folder.parents for p in IGNORED)


def events(transcript):
    """Yield (time, kind) for each commit, page update and Todoist look of this session."""
    with open(transcript, errors="replace") as lines:
        for line in lines:
            if '"tool_use"' not in line:
                continue
            try:
                row = json.loads(line)
                when = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
                blocks = row["message"]["content"]
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
            if row.get("type") != "assistant" or not isinstance(blocks, list):
                continue
            for block in blocks:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                given = block.get("input") or {}
                if block.get("name") in ("Edit", "Write", "MultiEdit"):
                    if str(given.get("file_path", "")).startswith(str(PAGES) + "/"):
                        yield when, "page"
                elif block.get("name") == "Bash":
                    command = str(given.get("command", ""))
                    if "1_projects/" in command and PAGE_WRITE.search(command):
                        yield when, "page"
                    if TODOIST.search(command):
                        yield when, "todoist"
                    if any(not ignored(commit_folder(command, m, row.get("cwd") or "/"))
                           for m in COMMIT.finditer(command)):
                        yield when, "commit"


def unrecorded(found, reported=None):
    """The new commits, and for each record the commits that came after its last update."""
    last, commits = {}, []
    for when, kind in found:
        if kind != "commit":
            last[kind] = when
        elif reported is None or when > reported:
            commits.append(when)
    return commits, {kind: [c for c in commits if kind not in last or c > last[kind] + GRACE]
                     for kind in ("page", "todoist")}


def stop_text(payload, now):
    if payload.get("stop_hook_active") or payload.get("agent_id") or not PAGES.is_dir():
        return None
    session = re.sub(r"[^\w-]", "", str(payload.get("session_id") or ""))
    if not session:
        return None
    mark = STATE / f"{session}.json"
    try:
        saved = json.loads(mark.read_text())
        reported, asked = (datetime.fromisoformat(saved[k]) for k in ("reported", "asked"))
    except (OSError, ValueError, KeyError, TypeError):
        reported = asked = None
    if asked and now - asked < QUIET:
        return None
    commits, late = unrecorded(events(payload["transcript_path"]), reported)
    if not any(late.values()):
        return None
    STATE.mkdir(parents=True, exist_ok=True)
    for old in STATE.glob("*.json"):
        try:
            if now.timestamp() - old.stat().st_mtime > KEEP.total_seconds():
                old.unlink()
        except OSError:  # a second session removed it at the same time
            pass
    mark.write_text(json.dumps({"reported": commits[-1].isoformat(), "asked": now.isoformat()}))
    parts = []
    if late["page"]:
        parts.append(f"{len(late['page'])} commit(s) after the last update of the project page")
    if late["todoist"]:
        parts.append(f"{len(late['todoist'])} commit(s) after the last look at Todoist")
    return (f"Project records check: this session made {' and '.join(parts)}. Obey {RULE}: (1) update the page if the "
            "status, the next step or a decision changed; (2) look at the Todoist tasks and correct the milestones; "
            "(3) save lasting facts to the second brain if they pass the test in the master prompt. If the work is not "
            "complete, or nothing changed for the owner, or another agent gave you this task, change no record and say "
            "so in one line. Then stop. Do not repeat your last report. This reminder comes one time for these commits.")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        payload = json.load(sys.stdin)
        if mode == "session-start":
            text = start_text(payload.get("cwd") or os.getcwd())
            if text:
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}))
        elif mode == "stop":
            text = stop_text(payload, datetime.now(timezone.utc))
            if text:
                print(json.dumps({"decision": "block", "reason": text}))
    except Exception as err:  # a reminder must never break a session
        print(f"project-records: {type(err).__name__}: {err}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
