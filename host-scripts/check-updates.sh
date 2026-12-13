#!/usr/bin/env bash
#
# check-updates.sh — scan every installed package manager for available
# updates, write an all-in-one script that applies them all, and surface a
# desktop notification whose first line is that script's path (followed by
# what's available and the exact commands to apply them).
#
# Covered managers (each is skipped automatically when not installed):
#   apt    -> sudo apt upgrade
#   snap   -> sudo snap refresh
#   flatpak-> flatpak update
#   brew   -> brew upgrade          (Homebrew/Linuxbrew, allowlisted formulae)
#   pipx   -> pipx upgrade-all
#   uv     -> uv tool upgrade --all (uv-managed tools)
#   uvself -> uv self update        (the uv binary itself)
#   docker -> docker compose pull + up -d, per affected container
#
# Held for an owner-approved maintenance session: @opencode/cli and gentle-ai.
# They are reported as held and are never upgraded by the generated script.
#
# Run at boot by the `check-updates.timer` user service. Can also be run
# manually: ~/.local/bin/check-updates.sh [--notify-up-to-date]
#
# Note on apt: `apt-get update` requires root, so this script reads apt's
# cached package lists (refreshed daily by the system apt-daily.timer).
# Use `sudo apt-get update` periodically if you want fresher results.

set -u

export PATH="$HOME/.local/bin:/home/linuxbrew/.linuxbrew/bin:/usr/local/bin:/usr/bin:/bin"

STATE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/check-updates"
STATE_FILE="$STATE_DIR/last-check.txt"
LOG_FILE="$STATE_DIR/check-updates.log"
# All-in-one updater written on every check that finds pending updates;
# its path is the first line of the notification so it's always at hand.
# It lives in ~/.local/bin (already on PATH) so `apply-updates.sh` works.
UPDATE_SCRIPT="$HOME/.local/bin/apply-updates.sh"
# Held cores: the generated apply script must never upgrade these packages.
HELD_BREW="gentle-ai"
HELD_OPENCODE="@opencode/cli"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
mkdir -p "$STATE_DIR"

log() { printf '%s %s\n' "$(date '+%F %T')" "$*" >>"$LOG_FILE"; }

# semver compare: exits 0 when $1 < $2 (dot-separated numeric parts)
ver_lt() {
  local a b i
  IFS='.' read -r -a a <<<"$1"
  IFS='.' read -r -a b <<<"$2"
  for i in 0 1 2; do
    if [ "${a[$i]:-0}" -lt "${b[$i]:-0}" ]; then return 0; fi
    if [ "${a[$i]:-0}" -gt "${b[$i]:-0}" ]; then return 1; fi
  done
  return 1
}

# keep the log from growing forever (2>/dev/null first so a missing log
# on first run cannot print a spurious open error before the redirect)
if [ "$(wc -l 2>/dev/null <"$LOG_FILE" || echo 0)" -gt 200 ]; then
  tail -n 200 "$LOG_FILE" >"$TMP_DIR/log.tail" && mv "$TMP_DIR/log.tail" "$LOG_FILE"
fi

# run one detection command, collect package names, fill the result tables
# usage: collect <manager> <command-to-apply> <tmpfile-key> <cmd...>
declare -A COUNT COMMAND NAMES
# display labels override the manager key only where they differ
declare -A LABEL=([uvself]="uv binary")

collect() {
  local manager="$1" apply_cmd="$2" key="$3"
  shift 3
  "$@" >"$TMP_DIR/$key" 2>/dev/null
  COUNT[$manager]=$(wc -l <"$TMP_DIR/$key")
  COMMAND[$manager]="$apply_cmd"
  NAMES[$manager]="$TMP_DIR/$key"
}

# --- apt (Ubuntu/Debian) -------------------------------------------------
if command -v apt >/dev/null 2>&1; then
  apt list --upgradable 2>/dev/null \
    | awk -F/ '/^[A-Za-z0-9.+_-]+\// {print $1}' \
    | sort -u >"$TMP_DIR/apt"
  COUNT[apt]=$(wc -l <"$TMP_DIR/apt")
  COMMAND[apt]="sudo apt upgrade"
  NAMES[apt]="$TMP_DIR/apt"
fi

