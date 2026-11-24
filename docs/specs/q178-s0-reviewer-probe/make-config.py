#!/usr/bin/env python3
"""Write the probe server's opencode.json: the six asi-review-* agents and the providers, copied from the live V2
config (read-only), no plugins, no MCP. Written mode 0600 because the provider block holds the proxy key. Prints no
secrets."""
import json, os, sys
src, dst = sys.argv[1], sys.argv[2]
live = json.load(open(src))
agents = {k: v for k, v in live["agent"].items() if k.startswith("asi-review-")}
assert len(agents) == 6, sorted(agents)
cfg = {
    "$schema": live.get("$schema", "https://opencode.ai/config.json"),
    "provider": live["provider"],
    "agent": agents,
    "permission": live.get("permission", {}),
    "compaction": {"auto": False},
    "share": "disabled",
    "plugins": [],
    "mcp": {},
}
os.makedirs(os.path.dirname(dst), exist_ok=True)
fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    json.dump(cfg, f, indent=2)
print(f"wrote {dst}: agents={sorted(agents)} providers={sorted(cfg['provider'])} plugins=[] mcp={{}}")
