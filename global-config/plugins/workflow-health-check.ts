/**
 * workflow-health-check
 *
 * Startup health monitor for the user's global Gentle AI + Systematic workflow.
 *
 * The reviewed verifier (`verify-workflow.sh`) is the source of truth for the
 * setup health check. It currently verifies and, where explicitly safe, repairs:
 *   - Gentle AI v4, mandatory ODD delegation,
 *     the effective user-owned RDD mode/source, successful sync witness,
 *     and telemetry status are verified
 *   - required Systematic v3.18.4+ bundled skills exist in the active install
 *   - DeepSeek V4.1 Flash primary/fallback and multimodal frontend policy is intact
 *   - obsolete duplicate Systematic skill symlinks are removed
 *   - the compact global AGENTS.md router and four recovered skills are present
 *   - the canonical user-owned secure ODD routing override is present,
 *     whether or not sync generated its separate native ODD prose
 *   - user-owned opencode.json and AGENTS.md overlays overwritten by a
 *     Gentle AI sync are restored atomically after timestamped backups while
 *     allowlisted auto-updated plugin version pins, including Systematic and
 *     Magic Context, remain current
 *   - the installed TUI's plugin discovery list is recovered after backup;
 *     TUI-only integrations remain present while overlapping package refs are
 *     synchronized to the auto-updated versions selected by opencode.json
 *   - accidental rollback of systematic.jsonc security/memory/model overlays
 *     and the mapped fallback policy is recovered from reviewed sources
 *   - the gentle-ai skill registry refresh succeeds
 *   - reviewed workflow plugins are mirrored into ~/.config/opencode/plugins
 *   - this plugin pins the exact reviewed verifier digest
 *   - the Systematic routing guard is deployed and the obsolete tiering plugin
 *     remains disabled
 *   - the Astra Sol-upgrade plugin is mirrored and its derived runtime aliases
 *     preserve each eligible Sol agent's tools and effective permission authority
 *   - workflow recipe / requirements / routing invariants remain consistent
 *   - systematic.jsonc covers the current bundled Systematic agent inventory
 *   - the exact configured Magic Context package is materialized in cache
 *   - other Magic Context cache trees are reported but never deleted while
 *     another process or project may still reference them
 *   - OpenCode's resolved Systematic agent model/variant allocation matches
 *     systematic.jsonc, using a recursion-safe neutral runtime probe
 *   - no optional SDD research/verification and no live SDD host operations
 *   - runtime content hashes are certified against a systemd service invocation,
 *     avoiding false restart loops when startup code rewrites unchanged files
 *
 * This plugin runs the verifier once per OpenCode process and injects status into
 * session system prompts only when attention is useful:
 *   - FAILED: the verifier could not establish/repair a healthy setup
 *   - SELF-REPAIRED: the verifier repaired one or more artifacts successfully;
 *     the current OpenCode process may still have pre-repair plugin/skill state,
 *     so the user should restart OpenCode before relying on the repaired setup
 *   - CLEAN: no injected message
 *
 * Recursion guard:
 *   verify-workflow.sh runs `opencode debug config` to inspect the effective
 *   runtime agent configuration. That child OpenCode process loads local plugins,
 *   including this one. The verifier sets WORKFLOW_HEALTH_CHECK_PROBE=1 for the
 *   child process; this plugin must return immediately in that mode or startup
 *   would recurse: OpenCode -> verifier -> OpenCode -> verifier -> ...
 *
 * Integrity:
 *   The SHA256 below pins the exact reviewed verify-workflow.sh artifact. If the
 *   script changes without the pin being updated, this plugin refuses to execute
 *   it and reports a failed health check. Updating the verifier is therefore a
 *   reviewed-pipeline operation:
 *
 *     1. Edit/review verify-workflow.sh.
 *     2. Compute `sha256sum verify-workflow.sh`.
 *     3. Update VERIFY_SCRIPT_SHA256 below.
 *     4. Review this plugin source.
 *     5. Run verify-workflow.sh manually; it mirrors reviewed plugin sources.
 *     6. Restart OpenCode.
 *
 * Persistence:
 *   The reviewed source lives under the workflow_optimisation workspace and is
 *   mirrored to ~/.config/opencode/plugins/workflow-health-check.ts by the
 *   verifier. OpenCode auto-loads local plugins from that directory; no explicit
 *   opencode.json plugin entry is required.
 */

import { execFile } from "child_process"
import { promisify } from "util"

const execFileAsync = promisify(execFile)

