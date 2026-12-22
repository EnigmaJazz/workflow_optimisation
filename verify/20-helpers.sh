fail() {
  FAIL_MESSAGES+=("$*")
  echo "   ${C_RED}!! $*${C_RESET}"
  FAIL=1
}

skip() {
  SKIPPED_MESSAGES+=("$*")
  printf '   SKIPPED (V2: %s)\n' "$*"
}

check_embedded_orchestrator_prompt() {
  local output status
  output=$(python3 - "$WORKSPACE" <<'PY'
import json
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
assembler = root / "global-config/prompts/gentle-orchestrator/assemble-orchestrator-prompt.py"
config_path = root / "global-config/opencode.json"
try:
    result = subprocess.run([sys.executable, str(assembler)], cwd=root, capture_output=True, timeout=30)
except subprocess.TimeoutExpired:
    print("ORCHESTRATOR_PROMPT_ASSEMBLER_TIMEOUT: assembler exceeded 30 seconds")
    raise SystemExit(4)
if result.returncode != 0:
    print("ORCHESTRATOR_PROMPT_ASSEMBLER_FAILED: " + result.stderr.decode("utf-8", errors="replace").strip())
    raise SystemExit(1)
try:
    embedded = json.loads(config_path.read_text(encoding="utf-8"))["agent"]["gentle-orchestrator"]["prompt"]
except (OSError, ValueError, KeyError, TypeError) as error:
    print("ORCHESTRATOR_PROMPT_CONFIG_INVALID: " + str(error))
    raise SystemExit(2)
assembled = result.stdout.decode("utf-8")
target = "prompts/gentle-orchestrator/assembled.md"
if embedded != "{file:./%s}" % target:
    print("ORCHESTRATOR_PROMPT_INCLUDE_INVALID: prompt must be exactly {file:./%s}" % target)
    raise SystemExit(5)
prompt_path = config_path.parent / target
if not prompt_path.is_file():
    print("ORCHESTRATOR_PROMPT_FILE_MISSING: " + target)
    raise SystemExit(5)
embedded = prompt_path.read_bytes().decode("utf-8", errors="replace")
if not embedded.strip():
    print("ORCHESTRATOR_PROMPT_FILE_EMPTY: " + target)
    raise SystemExit(5)
def matches(prompt):
    return prompt == assembled
if not matches(assembled):
    print("ORCHESTRATOR_PROMPT_EQUALITY_CONTROL_FAILED: identical prompts did not match")
    raise SystemExit(3)
mutated = assembled + "\nCONTROL: mutated embedded prompt\n"
if matches(mutated):
    print("ORCHESTRATOR_PROMPT_INEQUALITY_CONTROL_FAILED: mutated prompt matched")
    raise SystemExit(3)
if not matches(embedded):
    print("ORCHESTRATOR_PROMPT_ASSEMBLER_DRIFT: assembled.md differs from assembler output; run the assembler with --write")
    raise SystemExit(5)
PY
  2>&1)
  status=$?
  if [ "$status" -eq 0 ]; then
    echo "   ok: included orchestrator prompt matches assembler output; equality controls pass"
  else
    fail "$output"
  fi
}
if [ "$RECOVERY_ONLY" -eq 0 ] && [ "${WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY:-0}" != "1" ]; then
  check_embedded_orchestrator_prompt
fi

plugin_check_failure() {
  local failure_policy="$1"
  shift
  if [ "$failure_policy" = advisory ]; then
    echo "   !! advisory: $*"
  else
    fail "$@"
  fi
}

