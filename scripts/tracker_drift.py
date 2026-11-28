#!/usr/bin/env python3
"""Read-only tracker drift check; Tier 2 runs it at each unit boundary.

Reports queue items whose Status still says not-started or waiting although a merged commit
names them (STALE), and Q-numbers named by merged commits with no queue heading (MISSING).
Closed items are read from the sibling TODO-DONE.md (`--done`); the open queue wins on overlap.
Limits: merges whose subject names no Q-number are invisible; other statuses (DONE, PARTIAL,
IN PROGRESS, COMMITTED...) are accepted, so multi-slice items are not flagged.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

WAIT = re.compile(r"^(PLANNED|QUEUED|DISPATCHED|OPEN|BLOCKED|READY|PROPOSED)\b")
QID = re.compile(r"(?<![A-Za-z0-9])[Qq](\d+)([a-z])?(?![0-9])")
DEFAULT_REPOS = ["~/ai-workspace/workflow_optimisation-main:main", "~/agent-sandbox-integration:master"]


def parse_todo(text):
    """Map full id (Q104a) -> status text, or None when the heading has no Status line."""
    status, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"### Q(\d+)([a-z]?)\.", line)
        if m:
            cur = f"Q{m[1]}{m[2]}"
            status[cur] = None
        elif line.startswith("### "):
            cur = None
        elif cur and status[cur] is None and line.lstrip().startswith("- **Status:**"):
            status[cur] = line.split("**Status:**", 1)[1].replace("**", "").replace("`", "").strip()
    return status


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--todo", default=str(Path(__file__).resolve().parents[1] / "docs" / "TODO.md"))
    ap.add_argument("--done", help="closed-items file (default: TODO-DONE.md beside --todo; skipped if absent)")
    ap.add_argument("--repo", action="append", help="PATH:BRANCH, repeatable")
    ap.add_argument("--since", default="30 days ago")
    ap.add_argument("--ignore", action="append", default=[], help="QID to skip, repeatable")
    a = ap.parse_args()
    done = Path(a.done) if a.done else Path(a.todo).with_name("TODO-DONE.md")
    status = parse_todo(done.read_text()) if done.is_file() else {}
    status.update(parse_todo(Path(a.todo).read_text()))
    ignore = {i[:1].upper() + i[1:].lower() for i in a.ignore}
    seen, out = set(), []
    for spec in a.repo or DEFAULT_REPOS:
        path, _, branch = Path(spec).expanduser().as_posix().rpartition(":")
        p = subprocess.run(["git", "-C", path, "log", "--first-parent", branch, f"--since={a.since}",
                            "--format=%h%x09%s"], capture_output=True, text=True)
        if p.returncode:
            print(f"git failed for {spec}: {p.stderr.strip()}", file=sys.stderr)
            return 2
        for row in p.stdout.splitlines():
            sha, _, subj = row.partition("\t")
            if subj.startswith("docs("):
                continue
            for m in QID.finditer(subj):
                qid, base = f"Q{m[1]}{m[2] or ''}", f"Q{m[1]}"
                if qid in seen or {qid, base} & ignore:
                    continue
                seen.add(qid)
                where = f"merged={Path(path).name}@{sha} {subj}"
                key = qid if qid in status else base
                if key not in status:
                    out.append(f"MISSING {qid} {where}")
                elif status[key] and WAIT.match(status[key]):
                    out.append(f"STALE {qid} status={WAIT.match(status[key]).group(1)} {where}")
    if out:
        print("\n".join(out))
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
