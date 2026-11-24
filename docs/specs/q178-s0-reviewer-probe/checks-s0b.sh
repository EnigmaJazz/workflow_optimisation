#!/usr/bin/env bash
# Q178 S0b contract probe (Opus change 1 + attestation data for change 2). Run against the throwaway server from
# start-server.sh (restart it first so zz-s0b-hook.ts loads). Prints FACT/PASS/FAIL lines; raw JSON in $R/s0b/.
# Model calls: B2/B6 one tiny prompt (opencode-go), B4 two tiny prompts (google). B5 sends large prompts that the
# S0 context hook refuses before any model call.
set -uo pipefail
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; source "$D/env.sh"
BASE="http://127.0.0.1:$PORT"; OUT="$R/s0b"; LOG="$R/server.log"; mkdir -p "$OUT"
[[ -s "$PWFILE" ]] || { echo "no password file: run start-server.sh first" >&2; exit 4; }
PW="$(<"$PWFILE")"; FAILS=0
fact() { echo "FACT  $*"; }
pass() { echo "PASS  $*"; }
fail() { echo "FAIL  $*"; FAILS=$((FAILS + 1)); }
api() { # api METHOD PATH [JSON|@file]  -> body on stdout; status in $OUT/last.status
  local args=(-s -o "$OUT/last.body" -w '%{http_code}' -u "opencode:$PW" -X "$1" -H 'content-type: application/json')
  [[ -n "${3:-}" ]] && args+=(--data-binary "$3")
  curl "${args[@]}" "$BASE$2" > "$OUT/last.status"; cat "$OUT/last.body"
}
st() { cat "$OUT/last.status"; }
sid_of() { jq -r '.id // .data.id // empty'; }
create() { # create AGENT TITLE METADATA_JSON [MODEL_JSON] -> session id (empty on refusal)
  local body; body=$(jq -cn --arg a "$1" --arg t "$2" --arg d "$LOCATION" --argjson m "$3" --argjson mo "${4:-null}" \
    '{agent:$a, title:$t, location:{directory:$d}, metadata:$m, permissions:[]} + (if $mo == null then {} else {model:$mo} end)')
  api POST /api/session "$body" | sid_of
}
reply_text() { jq -r '[.data[]? | select(.type == "assistant") | .content[]? | select(.type == "text") | .text] | join("")'; }
idle_of() { jq -c '[.data[]? | select(.type == "idle")] | .[0] // {} | {outcome, error: (.error.type // null)}'; }
wait_idle() { # wait_idle SID SECONDS -> 0 once an idle item exists
  local i; for ((i = 0; i < $2; i += 2)); do
    api GET "/api/session/$1/message" | jq -e '[.data[]? | select(.type == "idle")] | length > 0' > /dev/null && return 0
    sleep 2
  done; return 1
}
loc() { jq -rn --arg d "$LOCATION" '$d|@uri'; }
GM='{"providerID":"google","id":"gemini-4-neon","variant":"medium"}'

