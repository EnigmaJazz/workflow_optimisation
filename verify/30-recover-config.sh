write_cache_prune_approval() {
  python3 - "$CACHE_PRUNE_APPROVAL" "$OPENCODE_CONFIG_FILE" "$TUI_CONFIG_FILE" "$0" "${CLI_CONFIG_FILE:-}" <<'PY_CACHE_APPROVAL'
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

target = Path(sys.argv[1])
config_paths = [Path(sys.argv[2]), Path(sys.argv[3])]
verifier = Path(sys.argv[4]).resolve(strict=True)
# V2's cli.json joins the approved surface only when it exists (its list key is `plugins`).
cli_config = Path(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[5] else None
if cli_config is not None and cli_config.is_file():
    config_paths.append(cli_config)

def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

references = set()
digests = {}
for path in config_paths:
    value = json.loads(path.read_text(encoding="utf-8"))
    plugins = value.get("plugins" if path.name == "cli.json" else "plugin", [])
    if not isinstance(plugins, list) or not all(isinstance(ref, str) for ref in plugins):
        raise RuntimeError(f"invalid plugin list in {path}")
    references.update(plugins)
    digests[path.name] = sha256(path)

approval = {
    "schema": "workflow.cache-prune-approval/v1",
    "approved_at_epoch": int(time.time()),
    "config_sha256": digests,
    "plugin_references": sorted(references),
    "verifier_path": str(verifier),
    "verifier_sha256": sha256(verifier),
}

target.parent.mkdir(parents=True, exist_ok=True)
fd, temp_name = tempfile.mkstemp(prefix=".cache-prune-approval.", dir=target.parent)
try:
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(approval, handle, indent=2, sort_keys=True)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temp_name, 0o600)
    os.replace(temp_name, target)
finally:
    if os.path.exists(temp_name):
        os.unlink(temp_name)
PY_CACHE_APPROVAL
}
