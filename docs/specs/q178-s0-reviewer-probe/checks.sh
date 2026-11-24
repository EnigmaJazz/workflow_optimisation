#!/usr/bin/env bash
# Q178 S0 checks against the throwaway reviewer server started by start-server.sh (run that first, in another
# terminal). Prints PASS/FAIL/INFO per check and leaves raw responses in $R/checks/. Read-only towards the main
# OpenCode instance: it talks only to 127.0.0.1:$PORT.
#
#   ./checks.sh            checks 1-5 (one small model call)
#   ./checks.sh --models   also check 6: one tiny prompt per asi-review-* agent (six model calls)
#
# API shapes come from the 2.3.2 binary's embedded client: HTTP Basic user "opencode"; POST /api/session
# {agent, location:{directory}, metadata, permissions}; POST /api/session/:id/prompt {text}; GET .../message;
# POST .../interrupt; DELETE /api/session/:id; GET /api/agent and /api/plugin with ?location[directory]=.
set -uo pipefail
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; source "$D/env.sh"
BASE="http://127.0.0.1:$PORT"; OUT="$R/checks"; LOG="$R/server.log"; mkdir -p "$OUT"
[[ -s "$PWFILE" ]] || { echo "no password file: run start-server.sh first" >&2; exit 4; }
PW="$(<"$PWFILE")"
FAILS=0
pass() { echo "PASS  $*"; }
fail() { echo "FAIL  $*"; FAILS=$((FAILS + 1)); }
info() { echo "INFO  $*"; }
loc() { jq -rn --arg d "$LOCATION" '$d|@uri'; }
api() { # api METHOD PATH [JSON]  -> body on stdout, status in $OUT/last.status
  local m="$1" p="$2" body="${3:-}"
  local args=(-s -o "$OUT/last.body" -w '%{http_code}' -u "opencode:$PW" -X "$m" -H 'content-type: application/json')
  [[ -n "$body" ]] && args+=(--data-binary "$body")
  curl "${args[@]}" "$BASE$p" > "$OUT/last.status"; cat "$OUT/last.body"
}
status() { cat "$OUT/last.status"; }
sha() { printf '%s' "$1" | sha256sum | cut -d' ' -f1; }
wait_reply() { # wait_reply SID SECONDS -> prints concatenated assistant text once a non-empty one appears
  local sid="$1" t="$2" i txt
  for ((i = 0; i < t; i += 2)); do
    txt="$(api GET "/api/session/$sid/message" | jq -r '[.. | objects | select(.role? == "assistant") | .. | objects | select(.type? == "text") | .text] | join("")' 2>/dev/null)"
    [[ -n "$txt" ]] && { printf '%s' "$txt"; return 0; }
    sleep 2
  done
  return 1
}
new_session() { # new_session AGENT METADATA_JSON -> session id
  api POST /api/session "$(jq -cn --arg a "$1" --arg d "$LOCATION" --argjson m "$2" \
    '{agent:$a, title:"q178-s0", location:{directory:$d}, metadata:$m, permissions:[]}')" > "$OUT/create.json"
  jq -r '.id // .data.id // empty' "$OUT/create.json"
}

echo "== 1. Authentication is always required"
c1=$(curl -s -o /dev/null -w '%{http_code}' "$BASE/api/info")
c2=$(curl -s -o /dev/null -w '%{http_code}' -u "opencode:wrong-$RANDOM" "$BASE/api/info")
c3=$(curl -s -o /dev/null -w '%{http_code}' -u "opencode:$PW" "$BASE/api/info")
[[ "$c1" == 401 && "$c2" == 401 && "$c3" == 200 ]] && pass "no-auth=$c1 wrong=$c2 right=$c3" \
  || fail "no-auth=$c1 wrong=$c2 right=$c3 (want 401 401 200)"

echo "== 2. A pre-bound, parentless reviewer session can be created"
NONCE="S0-$(date +%s)-$RANDOM"; PROMPT="Reply with exactly this token and nothing else: $NONCE"
SID=$(new_session asi-review-risk "$(jq -cn --arg h "$(sha "$PROMPT")" '{expectedSha256:$h, probeReplace:true}')")
if [[ -n "$SID" ]]; then
  api GET "/api/session/$SID" > "$OUT/session.json"
  info "session $SID agent=$(jq -r '.agent // .data.agent // "?"' "$OUT/session.json") parentID=$(jq -r '.parentID // .data.parentID // "null"' "$OUT/session.json") metadataKeys=$(jq -c '(.metadata // .data.metadata // {}) | keys' "$OUT/session.json")"
  [[ "$(jq -r '.parentID // .data.parentID // "null"' "$OUT/session.json")" == null ]] && pass "created, no parent" || fail "session has a parent"
