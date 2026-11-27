#!/usr/bin/env bash
# Q178 S0d probe (spec r7 init-timing gate, Opus r6 B2). Restart start-server.sh first, so zz-s0d-hook.ts loads and
# $R/s0d/init.jsonl starts empty; send nothing else to the server before this script. No model calls: every session
# carries metadata.s0cStop and an explicit title, and the S0c context hook refuses it before inference.
set -uo pipefail
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; source "$D/env.sh"
BASE="http://127.0.0.1:$PORT"; OUT="$R/s0d"; LOG="$R/server.log"; INIT="$OUT/init.jsonl"; LOC_B="$R/location-b"
SETTLE="${S0D_SETTLE:-15}"; mkdir -p "$OUT" "$LOC_B"
[[ -s "$PWFILE" ]] || { echo "no password file: run start-server.sh first" >&2; exit 4; }
[[ -f "$R/config/opencode/plugins/zz-s0d-hook.ts" && -f "$INIT" ]] || { echo "S0d hook not installed: restart start-server.sh" >&2; exit 3; }
PW="$(<"$PWFILE")"; FAILS=0
api() { local a=(-s -o "$OUT/last.body" -w '%{http_code}' -u "opencode:$PW" -X "$1" -H 'content-type: application/json')
  [[ -n "${3:-}" ]] && a+=(--data-binary "$3"); curl "${a[@]}" "$BASE$2" > "$OUT/last.status"; cat "$OUT/last.body"; }
st() { cat "$OUT/last.status"; }
create() { jq -cn --arg t "$1" --arg d "$2" \
  '{agent:"asi-review-risk", title:$t, location:{directory:$d}, metadata:{s0cStop:true}, permissions:[]}' \
  | { read -r b; api POST /api/session "$b" | jq -r '.id // .data.id // empty'; }; }
SEEN=0; FIRST=""; declare -A AT
snap() { # snap STEP LABEL: print init lines added since the last snap
  local n; n=$(wc -l < "$INIT"); AT[$1]=$n
  printf '%-3s %-46s inits total %s, new %s\n' "$1" "$2" "$n" "$((n - SEEN))"
  ((n > SEEN)) && tail -n +"$((SEEN + 1))" "$INIT" | jq -c '{pid, processCount, moduleCount, location: (.location.directory // .location), directory}' | sed 's/^/      /'
  [[ -z "$FIRST" ]] && ((n > 0)) && FIRST="$1 $2"; SEEN=$n; }
session() { # session STEP DIR LABEL: create, re-read, prompt (refused before inference), re-read
  local s; s=$(create "s0d $1" "$2"); echo "    create -> $(st) session ${s:-NONE}"
  [[ -n "$s" ]] || { echo "FAIL  $1 session create refused: $(head -c 300 "$OUT/last.body")"; FAILS=$((FAILS + 1)); return; }
  SIDS+=("$s"); snap "${1}a" "after create ($3)"
  api POST "/api/session/$s/prompt" '{"text":"probe"}' > /dev/null; echo "    prompt -> $(st)"; sleep 4
  snap "${1}b" "after prompt ($3)"; }
SIDS=()

echo "== 1. Listen, wait ${SETTLE}s, read the init log before any request"
for ((i = 0; i < 60; i++)); do [[ -n "$(ss -Hltn "sport = :$PORT")" ]] && break; sleep 1; done
LPID=$(ss -Hltnp "sport = :$PORT" | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)
[[ -n "$(ss -Hltn "sport = :$PORT")" ]] || { echo "nothing listens on $PORT: start start-server.sh" >&2; exit 4; }
[[ -e "$OUT/probed-${LPID:-unknown}" ]] && { echo "this generation (pid ${LPID:-unknown}) was already probed: restart start-server.sh" >&2; exit 3; }
: > "$OUT/probed-${LPID:-unknown}"
sleep "$SETTLE"; snap 1 "serve start, no request yet"
echo "== 2. Non-location request"
api GET /api/info > "$OUT/info.json"; echo "    /api/info -> $(st) version $(jq -r '.version // .data.version // "?"' "$OUT/info.json")"
snap 2 "after GET /api/info"
echo "== 3. First session in location A ($LOCATION)"; session 3 "$LOCATION" "A #1"
echo "== 4. Second session in location A"; session 4 "$LOCATION" "A #2"
echo "== 5. Location B ($LOC_B): location-scoped read, then a session"
api GET "/api/plugin?location%5Bdirectory%5D=$(jq -rn --arg d "$LOC_B" '$d|@uri')" > /dev/null; echo "    /api/plugin?location=B -> $(st)"
snap 5 "after location-scoped read (B)"
session 6 "$LOC_B" "B #1"
for s in "${SIDS[@]}"; do api DELETE "/api/session/$s" > /dev/null; done; sleep 2
snap 7 "after deleting the ${#SIDS[@]} sessions"

echo "== Results (generation: listener pid ${LPID:-unknown}; init log $INIT)"
grep -F '[s0d-hook] write-error' "$LOG" && { echo "FAIL  hook could not write $INIT"; FAILS=$((FAILS + 1)); }
N=$(wc -l < "$INIT")
((N > 0)) || { echo "FAIL  S0d hook never ran: is zz-s0d-hook.ts in $R/config/opencode/plugins?"; FAILS=$((FAILS + 1)); }
cnt() { jq -s --arg d "$1" '[.[] | select((.location.directory // .location // .directory.directory // .directory) == $d)] | length' "$INIT"; }
A=$(cnt "$LOCATION"); B=$(cnt "$LOC_B")
printf 'INFO  %-34s %s\n' "timing" "$( ((AT[1] > 0)) && echo "EAGER: ${AT[1]} init(s) before any request" || echo "LAZY: first init at step ${FIRST:-never}")"
printf 'INFO  %-34s %s\n' "inits per generation" "$N (distinct pids $(jq -s '[.[].pid] | unique' -c "$INIT"), listener pid ${LPID:-?}, distinct module evaluations $(jq -s '[.[].moduleID] | unique | length' "$INIT"))"
printf 'INFO  %-34s %s\n' "inits for location A" "$A (after A#1 create/prompt ${AT[3a]:-?}/${AT[3b]:-?}, after A#2 ${AT[4a]:-?}/${AT[4b]:-?})"
printf 'INFO  %-34s %s\n' "inits for location B" "$B (after B read ${AT[5]:-?}, after B#1 create/prompt ${AT[6a]:-?}/${AT[6b]:-?})"
printf 'INFO  %-34s %s\n' "inits with another location" "$((N - A - B))"
printf 'INFO  %-34s %s\n' "second location re-inits" "$( ((B > 0)) && echo yes || echo no)"
printf 'INFO  %-34s %s\n' "per-session re-init in A" "$( ((AT[4b] > AT[3b])) && echo "yes (+$((AT[4b] - AT[3b])))" || echo no)"
printf 'INFO  %-34s %s\n' "ctx keys" "$(jq -s -c '[.[].ctxKeys] | add | unique' "$INIT" 2>/dev/null)"
printf 'INFO  %-34s %s\n' "identity fields (first init)" "$(head -n 1 "$INIT" | jq -c '{location, directory, worktree, project, cwd}' 2>/dev/null)"
if ((AT[1] == 1 && N == 1)); then echo "PASS  gate: one eager init per generation, none on later requests (check its location above)"
else echo "INFO  gate: not one-eager-init-per-generation: readiness publication at init as specified needs an owner decision"; fi
echo "== done. $FAILS failure(s). Raw: $OUT/ (init.jsonl, info.json); hook lines also in $LOG as [s0d-hook]."