check_plugin_loads() {
  local plugin_dir="${1:-$PLUGINS_DIR}" mode="${2:-factory}" failure_policy="${3:-fatal}"
  local scratch_dir plugin output status file_policy tracked checked=0
  # The one tracked-name list: the probe reads PLUGIN_LOAD_CHECK_TRACKED, not its own copy.
  local tracked_names=" astra-sol-upgrade.ts systematic-routing-guard.ts workflow-health-check.ts "
  plugin_dir=$(cd "$plugin_dir" 2>/dev/null && pwd) || {
    plugin_check_failure "$failure_policy" "deployed plugin directory is unavailable: $plugin_dir"
    return
  }
  if ! command_exists bun || ! command_exists timeout; then
    plugin_check_failure "$failure_policy" "cannot load-check deployed plugins: bun and timeout are required"
    return
  fi
  scratch_dir=$(mktemp -d "${TMPDIR:-/tmp}/workflow-plugin-load.XXXXXX") || {
    plugin_check_failure "$failure_policy" "cannot create scratch directory for deployed plugin load checks"
    return
  }
  # Tracked plugins are V2-only since Q184 S2: they must export a callable `setup`, and any own
  # `server` property on the default export is a tracked shape failure (exit 6). The probe calls setup with a stub context, requires at
  # least one registered hook (agent.transform counts), requires cleanup to dispose every registered
  # handle, and writes its success marker to $PLUGIN_LOAD_CHECK_MARKER (not stdout) only after that.
  # V1 shapes remain valid only for untracked plugins. A missing setup and a present server are
  # separate tracked diagnostics under exit 6.
  for plugin in "$plugin_dir"/*.ts "$plugin_dir"/*.js; do
    [ -f "$plugin" ] || continue
    case "${plugin##*/}" in
      *.bak*|*.disabled) continue ;;
    esac
    checked=$((checked + 1))
    # A per-file failure uses the caller's policy only for a tracked plugin; an untracked one is advisory.
    tracked=0 file_policy=advisory
    if [[ "$tracked_names" == *" ${plugin##*/} "* ]]; then tracked=1 file_policy="$failure_policy"; fi
    marker="$scratch_dir/plugin-load-check.marker"
    rm -f "$marker"
    output=$(cd "$scratch_dir" && PLUGIN_LOAD_CHECK_MARKER="$marker" SYSTEMATIC_ROUTING_GUARD_STATE_ROOT="$scratch_dir" WORKFLOW_HEALTH_CHECK_PROBE=1 PLUGIN_LOAD_CHECK_PATH="$plugin" PLUGIN_LOAD_CHECK_TRACKED="$tracked" PLUGIN_LOAD_CHECK_MODE="$mode" timeout 8s bun --no-install -e '
const path = process.env.PLUGIN_LOAD_CHECK_PATH
const knownHooks = new Set(["event", "chat.message", "chat.params", "chat.headers", "permission.ask", "shell.env", "tool.definition", "tool", "tool.execute.before", "tool.execute.after", "auth", "provider", "command.execute.before", "config", "dispose", "experimental.chat.messages.transform", "experimental.session.compacting", "experimental.compaction.autocontinue", "experimental.chat.system.transform", "experimental.text.complete"])
const v2Hooks = new Set(["session.hook", "tool.hook", "agent.transform"])
const tracked = process.env.PLUGIN_LOAD_CHECK_TRACKED === "1"
const reportOnly = (message, code) => {
  if (tracked) { console.error(message + ": " + path); process.exit(code) }
  console.log("PLUGIN_LOAD_REPORT_ONLY: " + message + ": " + path); process.exit(0)
}
let mod
try { mod = await import(path) } catch (error) { console.error("plugin import failed: " + String(error)); process.exit(3) }
const dual = mod.default && typeof mod.default === "object" ? mod.default : null
const functionExports = Object.entries(mod).filter(([, value]) => typeof value === "function").map(([name]) => name)
const namedFactories = Object.entries(mod).filter(([name, value]) => /Plugin/.test(name) && typeof value === "function")
const factoryNames = [...(typeof mod.default === "function" ? ["default"] : []), ...namedFactories.map(([name]) => name)]
const unexpectedFunctionExports = functionExports.filter((name) => !factoryNames.includes(name))
const idFailure = dual && (typeof dual.id !== "string" || !dual.id) ? "dual-mode default export needs a string id" : null
const mixedFailure = dual && namedFactories.length ? "dual-mode default export must not be combined with named Plugin factory exports" : null
const extraFailure = unexpectedFunctionExports.length ? "unexpected function-valued plugin exports: " + unexpectedFunctionExports.join(", ") : null
const ambiguousFailure = namedFactories.length > 1 ? "ambiguous named Plugin factory exports: " + namedFactories.map(([name]) => name).join(", ") : null
const setupMissing = tracked && !(dual && typeof dual.setup === "function") ? "tracked plugin default export needs a callable setup" : null
const serverPresent = tracked && mod.default != null && Object.prototype.hasOwnProperty.call(mod.default, "server") ? "tracked plugin default export must not have own property server" : null
const shapeFailure = idFailure ?? mixedFailure ?? extraFailure ?? ambiguousFailure ?? setupMissing ?? serverPresent
if (shapeFailure) reportOnly(shapeFailure, 6)
if (process.env.PLUGIN_LOAD_CHECK_MODE === "import") { console.log("plugin import succeeded"); process.exit(0) }
const stubContext = () => {
  const hooks = []
  const handles = []
  const record = (name) => { hooks.push(name); const handle = { name, disposed: false, dispose: async () => { handle.disposed = true } }; handles.push(handle); return handle }
  let wake = null
  const context = {
    session: { hook: async (name) => record("session.hook:" + name), get: async () => undefined },
    tool: { hook: async (name) => record("tool.hook:" + name) },
    agent: { transform: async () => record("agent.transform"), list: async () => ({ data: [] }), reload: async () => {} },
    event: { subscribe: () => { hooks.push("event.subscribe"); return { [Symbol.asyncIterator]() { return {
      next: () => new Promise((resolve) => { wake = () => resolve({ done: true }) }),
      return: async () => { wake?.(); return { done: true } },
    } } } } },
  }
  return { hooks, handles, context }
}
if (dual && typeof dual.setup === "function") {
  const stub = stubContext()
  let cleanup
  try { cleanup = await dual.setup(stub.context) } catch (error) {
    if (tracked) { console.error("tracked plugin setup threw: " + String(error) + ": " + path); process.exit(5) }
    console.log("PLUGIN_LOAD_WARNING: setup threw (non-fatal): " + String(error) + ": " + path); process.exit(0)
  }
  const hooks = stub.handles.filter((handle) => !handle.disposed).map((handle) => handle.name).filter((name) => v2Hooks.has(name.split(":")[0]))
  if (!hooks.length) reportOnly("setup registered no recognized hook: default.setup", 5)
  if (typeof cleanup !== "function") reportOnly("setup did not return a cleanup function: default.setup", 5)
  try { await cleanup() } catch (error) {
    if (tracked) { console.error("tracked plugin dispose failed: " + String(error) + ": " + path); process.exit(5) }
    console.log("PLUGIN_LOAD_WARNING: dispose threw (non-fatal): " + String(error) + ": " + path); process.exit(0)
  }
  const undisposed = stub.handles.filter((handle) => !handle.disposed).map((handle) => handle.name)
  if (undisposed.length) reportOnly("cleanup left registered handles undisposed: " + undisposed.join(", "), 5)
  console.log("plugin setup invoked: default.setup; recognized hooks: " + hooks.join(", ") + "; dispose completed")
  const { writeFileSync } = await import("node:fs")
  writeFileSync(process.env.PLUGIN_LOAD_CHECK_MARKER, "dispose completed\n")
  process.exit(0)
}
const factory = typeof mod.default === "function" ? ["default", mod.default] : dual && typeof dual.server === "function" ? ["default.server", dual.server.bind(dual)] : namedFactories.length === 1 ? namedFactories[0] : null
if (!factory) reportOnly(namedFactories.length > 1 ? "ambiguous named Plugin factory exports: " + namedFactories.map(([name]) => name).join(", ") : "no default or named Plugin factory export", 4)
try {
  const result = await factory[1]({})
  const hooks = result && typeof result === "object" ? [...knownHooks].filter((key) => Object.prototype.hasOwnProperty.call(result, key)) : []
  if (!hooks.length) reportOnly("factory returned no recognized hooks: " + factory[0], 5)
  console.log("plugin factory invoked: " + factory[0] + "; recognized hooks: " + hooks.join(", "))
} catch (error) {
  console.log("PLUGIN_LOAD_WARNING: factory threw (non-fatal): " + factory[0] + ": " + String(error))
}' 2>&1)
    status=$?
    # A tracked factory probe that exits 0 passes only when the probe wrote the post-dispose marker file.
    if [ "$status" -eq 0 ] && [ "$mode" = factory ] && [ "$tracked" -eq 1 ] && [ "$(cat "$marker" 2>/dev/null)" != "dispose completed" ]; then status=7; fi
    if [ "$status" -eq 0 ]; then
      case "$output" in
        PLUGIN_LOAD_WARNING:*|PLUGIN_LOAD_REPORT_ONLY:*) echo "   !! ${plugin##*/}: $output" ;;
        *) echo "   OK plugin ${mode}: ${plugin##*/}${output:+ — $output}" ;;
      esac
      continue
    fi
    if [ "$status" -eq 124 ]; then
      plugin_check_failure "$file_policy" "plugin load timed out: $plugin"
      continue
    fi
    plugin_check_failure "$file_policy" "plugin load check failed: $plugin (exit $status): $output"
  done
  rm -rf "$scratch_dir"
  if [ "$checked" -eq 0 ]; then
    plugin_check_failure "$failure_policy" "plugin load check found no plugin files under $plugin_dir"
  fi
}