# --- snap ----------------------------------------------------------------
if command -v snap >/dev/null 2>&1; then
  snap refresh --list 2>/dev/null \
    | awk 'NR>1 && $1 ~ /^[a-z0-9][a-z0-9-]*$/ {print $1}' \
    | sort -u >"$TMP_DIR/snap"
  COUNT[snap]=$(wc -l <"$TMP_DIR/snap")
  COMMAND[snap]="sudo snap refresh"
  NAMES[snap]="$TMP_DIR/snap"
fi

# --- flatpak -------------------------------------------------------------
if command -v flatpak >/dev/null 2>&1; then
  flatpak remote-ls --updates 2>/dev/null \
    | sed 's#/.*##' | sort -u >"$TMP_DIR/flatpak"
  COUNT[flatpak]=$(wc -l <"$TMP_DIR/flatpak")
  COMMAND[flatpak]="flatpak update"
  NAMES[flatpak]="$TMP_DIR/flatpak"
fi

# --- Homebrew / Linuxbrew ------------------------------------------------
if command -v brew >/dev/null 2>&1; then
  # refresh the tap metadata once; tolerate network failure
  HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_ENV_HINTS=1 \
    timeout 120 brew update >/dev/null 2>&1
  HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_ENV_HINTS=1 \
    brew outdated --quiet 2>/dev/null | sort -u >"$TMP_DIR/brew-outdated"
  # Exclude the held core; only allowlisted formulae reach the apply command.
  grep -vxF "$HELD_BREW" "$TMP_DIR/brew-outdated" >"$TMP_DIR/brew" || true
  COUNT[brew]=$(wc -l <"$TMP_DIR/brew")
  NAMES[brew]="$TMP_DIR/brew"
  COMMAND[brew]=""
  if [ "${COUNT[brew]}" -gt 0 ]; then
    COMMAND[brew]="brew upgrade"
    while IFS= read -r formula; do
      [ -n "$formula" ] && COMMAND[brew]+=" '$formula'"
    done <"$TMP_DIR/brew"
  fi
fi

# --- pipx ----------------------------------------------------------------
if command -v pipx >/dev/null 2>&1; then
  : >"$TMP_DIR/pipx"
  venv_home="$(pipx environment 2>/dev/null | sed -n 's/^PIPX_VENV_HOME=//p' | tr -d '"')"
  for pkg in $(pipx list 2>/dev/null | sed -n 's/^[[:space:]]*package \([^ ]*\).*/\1/p'); do
    if [ -x "$venv_home/$pkg/bin/pip" ]; then
      if timeout 25 "$venv_home/$pkg/bin/pip" install --dry-run --upgrade "$pkg" 2>/dev/null \
         | grep -q "Would install"; then
        echo "$pkg" >>"$TMP_DIR/pipx"
      fi
    fi
  done
  COUNT[pipx]=$(wc -l <"$TMP_DIR/pipx")
  COMMAND[pipx]="pipx upgrade-all"
  NAMES[pipx]="$TMP_DIR/pipx"
fi