const VERIFY_SCRIPT = "/home/james/ai-workspace/workflow_optimisation/verify-workflow.sh"
// Runtime alias equivalence checks probe multiple agents in bounded parallel
// batches; keep the asynchronous startup monitor tolerant of a cold plugin cache.
const VERIFY_TIMEOUT_MS = 300_000

// Pinned sha256 digest of the reviewed verify-workflow.sh. Keep this assignment
// on one line: verify-workflow.sh deliberately parses this source line to confirm
// that the reviewed plugin and verifier are bound to one another.
const VERIFY_SCRIPT_SHA256 = "077b01cb51a41a82ec6e84371470ed21bc9a274d83f15e3e082a5c918920c8ce";

type HealthState = "clean" | "repaired" | "incomplete" | "failed"

interface HealthResult {
  state: HealthState
  tail: string
}

// Module-level cache: run once per OpenCode process. The result is injected on
// subsequent system-prompt transforms, so every session can see a persistent
// failure/repair notice without rerunning the verifier per turn.
let health: HealthResult | null = null
let checkStarted = false

function tailLines(text: string, count = 16): string {
  return text.trim().split("\n").slice(-count).join("\n")
}

async function verifyScriptIntegrity(): Promise<boolean> {
  try {
    const { stdout } = await execFileAsync("sha256sum", [VERIFY_SCRIPT])
    return stdout.trim().split(/\s+/)[0]?.toLowerCase() === VERIFY_SCRIPT_SHA256
  } catch {
    return false
  }
}

async function runHealthCheck(major: "1" | "2"): Promise<void> {
  if (!(await verifyScriptIntegrity())) {
    health = {
      state: "failed",
      tail:
        `verify-workflow.sh does not match the reviewed digest ${VERIFY_SCRIPT_SHA256}; ` +
        "refusing to execute it.",
    }
    console.error(
      "[workflow-health-check] verifier digest mismatch — refusing to execute",
    )
    return
  }

  try {
    const { stdout, stderr } = await execFileAsync("bash", [VERIFY_SCRIPT], {
      timeout: VERIFY_TIMEOUT_MS,
      maxBuffer: 1024 * 1024,
      // State the major this host knows: an undeterminable major is fatal, never guessed as V1.
      env: { ...process.env, WORKFLOW_VERIFY_OPENCODE_MAJOR: major },
    })

    // verify-workflow.sh exits 0 only when every check passes. It explicitly
    // marks the success banner when self-repairs were applied, which lets us
    // distinguish a clean startup from a repaired one without coupling to the
    // individual repair messages.
    const output = [stdout, stderr].filter(Boolean).join("\n").trim()
    const incomplete = output.includes("VERIFICATION_INCOMPLETE")
    const repaired = output.includes(
      "== All checks passed — workflow setup intact (self-repairs applied) ==",
    )

    health = {
      state: incomplete ? "incomplete" : repaired ? "repaired" : "clean",
      tail: tailLines(output),
    }

    if (incomplete) {
      console.warn("[workflow-health-check] VERIFICATION_INCOMPLETE — one or more required checks were skipped")
    } else if (repaired) {
      console.warn(
        "[workflow-health-check] checks passed after self-repair; restart OpenCode to load any repaired plugin/skill state",
      )
    } else {
      console.log("[workflow-health-check] all checks passed")
    }
  } catch (err) {
    const e = err as {
      stdout?: string
      stderr?: string
      message?: string
      code?: string | number
      signal?: string
    }

    const detail = [e.stdout ?? "", e.stderr ?? ""].filter(Boolean).join("\n")
    if (e.code === 3) {
      health = {
        state: "incomplete",
        tail: tailLines(detail),
      }
      console.warn("[workflow-health-check] VERIFICATION_INCOMPLETE — one or more required checks were skipped")
      return
    }

    const fallback = [
      e.message ?? String(err),
      e.code !== undefined ? `exit/code: ${String(e.code)}` : "",
      e.signal ? `signal: ${e.signal}` : "",
    ]
      .filter(Boolean)
      .join("\n")

    health = {
      state: "failed",
      tail: tailLines(detail.trim() || fallback),
    }

    console.error(
      "[workflow-health-check] check failed to complete:",
      e.message ?? err,
    )
  }
}

// Test-only: lets tests set the cached health result. Honoured only in probe mode, where the
// startup check never runs, so it cannot affect a real session.
function testHealthOverride(): HealthResult | undefined {
  if (process.env.WORKFLOW_HEALTH_CHECK_PROBE !== "1") return undefined
  const raw = process.env.WORKFLOW_HEALTH_CHECK_TEST_HEALTH
  if (!raw) return undefined
  try {
    return JSON.parse(raw) as HealthResult
  } catch {
    return undefined
  }
}

