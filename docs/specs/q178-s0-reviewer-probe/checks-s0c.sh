#!/usr/bin/env bash
# Q178 S0c probe (Opus r5 required change 4). Restart start-server.sh first so zz-s0c-hook.ts loads.
# No model calls: every session carries metadata.s0cStop, and the S0c context hook refuses it before inference.
set -uo pipefail
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; source "$D/env.sh"
BASE="http://127.0.0.1:$PORT"; OUT="$R/s0c"; LOG="$R/server.log"; mkdir -p "$OUT"
[[ -s "$PWFILE" ]] || { echo "no password file: run start-server.sh first" >&2; exit 4; }
PW="$(<"$PWFILE")"
api() { local a=(-s -o "$OUT/last.body" -w '%{http_code}' -u "opencode:$PW" -X "$1" -H 'content-type: application/json')
  [[ -n "${3:-}" ]] && a+=(--data-binary "$3"); curl "${a[@]}" "$BASE$2" > "$OUT/last.status"; cat "$OUT/last.body"; }
create() { jq -cn --arg a "$1" --arg t "$2" --arg d "$LOCATION" --argjson mo "${3:-null}" \
  '{agent:$a, title:$t, location:{directory:$d}, metadata:{s0cStop:true}, permissions:[]} + (if $mo == null then {} else {model:$mo} end)' \
  | { read -r b; api POST /api/session "$b" | jq -r '.id // .data.id // empty'; }; }
run() { # run LABEL AGENT MODEL_JSON
  local start; start=$(wc -l < "$LOG"); local s; s=$(create "$2" "s0c $1" "$3")
  echo "== $1: agent $2, create model ${3:-none} -> $(cat "$OUT/last.status") session ${s:-NONE}"
  [[ -n "$s" ]] || return
  api POST "/api/session/$s/prompt" '{"text":"probe"}' > /dev/null; echo "   prompt status $(cat "$OUT/last.status")"
  sleep 4; tail -n +"$((start + 1))" "$LOG" | grep -F '[s0c-hook] ' | grep -v setup
  api DELETE "/api/session/$s" > /dev/null
}
run C1 asi-review-risk '{"providerID":"google","id":"gemini-4-neon","variant":"medium"}'
run C2 asi-review-risk '{"providerID":"opencode-go","id":"glm-5.3","variant":"default"}'
run C3 asi-review-risk ''
# Plugins load lazily, when the first session for a location starts, so the setup lines exist only now.
echo "== C0. What the plugin can load at setup"
grep -q '\[s0c-hook\] setup' "$LOG" || echo "FAIL  S0c hook never ran: is zz-s0c-hook.ts in $R/config/opencode/plugins?"
grep -F '[s0c-hook] setup' "$LOG" | tail -n 20; grep -E '\[s0c-hook\] (api|file)\.' "$LOG" | tail -n 4
echo "== done. Expect: context.identity or session.identity shows the model per run; C2 shows the mismatch."