else
  fail "create returned $(status): $(head -c 300 "$OUT/create.json")"
fi

echo "== 3. The context hook sees the prompt, verifies its hash and replaces the system prompt"
if [[ -n "$SID" ]]; then
  api POST "/api/session/$SID/prompt" "$(jq -cn --arg t "$PROMPT" '{text:$t}')" > "$OUT/prompt.json"
  info "prompt status $(status)"
  if REPLY="$(wait_reply "$SID" 120)"; then
    [[ "$REPLY" == *"$NONCE"* ]] && pass "reply carries the nonce" || fail "reply lacks the nonce: ${REPLY:0:120}"
  else fail "no assistant reply within 120 s (see $OUT/last.body)"; fi
  hook="$(LC_ALL=C grep -a "\[s0-hook\] {\"sessionID\":\"$SID\"" "$LOG" | tail -1)"
  [[ "$hook" == *'"shaMatches":true'* ]] && pass "hook saw the frozen prompt (hash match)" || fail "hook record: ${hook:-none}"
  LC_ALL=C grep -aq "\[s0-hook\] replaced system for $SID" "$LOG" && pass "system prompt replaced" || fail "no replace line"
  info "hook record: ${hook#*\[s0-hook\] }"
fi

echo "== 4. Project-local plugins are not loaded"
LC_ALL=C grep -aq "PROJECT-LOCAL PLUGIN LOADED" "$LOG" && fail "canary loaded from $LOCATION/.opencode/plugins" || pass "canary absent from log"
api GET "/api/plugin?location%5Bdirectory%5D=$(loc)" > "$OUT/plugins.json"
info "plugins ($(status)): $(jq -c '[.. | objects | .id? // empty] | unique' "$OUT/plugins.json" 2>/dev/null || head -c 200 "$OUT/plugins.json")"

echo "== 5. A refusing hook stops the run; interrupt and delete work"
SID2=$(new_session asi-review-risk '{"probeThrow":true}')
if [[ -n "$SID2" ]]; then
  api POST "/api/session/$SID2/prompt" '{"text":"Reply with OK."}' > /dev/null; info "prompt status $(status)"
  if R2="$(wait_reply "$SID2" 30)"; then fail "model answered despite the throwing hook: ${R2:0:80}"; else pass "no model reply after hook threw"; fi
  api POST "/api/session/$SID2/interrupt?resume=false" > /dev/null; info "interrupt status $(status)"
  api DELETE "/api/session/$SID2" > /dev/null; info "delete status $(status)"
  api GET "/api/session/$SID2" > /dev/null; [[ "$(status)" == 404 ]] && pass "deleted session is gone" || fail "GET after delete: $(status)"
else fail "second session not created"; fi
[[ -n "$SID" ]] && { api DELETE "/api/session/$SID" > /dev/null; info "cleanup delete $SID: $(status)"; }

echo "== 6. The six reviewer agents exist (and, with --models, their models answer)"
api GET "/api/agent?location%5Bdirectory%5D=$(loc)" > "$OUT/agents.json"
mapfile -t AG < <(jq -r '[.. | objects | (.id? // .name? // empty) | strings | select(startswith("asi-review-"))] | unique[]' "$OUT/agents.json")
[[ ${#AG[@]} -eq 6 ]] && pass "agents: ${AG[*]}" || fail "found ${#AG[@]} asi-review-* agents (want 6): ${AG[*]}"
if [[ "${1:-}" == --models ]]; then
  for a in "${AG[@]}"; do
    s=$(new_session "$a" '{}'); [[ -z "$s" ]] && { fail "$a: create failed"; continue; }
    api POST "/api/session/$s/prompt" '{"text":"Reply with the single word OK."}' > /dev/null
    if r="$(wait_reply "$s" 120)"; then pass "$a answered: ${r:0:20}"; else fail "$a: no reply in 120 s"; fi
    api DELETE "/api/session/$s" > /dev/null
  done
fi

echo "== $FAILS failure(s). Raw responses in $OUT; server log $LOG"
exit $((FAILS > 0))