# --- uv tools ------------------------------------------------------------
# Tools installed via `uv tool install`. `uv tool dir` resolves through
# XDG_DATA_HOME, which on this machine can point at a nonexistent
# serve-config path (making `uv tool list` report "No tools installed"
# even though tools exist). So resolve the tools directory defensively:
# trust `uv tool dir` only when the directory actually exists, always
# also scan the default location, and dedupe by tool name. Outdated
# detection is per-venv (`uv pip install --dry-run --upgrade-package`)
# because `uv tool upgrade` has no dry-run mode; the dry run checks only
# the tool itself, never its dependencies.
if command -v uv >/dev/null 2>&1; then
  : >"$TMP_DIR/uv"
  : >"$TMP_DIR/uv-paths"
  declare -A SEEN_TOOLS=()
  scan_dirs=()
  # configured tool dir, only when it actually exists
  tool_home="$(uv tool dir 2>/dev/null)"
  [ -n "$tool_home" ] && [ -d "$tool_home" ] && scan_dirs+=("$tool_home")
  # default location, always scanned (SEEN_TOOLS dedupes overlap)
  default_tools="$HOME/.local/share/uv/tools"
  [ -d "$default_tools" ] && scan_dirs+=("$default_tools")
  for scan_dir in "${scan_dirs[@]}"; do
    for tool_dir in "$scan_dir"/*/; do
      tool_dir="${tool_dir%/}"
      [ -d "$tool_dir" ] || continue
      python_bin="$tool_dir/bin/python"
      [ -x "$python_bin" ] || continue
      # canonical package name from uv's own install receipt; without one,
      # fall back to the tool dir name (pip normalizes -/_ to the dist name)
      pkg="$(sed -n 's/^requirements = \[.*name = "\([^"]*\)".*/\1/p' \
          "$tool_dir/uv-receipt.toml" 2>/dev/null | head -1)"
      [ -n "$pkg" ] || pkg="$(basename "$tool_dir")"
      [ -n "${SEEN_TOOLS[$pkg]:-}" ] && continue
      SEEN_TOOLS[$pkg]=1
      # check only the tool itself, never its dependencies: `uv tool
      # upgrade` re-resolves deps, so an outdated dep is not an update.
      # `--upgrade-package` pins everything except the named tool; uv may
      # still list unrelated additions (e.g. pip into pip-less venvs), so
      # match the normalized tool name specifically. stderr carries the
      # diff, hence 2>&1.
      norm="$(printf '%s' "$pkg" | tr '[:upper:]' '[:lower:]' | sed 's/[-_.]\+/-/g')"
      if timeout 25 uv pip install --dry-run --upgrade-package "$pkg" --python "$python_bin" "$pkg" 2>&1 \
         | grep -qE "^[ ]*[+] ${norm}=="; then
        echo "$pkg" >>"$TMP_DIR/uv"
        echo "$pkg $tool_dir" >>"$TMP_DIR/uv-paths"
      fi
    done
  done
  COUNT[uv]=$(wc -l <"$TMP_DIR/uv")
  COMMAND[uv]="uv tool upgrade --all"
  NAMES[uv]="$TMP_DIR/uv"

  # --- uv binary self-update ------------------------------------------
  # Separate from the tools above: `uv self update --dry-run` is read-only
  # and prints "Would update uv" only when a newer uv release exists.
  : >"$TMP_DIR/uvself"
  if timeout 25 uv self update --dry-run 2>&1 | grep -q "Would update uv"; then
    echo "uv" >>"$TMP_DIR/uvself"
  fi
  COUNT[uvself]=$(wc -l <"$TMP_DIR/uvself")
  COMMAND[uvself]="uv self update"
  NAMES[uvself]="$TMP_DIR/uvself"
fi

# --- docker --------------------------------------------------------------
# Every local container image with a newer version on its registry. Uses
# the classic pull-and-compare trick: `docker pull` refreshes the tag
# (fetching only changed layers; an unchanged image is a cheap no-op), then
# the refreshed tag's image ID is compared against the image the container
# actually runs — a mismatch means the container is outdated. Covers every
# container, running or stopped. Compose-managed containers get per-service
# `compose pull` + `compose up -d --no-deps` lines in the generated updater
# (a stopped service only gets its image pulled, so an intentionally
# stopped container is never started); standalone containers get a pull
# plus a manual-recreate reminder, because their run arguments cannot be
# reconstructed safely from outside the daemon.
if command -v docker >/dev/null 2>&1 && timeout 10 docker info >/dev/null 2>&1; then
  : >"$TMP_DIR/docker"
  : >"$TMP_DIR/docker-cmds"
  declare -A SEEN_DOCKER=()
  while IFS='|' read -r cname image; do
    [ -n "$cname" ] && [ -n "$image" ] || continue
    # skip images that cannot be pulled by tag: digest-pinned or untagged
    case "$image" in
      *@sha256:*|sha256:*|'<none>:'*) continue ;;
    esac
    [ "${image#*:}" != "$image" ] || continue
    # updated = the refreshed tag no longer matches the image the container
    # actually runs. This catches both a tag that moved during this check
    # and a container left behind an earlier tag move (e.g. watchtower
    # pulled a new image but has not recreated the container yet).
    container_id="$(docker inspect --format '{{.Image}}' "$cname" 2>/dev/null)"
    timeout 300 docker pull "$image" >/dev/null 2>&1
    after="$(docker image inspect --format '{{.Id}}' "$image" 2>/dev/null)"
    [ -n "$after" ] || continue
    [ -z "$container_id" ] || [ "$after" != "$container_id" ] || continue
    # report once per image, but record apply commands per affected service
    if [ -z "${SEEN_DOCKER[$image]:-}" ]; then
      SEEN_DOCKER[$image]=1
      echo "$image (container: $cname)" >>"$TMP_DIR/docker"
    fi
    compose_file="$(docker inspect \
        --format '{{index .Config.Labels "com.docker.compose.project.config_files"}}' \
        "$cname" 2>/dev/null)"
    service="$(docker inspect \
        --format '{{index .Config.Labels "com.docker.compose.service"}}' \
        "$cname" 2>/dev/null)"
    running=0
    [ "$(docker inspect --format '{{.State.Running}}' "$cname" 2>/dev/null)" = "true" ] && running=1
    if [ -n "$compose_file" ] && [ -n "$service" ]; then
      echo "COMPOSE|$compose_file|$service|$running" >>"$TMP_DIR/docker-cmds"
    else
      echo "PULL|$cname|$image" >>"$TMP_DIR/docker-cmds"
    fi
  done < <(docker inspect --format '{{.Name}}|{{.Config.Image}}' $(docker ps -aq) 2>/dev/null | sed 's#^/##')
  COUNT[docker]=$(wc -l <"$TMP_DIR/docker")
  COMMAND[docker]="docker compose pull && docker compose up -d"
  NAMES[docker]="$TMP_DIR/docker"
