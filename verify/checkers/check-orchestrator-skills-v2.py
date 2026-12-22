#!/usr/bin/env python3
"""Q90-D1 U2: each skill the orchestrator prompt tells the model to load is live on V2.

A skill that does not load leaves the model with the stub's safe default only, so
a missing, empty or stale live copy is a failure.

Usage: check-orchestrator-skills-v2.py <assembled.md> <source-skills-dir> <live-skills-dir>
"""

import re
import sys
from pathlib import Path

NAMED = re.compile(r"load\s+the\s+skill\s+`([a-z0-9][a-z0-9-]*)`", re.IGNORECASE)


def error(code, message):
    print(f"   !! {code}: {message}", file=sys.stderr)
    raise SystemExit(1)


def read(path):
    try:
        data = path.read_bytes()
    except OSError as exc:
        error("ORCHESTRATOR_SKILL_V2_MISSING", str(exc))
    if not data.strip():
        error("ORCHESTRATOR_SKILL_V2_EMPTY", str(path))
    return data


def main(prompt_path, source_dir, live_dir):
    try:
        prompt = Path(prompt_path).read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        error("ORCHESTRATOR_SKILL_V2_UNREADABLE", str(exc))
    names = sorted(set(NAMED.findall(prompt)))
    if not names:
        error("ORCHESTRATOR_SKILL_V2_NONE_NAMED", f"no skill to load is named in {prompt_path}")
    for name in names:
        source = read(Path(source_dir) / name / "SKILL.md")
        live = read(Path(live_dir) / name / "SKILL.md")
        if live != source:
            error("ORCHESTRATOR_SKILL_V2_DRIFT", f"live skill {name} differs from the source")
    print(f"   ok: live V2 skills named by the orchestrator prompt equal the source: {', '.join(names)}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        error("ORCHESTRATOR_SKILL_V2_UNREADABLE", "usage: check-orchestrator-skills-v2.py <assembled.md> <source-skills> <live-skills>")
    main(*sys.argv[1:])