repair_note() {
  echo "   !! $*"
  AUTO_REPAIRED=1
}

command_exists() {
  command -v "$1" >/dev/null 2>&1
}

sha256_file() {
  sha256sum "$1" 2>/dev/null | awk '{print $1}'
}

read_verify_script_pin() {
  local path="$1"
  python3 - "$path" <<'PY_VERIFY_PIN'
from pathlib import Path
import re
import sys

path = Path(sys.argv[1])
try:
    text = path.read_text(encoding="utf-8")
except Exception:
    raise SystemExit(1)

# Accept normal TypeScript formatting, including line breaks around '=' and the
# quoted digest. Require a real const assignment ending in ';' so comments or
# documentation examples cannot satisfy the verifier accidentally.
match = re.search(
    r'''\bconst\s+VERIFY_SCRIPT_SHA256\s*=\s*(["'])(([0-9a-fA-F]{64}))\1\s*;''',
    text,
    flags=re.MULTILINE,
)
if not match:
    raise SystemExit(1)
print(match.group(2).lower())
PY_VERIFY_PIN
}

if [ "$RECOVERY_ONLY" -eq 0 ]; then
  plugin_mode=import
  if [ "${WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY:-0}" = "1" ]; then
    plugin_mode="${WORKFLOW_VERIFY_PLUGIN_LOAD_MODE:-import}"
  fi
  # These pre-mirror bytes may be stale but repairable, so this import probe is advisory only.
  check_plugin_loads "${WORKFLOW_VERIFY_PLUGIN_LOAD_DIR:-$PLUGINS_DIR}" "$plugin_mode" advisory
fi
if [ "${WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY:-0}" = "1" ]; then
  [ "$FAIL" -eq 0 ] && exit 0
  exit 1
fi