fi

# --- assemble report -----------------------------------------------------
total=0
for m in apt snap flatpak brew pipx uv uvself docker; do
  [ "${COUNT[$m]:-0}" -gt 0 ] && total=$((total + COUNT[$m]))
done

{
  echo "Checked: $(date '+%F %T')"
  echo "Total updates available: $total"
  echo
  for m in apt snap flatpak brew pipx uv uvself docker; do
    l="${LABEL[$m]:-$m}"
    c="${COUNT[$m]:-0}"
    if [ "$c" -gt 0 ]; then
      echo "[$l] $c update(s) — command: ${COMMAND[$m]}"
      sed 's/^/    /' "${NAMES[$m]}"
      echo
    else
      echo "[$l] up to date"
    fi
  done
  echo "[held] $HELD_BREW — held for maintenance session (Homebrew)"
  echo "[held] $HELD_OPENCODE — held for maintenance session (V2 prefix)"
  if [ "$total" -gt 0 ]; then
    echo "To apply everything:"
    for m in apt snap flatpak brew pipx uv uvself docker; do
      [ "${COUNT[$m]:-0}" -gt 0 ] && echo "    ${COMMAND[$m]}"
    done
    echo "Or run the generated script: $UPDATE_SCRIPT"
  else
    echo "Nothing to apply: every non-held package is current."
  fi
} >"$STATE_FILE"

log "checked: total=$total (apt=${COUNT[apt]:-0} snap=${COUNT[snap]:-0} flatpak=${COUNT[flatpak]:-0} brew=${COUNT[brew]:-0} pipx=${COUNT[pipx]:-0} uv=${COUNT[uv]:-0} uvself=${COUNT[uvself]:-0} docker=${COUNT[docker]:-0}) held=$HELD_BREW,$HELD_OPENCODE"

