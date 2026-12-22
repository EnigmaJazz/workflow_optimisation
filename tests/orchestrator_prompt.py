"""Resolve the gentle-orchestrator prompt include (Q90-D1 U1).

The config holds exactly INCLUDE. A test that reads the prompt text reads it
here, so no content or absence check can run on the include string.
"""

import json
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "global-config" / "opencode.json"
TARGET = "prompts/gentle-orchestrator/assembled.md"
INCLUDE = "{file:./%s}" % TARGET


def load_resolved_config(config_path=CONFIG):
    """-> the parsed config with the orchestrator include replaced by its text."""
    config_path = Path(config_path)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    orchestrator = config["agent"]["gentle-orchestrator"]
    if orchestrator.get("prompt") != INCLUDE:
        raise AssertionError("gentle-orchestrator prompt must be exactly %s" % INCLUDE)
    target = config_path.parent / TARGET
    if not target.is_file():
        raise AssertionError("orchestrator prompt file is missing: %s" % target)
    text = target.read_bytes().decode("utf-8")
    if not text.strip():
        raise AssertionError("orchestrator prompt file is empty: %s" % target)
    orchestrator["prompt"] = text
    return config


def orchestrator_prompt(config_path=CONFIG):
    return load_resolved_config(config_path)["agent"]["gentle-orchestrator"]["prompt"]
