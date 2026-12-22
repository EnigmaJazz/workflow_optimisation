#!/usr/bin/env python3
"""Q90-D1: the orchestrator prompt that OpenCode V2 resolved is the assembled text.

V2 gives an empty prompt, exit 0 and no warning for a missing include target,
and it trims the final newline, so both sides are compared after rstrip().

Usage: check-orchestrator-prompt-v2.py <debug-agent-json> <assembled.md>
"""

import json
import sys
from pathlib import Path


def error(code, message):
    print(f"   !! {code}: {message}", file=sys.stderr)
    raise SystemExit(1)


def main(debug_path, assembled_path):
    try:
        prompt = json.loads(Path(debug_path).read_text(encoding="utf-8")).get("prompt", "")
        assembled = Path(assembled_path).read_text(encoding="utf-8")
    except (OSError, ValueError, AttributeError) as exc:
        error("ORCHESTRATOR_PROMPT_V2_UNREADABLE", str(exc))
    if not isinstance(prompt, str) or not prompt.strip():
        error("ORCHESTRATOR_PROMPT_V2_EMPTY", "the runtime gentle-orchestrator prompt is empty")
    if prompt.rstrip() != assembled.rstrip():
        error("ORCHESTRATOR_PROMPT_V2_DRIFT", f"the runtime gentle-orchestrator prompt differs from {assembled_path}")
    print("   ok: runtime gentle-orchestrator prompt equals assembled.md")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        error("ORCHESTRATOR_PROMPT_V2_UNREADABLE", "usage: check-orchestrator-prompt-v2.py <debug-json> <assembled.md>")
    main(sys.argv[1], sys.argv[2])
