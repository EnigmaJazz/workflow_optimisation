# --- 8. systematic.jsonc inventory / overlay integrity ---
echo "--- 8. Systematic config inventory ---"
if [ -z "$ACTIVE_ROOT" ] || [ ! -d "$ACTIVE_AGENTS" ]; then
  fail "active Systematic agents directory unavailable; config inventory check skipped"
  STATIC_SYSTEMATIC_OK=0
elif [ ! -f "$SYSTEMATIC_CONFIG" ]; then
  fail "Systematic config missing: $SYSTEMATIC_CONFIG"
  STATIC_SYSTEMATIC_OK=0
else
  JS_RUNTIME=""
  if command_exists node; then
    JS_RUNTIME="node"
  elif command_exists bun; then
    JS_RUNTIME="bun"
  else
    fail "neither node nor bun is available for JSONC validation"
    STATIC_SYSTEMATIC_OK=0
  fi

  if [ -n "$JS_RUNTIME" ]; then
    if SYSTEMATIC_NODE_MODULES="$SYSTEMATIC_NODE_MODULES" "$JS_RUNTIME" "$SYSTEMATIC_CHECKER" "$SYSTEMATIC_CONFIG" "$ACTIVE_AGENTS"; then
      :
    else
      fail "systematic.jsonc inventory/overlay validation failed"
      STATIC_SYSTEMATIC_OK=0
    fi
  fi
fi

# --- 9. Runtime agent registration/models/tools + GGA fallback policy ---
echo "--- 9. OpenCode runtime agents + GGA fallback policy ---"
if [ "$STATIC_SYSTEMATIC_OK" -ne 1 ]; then
  fail "runtime agent checks skipped because static Systematic config validation failed"
elif [ "$CAN_RUNTIME_PROBE" -ne 1 ]; then
  fail "runtime agent checks skipped because the health-plugin recursion guard/digest binding is not ready"
elif ! command_exists opencode; then
  fail "opencode executable not found; runtime agent checks skipped"
