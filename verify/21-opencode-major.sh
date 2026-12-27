# --- OpenCode major version (queue Q44, Q184 S1a) ---
# V1 is retired: only major 2 runs, and a determinable major 1 refuses below, because a V1 run is how the retired
# tree gets reported or repaired on a V2 install. Precedence: (1) WORKFLOW_VERIFY_OPENCODE_MAJOR, (2) the V2 prefix
# binary by ABSOLUTE path, (3) `opencode` on PATH, (4) unknown. Rule (2) must not use `command -v`: it runs before
# PATH is prepared, so `command -v` would answer with the V1 binary.
V2_PREFIX_BIN_DIR="${V2_BASE_DIR:+$V2_BASE_DIR/prefix/node_modules/.bin}"
V2_OPENCODE_BIN="${V2_PREFIX_BIN_DIR:+$V2_PREFIX_BIN_DIR/opencode}"
opencode_resolved_path() { readlink -f "$1" 2>/dev/null || printf '%s' "$1"; }
# `opencode2` and `opencode2-attach` are the V2 attach wrapper: they report 2 but only attach to a running server,
# so they never stand in for the real binary. Rejected by NAME before any probe, because probing one runs it and
# the retired `opencode` entry is commonly a symlink to the wrapper under either name.
opencode_names_attach_wrapper() {
  case "${1##*/}" in opencode2|opencode2-attach) return 0 ;; esac
  case "$(opencode_resolved_path "$1")" in */opencode2|*/opencode2-attach) return 0 ;; esac
  return 1
}
opencode_binary_major() {
  local binary="${1:-}" version_output major
  [ -z "$binary" ] || [ ! -x "$binary" ] && { printf '0\n'; return 0; }
  if command -v timeout >/dev/null 2>&1; then
    version_output=$(timeout 10 "$binary" --version </dev/null 2>/dev/null || true)
  else
    version_output=$("$binary" --version </dev/null 2>/dev/null || true)
  fi
  major=$(printf '%s\n' "$version_output" | sed -nE 's/^[^0-9]*([0-9]+)\.[0-9]+\.[0-9]+.*/\1/p' | head -1)
  case "$major" in
    1|2) printf '%s\n' "$major" ;;
    *) printf '0\n' ;;
  esac
}

detect_opencode_major() {
  local override="${WORKFLOW_VERIFY_OPENCODE_MAJOR:-}" path_binary
  # Probed before the override: it also decides the PATH prepend, so an override of 2 prepends the prefix only
  # when the prefix really is a V2 binary.
  V2_PREFIX_MAJOR=$(opencode_binary_major "$V2_OPENCODE_BIN")
  case "$override" in
    1|2) OC_MAJOR=$override; return 0 ;;
  esac
  if [ "$V2_PREFIX_MAJOR" = "2" ]; then
    OC_MAJOR=2
  elif ! command -v opencode >/dev/null 2>&1; then
    OC_MAJOR=0
  elif path_binary=$(command -v opencode) && ! opencode_names_attach_wrapper "$path_binary"; then
    OC_MAJOR=$(opencode_binary_major "$path_binary")
  else
    # Name first, probe second: probing the attach wrapper runs it.
    OC_MAJOR=0
  fi
}
# Called without command substitution: it sets OC_MAJOR and V2_PREFIX_MAJOR, and a subshell would drop the latter.
OC_MAJOR=0
detect_opencode_major
export OC_MAJOR
if [ "$OC_MAJOR" = "0" ] && [ "${WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY:-0}" != "1" ]; then
  # Fatal: guessing V1 is how the wrong tree gets reported or repaired. workflow-health-check.ts passes the
  # major it knows; the load-only exemption checks plugin shapes and needs no opencode.
  oc_note=""
  if oc_path_binary="$(command -v opencode 2>/dev/null)" && [ -n "$oc_path_binary" ]; then
    oc_path=$(opencode_resolved_path "$oc_path_binary")
    opencode_names_attach_wrapper "$oc_path_binary" && oc_note="; opencode on PATH resolves to $oc_path, the V2 attach wrapper, which is never used for detection"
  fi
  echo "OPENCODE_MAJOR_UNKNOWN: neither ${V2_OPENCODE_BIN:-the V2 prefix binary} nor opencode on PATH supplied a usable major 2$oc_note; set WORKFLOW_VERIFY_OPENCODE_MAJOR=2" >&2
  exit 2