function startHealthCheckOnce(major: "1" | "2"): void {
  // Critical recursion guard for verify-workflow.sh's nested
  // `opencode debug config` runtime-resolution probe. The child process must
  // still load the rest of the normal OpenCode/plugin stack so Systematic's
  // effective agent overlays can be inspected; only this health-check launch is
  // suppressed.
  const isProbe = process.env.WORKFLOW_HEALTH_CHECK_PROBE === "1"

  if (!isProbe && !checkStarted) {
    checkStarted = true

    // Keep OpenCode startup responsive. The verifier is local-only; failures
    // are cached and surfaced through subsequent system-prompt transforms.
    void runHealthCheck(major).catch((err) => {
      health = {
        state: "failed",
        tail: tailLines(err instanceof Error ? err.message : String(err)),
      }
      console.error("[workflow-health-check] unexpected error:", err)
    })
  }
}

// The notice injected into the system prompt, or undefined when nothing needs attention.
// One text for both hosts: the V1 hook pushes a string, the V2 hook pushes a text part.
function healthNotice(): string | undefined {
  const current = testHealthOverride() ?? health
  if (!current || current.state === "clean") return undefined

  if (current.state === "incomplete") {
    return [
      "## Workflow health check INCOMPLETE",
      "The verifier completed but skipped one or more required checks, so the workflow cannot be classified as clean.",
      "Verifier tail:",
      "```",
      current.tail,
      "```",
    ].join("\n")
  }

  if (current.state === "repaired") {
    return [
      "## Workflow health check SELF-REPAIRED",
      "The global Gentle AI + Systematic workflow verifier repaired one or more user-owned workflow artifacts during this OpenCode process. The verifier now passes, but this process may still have pre-repair plugin, skill, or routing state loaded in memory.",
      "Tell the user that the workflow self-repaired and recommend restarting OpenCode before relying on the repaired setup. Do not rerun or modify the workflow automatically unless the user asks.",
      "Verifier tail:",
      "```",
      current.tail,
      "```",
    ].join("\n")
  }

  return [
    "## Workflow health check FAILED",
    "The global Gentle AI + Systematic workflow setup has a problem that the startup verifier could not fully repair or validate.",
    `Run \`bash ${VERIFY_SCRIPT}\` and offer the user the result. If RDD is off, re-enable it with \`gentle-ai review mode enable --scope global\`. Do not claim the workflow is healthy until the verifier exits successfully.`,
    "Verifier tail:",
    "```",
    current.tail,
    "```",
  ].join("\n")
}

// OpenCode V1 entry (>= 1.18.29 reads `server` from an object default export).
async function serverV1() {
  startHealthCheckOnce("1")
  return {
    "experimental.chat.system.transform": async (
      _input: unknown,
      output: { system?: string[] },
    ) => {
      const notice = healthNotice()
      if (!notice || !Array.isArray(output.system)) return
      output.system.push(notice)
    },
  }
}

// OpenCode V2 entry: the context hook edits the request's system parts.
async function setupV2(ctx: {
  session: {
    hook: (
      name: "context",
      callback: (event: { system: Array<{ type: "text"; text: string }> }) => void,
    ) => Promise<{ dispose: () => Promise<void> | void }>
  }
}) {
  // The verifier checks and repairs the V1 live config (and runs probes against the V1 binary), so a V2 server must not
  // launch it: inside the nono sandbox it only failed with permission errors on every start, and unsandboxed it would
  // mutate the V1 tree from a V2 session. A V2 mode of the verifier is a separate item (Q44); until then opt in with
  // WORKFLOW_HEALTH_CHECK_V2=1. The notice hook below stays, so a notice from an opted-in check is still shown.
  if (process.env.WORKFLOW_HEALTH_CHECK_V2 === "1") startHealthCheckOnce("2")
  const registration = await ctx.session.hook("context", (event) => {
    const notice = healthNotice()
    if (notice) event.system.push({ type: "text", text: notice })
  })
  return async () => {
    await registration.dispose()
  }
}

// Dual-mode default export (the shape proven on V2 2.2.0 by the B1 probe). Do not add named
// function exports: OpenCode V1 would treat each one as a second plugin.
export default {
  id: "workflow-health-check",
  setup: setupV2,
  server: serverV1,
}