else
  LIST_STATUS=0
  (
    cd "$AGENT_PROBE_CWD" || exit 1
    export WORKFLOW_HEALTH_CHECK_PROBE=1 SYSTEMATIC_ROUTING_GUARD_MODE=off
    if [ "${OC_MAJOR:-0}" = "2" ]; then
      # V2 has no `agent list` or `debug agent <name>`: one `debug agents` call, rewritten into the V1 shapes.
      V2_AGENTS_RAW="$TMP_DIR/opencode-v2-debug-agents.json"
      if ! timeout 120s bash "$OC_PROBE" debug agents >"$V2_AGENTS_RAW" 2>"$AGENT_LIST_STDERR"; then
        echo "v2-agents-shim: \`debug agents\` exited non-zero" >>"$AGENT_LIST_STDERR"
        exit 1
      fi
      "${JS_RUNTIME:-node}" "$VERIFY_MODULE_DIR/checkers/v2-agents-shim.cjs" "$AGENT_LIST_OUT" "$DEBUG_AGENT_DIR" <"$V2_AGENTS_RAW" 2>>"$AGENT_LIST_STDERR"
    else
      timeout 45s bash "$OC_PROBE" agent list >"$AGENT_LIST_OUT" 2>"$AGENT_LIST_STDERR"
    fi
  ) || LIST_STATUS=$?

  if [ "$LIST_STATUS" -ne 0 ]; then
    fail "opencode agent list probe failed (exit $LIST_STATUS)"
    if [ "$LIST_STATUS" -eq 124 ]; then
      echo "   info: agent registration exceeded the 45-second cold-start budget; inspect plugin-load errors and retry from a warm cache"
    fi
    tail -12 "$AGENT_LIST_STDERR" 2>/dev/null | sed 's/^/      /'
  else
    # Every agent the embedded runtime checker reads via readDebug must be probed
    # here: github-scoped agents and the Systematic baseline reviewers. A missing
    # probe fails section 9.
    PROBE_NAMES=(
      gentle-orchestrator stage-review general explore
      frontend-dev frontend-dev-premium frontend-dev-premium-astra
      jd-judge-a jd-judge-b
      review-risk review-readability review-reliability review-resilience review-refuter review-validator
      asi-review-risk asi-review-resilience asi-review-readability asi-review-reliability asi-review-refuter asi-review-validator
      correctness-reviewer testing-reviewer project-standards-reviewer repo-research-analyst adversarial-document-reviewer
      adversarial-document-reviewer-astra adversarial-reviewer adversarial-reviewer-astra
      security-reviewer security-reviewer-astra security-lens-reviewer security-lens-reviewer-astra
      api-contract-reviewer architecture-strategist reliability-reviewer
      data-migrations-reviewer deployment-verification-agent feasibility-reviewer design-iterator
    )
    while IFS= read -r listed; do
      # Probe every agent the runtime registers, so the probe set cannot drift
      # from the agents the runtime checker reads via readDebug.
      if [[ "$listed" =~ ^([^[:space:]]+)[[:space:]]+\((primary|subagent|all)\)$ ]]; then
        PROBE_NAMES+=("${BASH_REMATCH[1]}")
      fi
    done < "$AGENT_LIST_OUT"
    while IFS= read -r md; do
      [ -f "$md" ] || continue
      base=$(basename "$md" .md)
      [ "${base,,}" = "readme" ] && continue
      tools_line=$(sed -nE 's/^tools:[[:space:]]*(.*)$/\1/ip' "$md" | head -1)
      if printf '%s' "$tools_line" | grep -qiE '(^|,)[[:space:]]*(Edit|Write)([[:space:]]*,|$)'; then
        PROBE_NAMES+=("$base")
      fi
    done < <(find "$ACTIVE_AGENTS" -mindepth 1 -maxdepth 2 -type f -name '*.md' -print 2>/dev/null)

    UNIQUE_PROBES=()
    declare -A SEEN_PROBE=()
    for name in "${PROBE_NAMES[@]}"; do
      if [ -z "${SEEN_PROBE[$name]+x}" ]; then
        UNIQUE_PROBES+=("$name")
        SEEN_PROBE[$name]=1
      fi
    done

    MAX_PARALLEL=4
    RUNNING=0
    # The embedded runtime checker reads agents by name. Literal readDebug(...)
    # targets plus its agent-name arrays are extracted here and must all be in
    # the probe set. Runtime-derived targets (astra aliases, Systematic
    # inventory mutators) are covered because every registered agent is probed
    # above. The guard fails closed if the extraction itself goes stale.
    CHECKER_AGENT_REFS="$(
      {
        grep -oE 'readDebug\("[^"]+"\)' "$RUNTIME_AGENT_CHECKER" 2>/dev/null
        grep -oE '(githubReaderNames|githubBlockedNames|gga)=\[[^]]*\]' "$RUNTIME_AGENT_CHECKER" 2>/dev/null
      } | grep -oE '"[a-z][a-z0-9-]*"' | tr -d '"' | sort -u
    )"
    if [ -z "$CHECKER_AGENT_REFS" ]; then
      fail "PROBE_LIST_AGENT_EXTRACTION_EMPTY: no checker agent references found in $RUNTIME_AGENT_CHECKER"
    fi
    while IFS= read -r checker_agent; do
      [ -n "$checker_agent" ] || continue
      if [ -z "${SEEN_PROBE[$checker_agent]+x}" ]; then
        fail "PROBE_LIST_MISSING_CHECKER_AGENT: ${checker_agent} is read by the runtime checker but never probed"
      fi
    done <<< "$CHECKER_AGENT_REFS"
    for name in "${UNIQUE_PROBES[@]}"; do
      [ "${OC_MAJOR:-0}" = "2" ] && break # V2: the shim already wrote every agent's debug files
      (
        cd "$AGENT_PROBE_CWD" || exit 1
        status=0
        WORKFLOW_HEALTH_CHECK_PROBE=1 \
        SYSTEMATIC_ROUTING_GUARD_MODE=off \
        timeout 15s bash "$OC_PROBE" debug agent "$name" \
          >"$DEBUG_AGENT_DIR/$name.json" 2>"$DEBUG_AGENT_DIR/$name.stderr" || status=$?
        printf '%s\n' "$status" >"$DEBUG_AGENT_DIR/$name.status"
      ) &
      RUNNING=$((RUNNING + 1))
      if [ "$RUNNING" -ge "$MAX_PARALLEL" ]; then
        wait -n || true
        RUNNING=$((RUNNING - 1))
      fi
    done
    wait || true

    PROBE_FAILURE=0
    for name in "${UNIQUE_PROBES[@]}"; do
      status=$(cat "$DEBUG_AGENT_DIR/$name.status" 2>/dev/null || printf 'missing')
      if [ "$status" = "missing" ] && [ "${OC_MAJOR:-0}" = "2" ]; then
        echo "   !! agent $name is not registered by OpenCode V2 (absent from \`debug agents\`)"
        PROBE_FAILURE=1
      elif [ "$status" != "0" ]; then
        echo "   !! opencode debug agent $name failed (status $status)"
        tail -8 "$DEBUG_AGENT_DIR/$name.stderr" 2>/dev/null | sed 's/^/      /'
        PROBE_FAILURE=1
      elif grep -qiE 'level=ERROR|failed to load plugin' "$DEBUG_AGENT_DIR/$name.stderr" 2>/dev/null; then
        echo "   !! opencode debug agent $name reported plugin-load error(s)"
        grep -iE 'level=ERROR|failed to load plugin' "$DEBUG_AGENT_DIR/$name.stderr" | tail -6 | sed 's/^/      /'
        PROBE_FAILURE=1
      fi
    done

    if [ "$PROBE_FAILURE" -ne 0 ]; then
      fail "one or more per-agent runtime probes failed"
    else
      RUNTIME_CHECK_CONFIG="$RUNTIME_CONFIG_FILE"
      if [ "${OC_MAJOR:-0}" = "2" ]; then
        if ! python3 "$VERIFY_MODULE_DIR/checkers/v2-runtime-config.py" "$RUNTIME_CONFIG_FILE" >/dev/null 2>"$TMP_DIR/v2-runtime-config-notes"; then
          sed 's/^/   info: /' "$TMP_DIR/v2-runtime-config-notes"
          fail "V2_RUNTIME_CONFIG_INVALID"
        else
          sed 's/^/   info: /' "$TMP_DIR/v2-runtime-config-notes"
        fi
        # Q90-D1: the prompt V2 resolved from the include is the assembled text.
        if python3 "$VERIFY_MODULE_DIR/checkers/check-orchestrator-prompt-v2.py" "$DEBUG_AGENT_DIR/gentle-orchestrator.json" \
        "$WORKSPACE/global-config/prompts/gentle-orchestrator/assembled.md"; then
          :
        else
          fail "ORCHESTRATOR_PROMPT_V2_CHECK_FAILED"
        fi
        # Q90-D1 U2: the skills that prompt tells the model to load are live and equal the source.
        if python3 "$VERIFY_MODULE_DIR/checkers/check-orchestrator-skills-v2.py" "$WORKSPACE/global-config/prompts/gentle-orchestrator/assembled.md" \
        "$ROUTER_SKILLS_SOURCE" "$SKILLS_DIR"; then
          :
        else
          fail "ORCHESTRATOR_SKILLS_V2_CHECK_FAILED"
        fi
        # Q182 U1b: the writer-dispatcher allowlist, family pairs and retired-agent
        # sweep run on V2 from the shared checker functions.
        if "${JS_RUNTIME:-node}" "$VERIFY_MODULE_DIR/checkers/check-q182-v2.cjs" "$RUNTIME_CONFIG_FILE" \
        "$FALLBACK_POLICY_SOURCE" "$VERIFY_MODULE_DIR/checkers/check-runtime-agents.cjs" "$DEBUG_AGENT_DIR"; then
          :
        else
          fail "Q182_V2_POLICY_CHECK_FAILED"
        fi
        # Q102 R1a: stage-review task denies (plugin agents included), host_stage_*
        # scoping, surface lockdown, noFallbackAgents and non-Astra checks on V2.
        if "${JS_RUNTIME:-node}" "$VERIFY_MODULE_DIR/checkers/check-stage-review-v2.cjs" "$RUNTIME_CONFIG_FILE" \
        "$FALLBACK_POLICY_SOURCE" "$VERIFY_MODULE_DIR/checkers/check-runtime-agents.cjs" "$DEBUG_AGENT_DIR"; then
          :
        else
          fail "STAGE_REVIEW_V2_POLICY_CHECK_FAILED"
        fi
        # R3 U4: read-only Engram MCP, codemode, global denies, reader set and write blocks on V2.
        if "${JS_RUNTIME:-node}" "$VERIFY_MODULE_DIR/checkers/check-engram-v2.cjs" "$RUNTIME_CONFIG_FILE" \
        "$FALLBACK_POLICY_SOURCE" "$VERIFY_MODULE_DIR/checkers/check-runtime-agents.cjs" "$DEBUG_AGENT_DIR"; then
          :
        else
          fail "ENGRAM_V2_POLICY_CHECK_FAILED"
        fi
        skip "SECTION_9_RUNTIME_AGENT_CHECKER_NOT_RUN; the V1 checker is not V2-identity-safe (it rejects the -astra aliases and Systematic access mirrors derive-v2-config.py materialises, and entry erasure would hide identity-keyed grants); model/tool/GGA fallback coverage deferred to Q130"
      else
        if SYSTEMATIC_NODE_MODULES="$SYSTEMATIC_NODE_MODULES" "$JS_RUNTIME" "$RUNTIME_AGENT_CHECKER" \
        "$SYSTEMATIC_CONFIG" "$ACTIVE_AGENTS" "$AGENT_LIST_OUT" "$DEBUG_AGENT_DIR" "$RUNTIME_CHECK_CONFIG" \
        "$FALLBACK_POLICY_SOURCE" "$WORKSPACE"; then
          echo "   ok: runtime agent registration/model/tool and GGA fallback checks passed"
        else
          fail "OpenCode runtime agent registration/model/tool or GGA fallback policy check failed"
        fi
      fi
    fi
  fi
fi