fi
# V1 is retired (Q184 S1a), so a determinable major 1 refuses here whatever produced it: a forced
# WORKFLOW_VERIFY_OPENCODE_MAJOR=1, a detected V1 binary, or `opencode` on PATH reporting 1. Telling the reader to
# force major 2 would fail on a V1-only host that has no V2 binary to run, so the message points at the V2 rollback
# runbook instead of changing the major. Falsifier for this refusal: module 50 reached with major != 2.
if [ "$OC_MAJOR" = "1" ]; then
  echo "OPENCODE_V1_RETIRED: OpenCode V1 is retired and this verifier runs V2 only, so no V1 check ran; major 1 (forced or detected) is no longer a runnable mode. Roll the V2 stack back instead: docs/upgrades/opencode-v2-operations.md#rollback" >&2
  exit 2
fi
# A declared major 2 is only usable when a real V2 binary backs it, and V2 lives only at the prefix. Prepend the
# prefix when it reports 2; otherwise an auto-detected 2 already name-checked and probed the PATH binary, so leave
# PATH alone without probing it a second time; a forced 2 with no usable prefix refuses instead of running PATH.
if [ "$OC_MAJOR" = "2" ]; then
  if [ "$V2_PREFIX_MAJOR" = "2" ] && [ -n "$V2_PREFIX_BIN_DIR" ]; then
    PATH="$V2_PREFIX_BIN_DIR:$PATH"
    export PATH
  elif [ "${WORKFLOW_VERIFY_OPENCODE_MAJOR:-}" != "2" ]; then
    : # detection already ran the PATH binary; probing it again would execute it twice
  else
    echo "OPENCODE_MAJOR_MISMATCH: major 2 forced but the V2 prefix binary is absent or not V2" >&2
    exit 2
  fi
fi
if [ "$OC_MAJOR" = "2" ]; then
  if [ -z "${WORKFLOW_VERIFY_WORKSPACE:-}" ]; then
    VERIFY_SCRIPT_PATH="${VERIFY_ENTRY_PATH:-$0}"
    WORKSPACE="$(cd "$(dirname "$VERIFY_SCRIPT_PATH")" 2>/dev/null && pwd)"
    if [ -z "$WORKSPACE" ]; then
      echo "V2_WORKSPACE_DERIVATION_FAILED: cannot resolve verifier entry directory: $VERIFY_SCRIPT_PATH" >&2
      exit 2
    fi
    derive_workspace_paths
  fi
  AGENTS_FILE="${WORKFLOW_VERIFY_AGENTS_FILE:-$V2_CONFIG_ROOT/AGENTS.md}"
  RUNTIME_CONFIG_FILE="${WORKFLOW_VERIFY_RUNTIME_CONFIG_FILE:-$V2_CONFIG_ROOT/opencode.json}"
  # V2's live config root is its runtime skills dir; explicit overrides win, while V1 keeps ~/.config/opencode/skills.
  if [ -z "${WORKFLOW_VERIFY_SKILLS_DIR:-}" ]; then
    SKILLS_DIR="$V2_CONFIG_ROOT/skills"
  fi
  echo "   info: V2 workspace=$WORKSPACE agents=$AGENTS_FILE runtime-config=$RUNTIME_CONFIG_FILE"
fi
# V2 loads Systematic's config from the overlay under its own HOME, not from ~/.config/opencode. Point the static validation at it
# (an explicit WORKFLOW_VERIFY override still wins).
if [ "$OC_MAJOR" = "2" ] && [ -z "${WORKFLOW_VERIFY_SYSTEMATIC_CONFIG:-}" ]; then
  SYSTEMATIC_CONFIG="$V2_BASE_DIR/config/home/.config/opencode/systematic.jsonc"
fi
OC_PROBE="$VERIFY_MODULE_DIR/checkers/oc-probe.sh"
# This check reads WORKSPACE, so it runs after V2 selects its own checkout above.
if [ "$RECOVERY_ONLY" -eq 0 ] && [ "${WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY:-0}" != "1" ]; then
  check_embedded_orchestrator_prompt
fi
