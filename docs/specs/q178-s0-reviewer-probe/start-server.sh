#!/usr/bin/env bash
# Start the throwaway Q178 S0 reviewer server in the FOREGROUND (Ctrl+C stops it). Loopback only, own roots, own
# password, port 4198. Not under nono: S0 tests OpenCode behaviour; the nono profile is slice S2.
set -euo pipefail
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; source "$D/env.sh"
[[ -x "$V2_BIN" ]] || { echo "missing $V2_BIN" >&2; exit 4; }
mkdir -p "$R"/{config/opencode/plugins,data/tmp,state,cache,home,secrets,s0d} "$LOCATION/.opencode/plugins"
chmod 700 "$R" "$R/secrets"
if [[ ! -s "$PWFILE" ]]; then (umask 077; head -c 32 /dev/urandom | base64 | tr -d '/+=\n' > "$PWFILE"); fi
python3 -I "$D/make-config.py" "$MAIN_CONFIG" "$R/config/opencode/opencode.json"
# Refuse to start when a provider secret the config refers to ({env:NAME}) is not in this environment: the server
# would start and then fail every request for that provider with a 401.
missing=()
while read -r v; do [[ -n "$v" && -z "${!v:-}" ]] && missing+=("$v"); done \
  < <(jq -r '[.. | strings | capture("\\{env:(?<n>[A-Za-z_][A-Za-z0-9_]*)\\}").n] | unique[]' "$R/config/opencode/opencode.json")
((${#missing[@]} == 0)) || { echo "missing environment for provider keys: ${missing[*]} (export them, then rerun)" >&2; exit 5; }
cp "$D/zz-s0-hook.ts" "$D/zz-s0b-hook.ts" "$D/zz-s0c-hook.ts" "$D/zz-s0d-hook.ts" "$R/config/opencode/plugins/"
: > "$R/s0d/init.jsonl"  # S0d: one init log per server generation
cp "$D/canary-plugin.ts" "$LOCATION/.opencode/plugins/"
echo "roots: $R   port: $PORT   location: $LOCATION"
export OPENCODE_SERVER_PASSWORD="$(<"$PWFILE")"
probe_env "$V2_BIN" serve --hostname 127.0.0.1 --port "$PORT" 2>&1 | tee "$R/server.log"