# --- write the all-in-one update script ----------------------------------
# Regenerate it whenever something is pending; remove it when everything is
# current so a stale script can never be run by mistake.
if [ "$total" -gt 0 ]; then
  {
    echo "#!/usr/bin/env bash"
    echo "# Generated by check-updates.sh on $(date '+%F %T') — do not edit by hand."
    echo "# Applies every pending update detected at that time."
    echo "# Regenerate by re-running ~/.local/bin/check-updates.sh"
    echo "set -u"
    echo
    echo "echo '==> Applying ${total} pending update(s)'"
    echo
    for m in apt snap flatpak brew pipx uv uvself docker; do
      l="${LABEL[$m]:-$m}"
      c="${COUNT[$m]:-0}"
      [ "$c" -gt 0 ] || continue
      if [ "$m" = docker ]; then
        # Per-service compose lines: a running service gets pull + recreate
        # (`up -d --no-deps`), a stopped service only gets its image pulled
        # so it is never started unintentionally. Standalone containers get
        # a pull plus a manual-recreate reminder — their run arguments
        # cannot be reconstructed safely from outside the daemon.
        while IFS='|' read -r kind a1 a2 a3; do
          [ "$kind" = COMPOSE ] || [ "$kind" = PULL ] || continue
          if [ "$kind" = COMPOSE ]; then
            compose_file="$a1"; service="$a2"; running="$a3"
            echo "echo \"==> [docker] ${service} (compose: ${compose_file})\""
            echo "if ! docker compose -f '${compose_file}' pull --quiet '${service}'; then"
            echo "  echo \"!! [docker] compose pull failed: ${service}\""
            echo "fi"
            if [ "$running" = 1 ]; then
              echo "if ! docker compose -f '${compose_file}' up -d --no-deps '${service}'; then"
              echo "  echo \"!! [docker] compose up -d failed: ${service}\""
              echo "fi"
            else
              echo "echo \"!! [docker] ${service} image pulled but container was stopped — not recreated\""
            fi
            echo
            continue
          fi
          cname="$a1"; image="$a2"
          echo "echo \"==> [docker] pull ${image} (container: ${cname})\""
          echo "if ! docker pull '${image}'; then"
          echo "  echo \"!! [docker] pull failed: ${image}\""
          echo "fi"
          echo "echo \"!! [docker] ${cname} must be recreated manually to run the new image\""
          echo
        done <"$TMP_DIR/docker-cmds"
        continue
      fi
      if [ "$m" = uv ]; then
        # Native per-tool upgrades (`uv tool upgrade`) keep uv's tool
        # registry in sync — a direct `uv pip install` into the tool venv
        # would leave `uv tool list` showing a stale version. If the
        # registry no longer knows a tool (orphaned venv), fall back to a
        # direct venv upgrade; --upgrade-package upgrades only the tool,
        # leaving deps pinned.
        while read -r pkg tool_dir; do
          [ -n "$pkg" ] || continue
          upg="uv tool upgrade '$pkg'"
          fallback="uv pip install --upgrade-package '$pkg' --python '$tool_dir/bin/python' '$pkg'"
          echo "echo \"==> [uv] ${pkg}: ${upg}\""
          echo "if ! ${upg}; then"
          echo "  echo \"!! [uv] ${pkg}: ${upg} failed — falling back to direct venv upgrade\""
          echo "  if ! ${fallback}; then"
          echo "    echo \"!! [uv] ${pkg} failed — see output above\""
          echo "  fi"
          echo "fi"
          echo
        done <"$TMP_DIR/uv-paths"
        continue
      fi
      cmd="${COMMAND[$m]}"
      echo "echo \"==> [$l] ${c} update(s): ${cmd}\""
      echo "if ! ${cmd}; then"
      echo "  echo \"!! [$l] failed — see output above\""
      echo "fi"
      echo
    done
    echo "echo '==> All updates applied.'"
  } >"$UPDATE_SCRIPT"
  chmod +x "$UPDATE_SCRIPT"
  log "update script written: $UPDATE_SCRIPT"
else
  rm -f "$UPDATE_SCRIPT"
  log "nothing to update; removed $UPDATE_SCRIPT"
fi

# --- notify --------------------------------------------------------------
if [ "$total" -gt 0 ]; then
  summary="$total software update$( [ "$total" -eq 1 ] && echo "" || echo "s" ) available"
  body="Update script: $UPDATE_SCRIPT"
  body+="\n$summary"
  for m in apt snap flatpak brew pipx uv uvself docker; do
    l="${LABEL[$m]:-$m}"
    c="${COUNT[$m]:-0}"
    [ "$c" -gt 0 ] || continue
    body+="\n"
    body+="$l ($c): $(head -n 8 "${NAMES[$m]}" | paste -sd ', ')"
    if [ "$c" -gt 8 ]; then
      body+=" (+$((c - 8)) more)"
    fi
    body+="\n   → ${COMMAND[$m]}"
  done
else
  summary="Core packages held for maintenance session"
  body="$summary"
fi
body+="\n[held] $HELD_BREW — held for maintenance session (Homebrew)"
body+="\n[held] $HELD_OPENCODE — held for maintenance session (V2 prefix)"

if command -v notify-send >/dev/null 2>&1; then
  if notify-send -a "Update Check" -i software-update-available \
      "$summary" "$(printf '%b' "$body")" >/dev/null 2>&1; then
    log "notification sent: $summary"
  else
    log "notify-send failed (no notification daemon in this session?)"
  fi
else
  log "notify-send not installed"
fi
