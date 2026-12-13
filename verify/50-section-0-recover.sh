echo "== Workflow setup health check =="

# --- 0. V2 generated config root drift check ---
echo "--- 0. User-owned configuration recovery ---"
# V2 mode (Q44): V2 does not run the V1 files, so this section checks only its generated config root. That root comes
# from global-config through derive-v2-config.py, so check it read-only against a derive dry run; drift is reported,
# the owner re-applies it.
if [ "${OC_MAJOR:-0}" = "2" ]; then
  V2_CONFIG_CHECK=$(python3 "$VERIFY_MODULE_DIR/checkers/v2-config-check.py" "$WORKSPACE" "$V2_SANDBOX_REPO" "$V2_CONFIG_ROOT" 2>&1)
  case "$V2_CONFIG_CHECK" in
    clean$'\t'*)
      echo "   ok: ${V2_CONFIG_CHECK#*$'\t'}"
      ;;
    error$'\t'*)
      fail "V2_CONFIG_ROOT_DRIFT: ${V2_CONFIG_CHECK#*$'\t'}"
      ;;
    *)
      fail "V2_CONFIG_ROOT_DRIFT: unexpected result ${V2_CONFIG_CHECK:-<empty>}"
      ;;
  esac
  # Q184 S2: the V2 generated plugins must load as V2-only (callable setup, no server). This is the
  # enforcing site on V2; recovery-only mode stays probe-free.
  if [ "$RECOVERY_ONLY" -eq 0 ]; then
    # Q179 U2: source-to-live version drift. Advisory only: never changes FAIL or the recovery outcome.
    if [ ! -f "$VERIFY_MODULE_DIR/checkers/v2-version-drift.py" ]; then
      echo "   advisory: version drift check is not present"
    fi
    if [ -f "$VERIFY_MODULE_DIR/checkers/v2-version-drift.py" ]; then
      V2_VERSION_DRIFT=$(python3 -B "$VERIFY_MODULE_DIR/checkers/v2-version-drift.py" \
        --source "${OPENCODE_CONFIG_SOURCE:-$WORKSPACE/global-config/opencode.json}" \
        --live "$V2_CONFIG_ROOT/opencode.json" \
        --expected "$VERIFY_MODULE_DIR/checkers/v2-expected-versions.json" \
        --opencode "${V2_BASE_DIR:-/home/james/.local/share/opencode-v2}/prefix/node_modules/.bin/opencode2" \
        --gentle-ai "${WORKFLOW_VERIFY_GENTLE_AI_BIN:-/home/linuxbrew/.linuxbrew/bin/gentle-ai}" 2>&1)
      while IFS= read -r v2_version_line; do
        [ -n "$v2_version_line" ] && echo "   advisory: $v2_version_line"
      done <<< "$V2_VERSION_DRIFT"
    fi
    check_plugin_loads "$V2_CONFIG_ROOT/plugins" factory fatal
  fi
fi

# Muse and pre-V4.1 DeepSeek models are retired. Grep the config this run actually loads: on V2 that is the
# generated runtime file, and the V1 opencode.json is not what V2 reads, so checking it passes vacuously.
for MODEL_CONFIG in \
  "$RUNTIME_CONFIG_FILE" "$OPENCODE_CONFIG_SOURCE" \
  "$SYSTEMATIC_CONFIG" "$SYSTEMATIC_CONFIG_SOURCE"; do
  if [ -f "$MODEL_CONFIG" ] && grep -Eq -- 'muse-spark-1\.2-contributor|deepseek-v4-pro' "$MODEL_CONFIG" 2>/dev/null; then
    fail "RETIRED_MUSE_OR_DEEPSEEK_MODEL_REFERENCE: $MODEL_CONFIG"
  fi
done

if [ "$RECOVERY_ONLY" -eq 1 ]; then
  if [ "$FAIL" -ne 0 ]; then
    echo
    echo "== Config recovery failed — see messages above =="
    exit 1
  fi
  echo
  if [ "$AUTO_REPAIRED" -ne 0 ]; then
    echo "== Config recovery complete — restart OpenCode before use =="
  else
    echo "== Config recovery not needed — reviewed overlays are current =="
  fi
  exit 0
fi

