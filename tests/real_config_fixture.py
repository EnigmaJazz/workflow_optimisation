"""A hermetic copy of the real global-config for derive tests.

global-config/opencode.json still names the rate-limit fork under the removed V1 root
(~/.config/opencode/plugins/...). The fork now lives under ~/.local/share/opencode-v2/plugin-sources.
This helper builds a source dir whose fork entry points at wherever the fork exists, so derive tests
do not depend on the V1 path. It returns None when no fork checkout is present.
"""
import json
import tempfile
from pathlib import Path

FORK_NAME = "opencode-rate-limit-fallback-mapped"
FORK_CANDIDATES = (
    Path.home() / ".local/share/opencode-v2/plugin-sources" / FORK_NAME,
    Path.home() / ".config/opencode/plugins" / FORK_NAME,
)


def fork_dir():
    return next((p for p in FORK_CANDIDATES if p.is_dir()), None)


def patched_source(repo):
    """Temp dir mirroring repo/global-config (symlinks) with opencode.json's fork entry repointed."""
    fork = fork_dir()
    if fork is None:
        return None
    src = Path(repo) / "global-config"
    dst = Path(tempfile.mkdtemp()) / "global-config"
    dst.mkdir()
    for entry in src.iterdir():
        if entry.name != "opencode.json":
            (dst / entry.name).symlink_to(entry)
    config = json.loads((src / "opencode.json").read_text())
    config["plugin"] = [
        f"file://{fork}/index.ts" if p.startswith("file://") and p.endswith(f"/{FORK_NAME}/index.ts") else p
        for p in config.get("plugin") or []
    ]
    (dst / "opencode.json").write_text(json.dumps(config, indent=2))
    return dst