echo "== B0. Attestation data (Opus change 2)"
api GET /api/info > "$OUT/info.json"; fact "info ($(st)): $(jq -c '{version, channel} // .' "$OUT/info.json" | head -c 300)"
api GET "/api/plugin?location%5Bdirectory%5D=$(loc)" > "$OUT/plugin.json"
fact "non-built-in plugins: $(jq -c '[.. | objects | .id? // empty | strings | select(startswith("opencode.") | not)] | unique' "$OUT/plugin.json")"
fact "built-in plugin count: $(jq '[.. | objects | .id? // empty | strings | select(startswith("opencode."))] | unique | length' "$OUT/plugin.json")"
api GET "/api/agent?location%5Bdirectory%5D=$(loc)" > "$OUT/agent.json"
fact "agents: $(jq -c '[(.data? // .) | .. | objects | select(has("model") or has("mode")) | {id:(.id // .name), mode, hidden, model:(.model | if type == "object" then "\(.providerID)/\(.id // .modelID):\(.variant // "-")" else . end)}] | unique_by(.id)' "$OUT/agent.json" | head -c 1500)"

echo "== B1. Model and variant on session create"
S1=$(create asi-review-risk q178-s0b-model '{}' "$GM"); fact "object model -> status $(st)"
if [[ -z "$S1" ]]; then
  fact "object refused: $(head -c 300 "$OUT/last.body")"
  S1=$(create asi-review-risk q178-s0b-model '{}' '"google/gemini-4-neon"'); fact "string model -> status $(st)"
fi
if [[ -n "$S1" ]]; then
  api GET "/api/session/$S1" > "$OUT/b1.json"; fact "stored model: $(jq -c '.model // .data.model // "absent"' "$OUT/b1.json") keys: $(jq -c 'keys' "$OUT/b1.json")"
  api DELETE "/api/session/$S1" > /dev/null
fi
S1b=$(create asi-review-risk q178-s0b-mismatch '{}' '{"providerID":"opencode-go","id":"glm-5.3"}')
fact "agent asi-review-risk with a DIFFERENT model -> status $(st), stored: $([[ -n "$S1b" ]] && api GET "/api/session/$S1b" | jq -c '.model // .data.model // "absent"')"
[[ -n "$S1b" ]] && { fact "=> server does not bind agent to model: the isolation hook must compare them"; api DELETE "/api/session/$S1b" > /dev/null; }

echo "== B6/B2. Explicit title, upstream request count, pagination, wait endpoint"
T0=$(date +%s)
S2=$(create asi-review-resilience q178-s0b-title '{}')
api POST "/api/session/$S2/prompt" '{"text":"Reply with the single word OK."}' > /dev/null; fact "prompt status $(st)"
w0=$(date +%s); api POST "/api/experimental/session/$S2/wait" > "$OUT/wait.json"; w1=$(date +%s)
fact "experimental wait -> status $(st) after $((w1 - w0)) s, body: $(head -c 200 "$OUT/wait.json")"
wait_idle "$S2" 120 || fail "no idle within 120 s"
T1=$(( $(date +%s) + 2 ))
api GET "/api/session/$S2/message" > "$OUT/b2-all.json"
fact "reply: $(reply_text < "$OUT/b2-all.json" | head -c 40)  idle: $(idle_of < "$OUT/b2-all.json")"
fact "message item types (newest first): $(jq -c '[.data[]?.type]' "$OUT/b2-all.json")  cursor keys: $(jq -c '.cursor | keys? // null' "$OUT/b2-all.json")"
api GET "/api/session/$S2/message?limit=1" > "$OUT/b2-p1.json"; NEXT=$(jq -r '.cursor.next // empty' "$OUT/b2-p1.json")
fact "limit=1 -> status $(st), items $(jq '.data | length' "$OUT/b2-p1.json"), next cursor $([[ -n "$NEXT" ]] && echo present || echo absent)"
[[ -n "$NEXT" ]] && { api GET "/api/session/$S2/message?limit=1&cursor=$NEXT" > "$OUT/b2-p2.json"; fact "page 2 -> status $(st), type $(jq -c '[.data[]?.type]' "$OUT/b2-p2.json")"; }
api GET "/api/session/$S2" > "$OUT/b6.json"; TITLE=$(jq -r '.title // .data.title' "$OUT/b6.json")
[[ "$TITLE" == q178-s0b-title ]] && pass "explicit title kept" || fail "title changed to: $TITLE"
NREQ=$(journalctl --user -u opencode-go-proxy --since "@$T0" --until "@$T1" --no-pager 2>/dev/null | LC_ALL=C command grep -ac 'route (live)')
fact "proxy 'route (live)' lines in the run window: $NREQ (main server traffic in the same window also counts; 1 means no hidden title/summary call)"
journalctl --user -u opencode-go-proxy --since "@$T0" --until "@$T1" --no-pager 2>/dev/null | LC_ALL=C command grep -a 'route (live)' | sed -E 's/.*route \(live\) //' | head -n 10 | sed 's/^/      /'

echo "== B3. Session list carries metadata (sweep)"
S3=$(create asi-review-risk q178-s0b-list '{"invocationID":"s0b-sweep-probe"}')
api GET "/api/session?limit=20&order=desc" > "$OUT/b3.json"
fact "list item keys: $(jq -c '(.data // .)[0] | keys' "$OUT/b3.json")"
jq -e --arg s "$S3" '(.data // .)[] | select(.id == $s) | .metadata.invocationID == "s0b-sweep-probe"' "$OUT/b3.json" > /dev/null \
  && pass "list carries metadata" || fail "list does not carry metadata for $S3"
api GET /api/session/active > "$OUT/active.json"; fact "active endpoint ($(st)): $(head -c 200 "$OUT/active.json")"
api DELETE "/api/session/$S3" > /dev/null; api DELETE "/api/session/$S2" > /dev/null

echo "== B4. A throw in tool.execute.before stops a built-in tool"
BA=$(jq -r '[(.data? // .) | .. | objects | select(has("mode")) | (.id // .name) | strings] | map(select(. == "build" or . == "general")) | .[0] // empty' "$OUT/agent.json")
if [[ -z "$BA" ]]; then fail "no built-in build/general agent to drive a tool call"; else
  fact "tool-capable agent: $BA"
  for mode in control throw; do
    m='{}'; [[ $mode == throw ]] && m='{"probeToolThrow":true}'
    S4=$(create "$BA" "q178-s0b-tool-$mode" "$m" "$GM")
    api POST "/api/session/$S4/prompt" '{"text":"Use the read tool to read /etc/hostname, then reply with exactly its contents."}' > /dev/null
    wait_idle "$S4" 120 || fail "$mode: no idle within 120 s"
    api GET "/api/session/$S4/message" > "$OUT/b4-$mode.json"
    tools=$(jq -c '[.data[]? | select(.type == "assistant") | .content[]? | select(.type == "tool") | {tool: (.tool // .name), status: (.state.status // .state.type // null)}]' "$OUT/b4-$mode.json")
    fact "$mode: tool parts $tools  idle $(idle_of < "$OUT/b4-$mode.json")  reply: $(reply_text < "$OUT/b4-$mode.json" | head -c 60)"
    fact "$mode: hook lines: $(LC_ALL=C command grep -ac "tool.before.*$S4\|THROW for $S4" "$LOG")"
    api DELETE "/api/session/$S4" > /dev/null
  done
  echo "      read-out: control should show a completed read and the hostname; throw should show the THROW line, no hostname."
fi

echo "== B5. Largest prompt body accepted intact (refused by the context hook before any model call)"
for mib in 1 4 8 16; do
  f="$OUT/big-$mib.txt"
  { echo "Ignore the filler below."; head -c $((mib * 786432)) /dev/urandom | base64 -w 120; echo "END-S0B-$mib"; } > "$f"
  h=$(sha256sum < "$f" | cut -d' ' -f1)
  S5=$(create asi-review-risk "q178-s0b-size-$mib" "$(jq -cn --arg h "$h" '{expectedSha256:$h, probeThrow:true}')")
  jq -cn --rawfile t "$f" '{text:$t}' > "$OUT/big-body.json"
  api POST "/api/session/$S5/prompt" "@$OUT/big-body.json" > /dev/null; ps=$(st)
  sleep 3
  rec=$(LC_ALL=C command grep -a "\[s0-hook\] {\"sessionID\":\"$S5\"" "$LOG" | tail -1)
  fact "$mib MiB ($(stat -c %s "$f") bytes): prompt status $ps, hook sha match: $([[ "$rec" == *'"shaMatches":true'* ]] && echo yes || echo "no/absent")"
  api DELETE "/api/session/$S5" > /dev/null; rm -f "$f"
done
rm -f "$OUT/big-body.json"

echo "== $FAILS failure(s). Raw JSON in $OUT"
exit $((FAILS > 0))
