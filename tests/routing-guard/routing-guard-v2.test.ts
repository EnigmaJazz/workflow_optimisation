// V2 adapter acceptance tests for global-config/plugins/systematic-routing-guard.ts (setup()).
// Facts from the B1 probe (OpenCode V2 2.2.0): tool hooks carry a host-supplied `agent`; the shell/
// task tool is `subagent` with input { agent, description, prompt }; its execute.after result is
// { output: { sessionID }, content: [{ text: '<subagent sessionID="ses_..." ...>' }] };
// session.created events carry only data.sessionID (the parent comes from ctx.session.get);
// the `skill` tool takes { id }, `systematic_skill` takes { name }.
//
// Run ONLY via:  HOME="$(mktemp -d)" bun test tests/routing-guard

import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, spyOn, test } from "bun:test"
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs"
import { homedir, tmpdir } from "node:os"
import { join } from "node:path"
import { makeV2 } from "./v2-harness"

if (!homedir().startsWith(tmpdir()) && !homedir().startsWith("/tmp")) {
  throw new Error(`refusing to run against a real HOME (${homedir()}): use HOME="$(mktemp -d)" bun test tests/routing-guard`)
}

const GUARD = join(import.meta.dir, "..", "..", "global-config", "plugins", "systematic-routing-guard.ts")
const ODD = "workflow-odd-secure"

let root: string
let warnSpy: ReturnType<typeof spyOn>
let guard: any
let v2: ReturnType<typeof makeV2>
let cleanup: () => Promise<void>

const keyRoot = () => join(root, ".local", "share", "opencode", "routing-keys")
const sessionDir = (sid: string) => join(keyRoot(), sid)
const logFile = () => join(root, ".local", "share", "opencode", "logs", "routing-guard.log")
const logText = () => (existsSync(logFile()) ? readFileSync(logFile(), "utf8") : "")
const logCount = (needle: string) => logText().split("\n").filter((l) => l.includes(needle) && !l.includes("workflow key status=")).length
const hasFile = (sid: string, name: string) => existsSync(join(sessionDir(sid), name))

function seedKey(sid: string, skill: string) {
  mkdirSync(sessionDir(sid), { recursive: true })
  const t = Date.now()
  writeFileSync(join(sessionDir(sid), `${skill}.key`), JSON.stringify({ skill, minted_at: t, last_active: t, specialists: [] }))
}

const before = (tool: string, sid: string, input: Record<string, unknown>, agent = "build") =>
  v2.hooks["tool:execute.before"]({ tool, sessionID: sid, agent, id: "c1", messageID: "m1", input })
const after = (tool: string, sid: string, input: Record<string, unknown>, result: unknown, agent = "build") =>
  v2.hooks["tool:execute.after"]({ tool, sessionID: sid, agent, id: "c1", messageID: "m1", input, status: "completed", result })
const subagent = (sid: string, agent: string, description = "do work", extra: Record<string, unknown> = {}) =>
  before("subagent", sid, { agent, description, prompt: "do work", ...extra })
const settle = () => new Promise((r) => setTimeout(r, 60))

beforeAll(() => { warnSpy = spyOn(console, "warn").mockImplementation(() => {}) })
afterAll(() => { warnSpy.mockRestore() })

beforeEach(async () => {
  root = mkdtempSync(join(tmpdir(), "guard-v2-test-"))
  process.env.SYSTEMATIC_ROUTING_GUARD_STATE_ROOT = root
  process.env.SYSTEMATIC_ROUTING_GUARD_MODE = "warn"
  guard = await import(GUARD)
  v2 = makeV2()
  cleanup = await guard.default.setup(v2.ctx)
})

afterEach(async () => {
  await cleanup()
  delete process.env.SYSTEMATIC_ROUTING_GUARD_STATE_ROOT
  delete process.env.SYSTEMATIC_ROUTING_GUARD_MODE
  rmSync(root, { recursive: true, force: true })
})

describe("V2 adapter", () => {
  test("setup registers the prompt, execute.before and execute.after hooks and cleanup disposes them", async () => {
    expect(Object.keys(v2.hooks).sort()).toEqual(["session:prompt", "tool:execute.after", "tool:execute.before"])
    await cleanup()
    expect(v2.disposed()).toBe(3)
    cleanup = async () => {}
  })

  test("a subagent dispatch is gated exactly like a V1 task dispatch (positive control)", async () => {
    seedKey("ses_s1", ODD)
    await subagent("ses_s1", "general")
    expect(logCount(`${ODD} specialist general dispatched before tracker stage artifact exists`)).toBe(1)
    // control: with no key nothing about this specialist is reported
    await subagent("ses_nokey", "general")
    expect(logText()).toContain("ses_s1") // the log is readable, so the absence below is meaningful
    expect(logText()).not.toContain("specialist general dispatched before tracker stage artifact exists (session: ses_nokey")
  })

  test("a qualified Systematic agent name is normalised in place on the V2 input", async () => {
    const input = { agent: "systematic:review:code-reviewer", description: "r", prompt: "r" }
    await before("subagent", "ses_q", input)
    expect(input.agent).toBe("code-reviewer")
  })

  test("the V2 model argument is left alone (V1 stripped it because the V1 task schema had none)", async () => {
    const input = { agent: "general", description: "r", prompt: "r", model: "openai/gpt-5" }
    await before("subagent", "ses_m", input)
    expect(input.model).toBe("openai/gpt-5")
  })

  test("a completed subagent result links the child session to its parent from the structured result", async () => {
    const result = { output: { sessionID: "ses_child1", status: "completed" },
      content: [{ type: "text", text: '<subagent sessionID="ses_child1" state="completed">\nok\n</subagent>' }],
      metadata: { sessionID: "ses_child1" } }
    await after("subagent", "ses_parent", { agent: "general", description: "d", prompt: "p" }, result)
    expect(readFileSync(join(sessionDir("ses_child1"), ".parent"), "utf8")).toBe("ses_parent")
    expect(hasFile("ses_child1", "inherited.key")).toBe(true)
  })

  test("positive control: a result with no session id links nothing", async () => {
    await after("subagent", "ses_parent2", { agent: "general", description: "d", prompt: "p" }, { content: [{ type: "text", text: "no id here" }] })
    expect(existsSync(sessionDir("ses_parent2"))).toBe(false)
    expect(existsSync(sessionDir("ses_child1"))).toBe(false)
  })

  test("a skill load with the V2 { id } input mints the workflow key", async () => {
    await after("skill", "ses_skill", { id: ODD }, { content: [{ type: "text", text: "route instructions" }] })
    expect(hasFile("ses_skill", `${ODD}.key`)).toBe(true)
  })

  test("the systematic_skill { name } input is handled the same way", async () => {
    await after("systematic_skill", "ses_skill2", { name: ODD }, { content: [{ type: "text", text: "route" }] })
    expect(hasFile("ses_skill2", `${ODD}.key`)).toBe(true)
  })

  test("tiny-fix permit flows through V2 events: dispatch, child session.created, child tool hook with the expected agent", async () => {
    await subagent("ses_tf_parent", "systematic-implementer", "[tiny-fix] adjust a constant")
    v2.sessions.set("ses_tf_child", { id: "ses_tf_child", parentID: "ses_tf_parent", location: { directory: "/p" } })
    v2.emit({ type: "session.created", data: { sessionID: "ses_tf_child" } })
    await settle()
    await before("sandbox_write", "ses_tf_child", { path: "a.txt", content: "x" }, "systematic-implementer")
    expect(logCount("tiny-fix permit extended to child session ses_tf_child (parent: ses_tf_parent)")).toBe(1)
  })

  test("positive control: a child whose agent differs from the dispatched writer gets no permit", async () => {
    await subagent("ses_tf_parent2", "systematic-implementer", "[tiny-fix] adjust a constant")
    v2.sessions.set("ses_tf_child2", { id: "ses_tf_child2", parentID: "ses_tf_parent2" })
    v2.emit({ type: "session.created", data: { sessionID: "ses_tf_child2" } })
    await settle()
    await before("sandbox_write", "ses_tf_child2", { path: "a.txt", content: "x" }, "some-other-agent")
    expect(logCount("tiny-fix permit extended to child session ses_tf_child2")).toBe(0)
  })

  test("session.deleted is accepted and an unknown session in session.created does not break the stream", async () => {
    v2.emit({ type: "session.created", data: { sessionID: "ses_unknown" } })
    v2.emit({ type: "session.deleted", data: { sessionID: "ses_unknown" } })
    await settle()
    await expect(subagent("ses_after_events", "general")).resolves.toBeUndefined()
  })

})

describe("a running child inherits its parent's workflow key", () => {
  const child = (sid: string, parentID?: string) => v2.sessions.set(sid, { id: sid, ...(parentID ? { parentID } : {}) })

  test("the first gated call of a running child is linked and not warned", async () => {
    seedKey("ses_live_parent", ODD)
    child("ses_live_child", "ses_live_parent")
    await before("sandbox_bash", "ses_live_child", { argv: ["true"] }, "gentle-ai-worker")
    expect(logCount("ses_live_child")).toBe(0)
    expect(logText()).toContain("workflow key status=valid (session: ses_live_child)")
    expect(readFileSync(join(sessionDir("ses_live_child"), ".parent"), "utf8")).toBe("ses_live_parent")
  })

  test("parallel first calls of a running child are all linked before their check", async () => {
    seedKey("ses_par_parent", ODD)
    child("ses_par_child", "ses_par_parent")
    await Promise.all(["a", "b", "c"].map((x) => before("sandbox_bash", "ses_par_child", { argv: [x] })))
    expect(logCount("ses_par_child")).toBe(0)
    expect(logText()).toContain("workflow key status=valid (session: ses_par_child)")
  })

  test("a running grandchild whose parent made no tool call yet still reaches the root key", async () => {
    seedKey("ses_gr_root", ODD)
    child("ses_gr_mid", "ses_gr_root")
    child("ses_gr_leaf", "ses_gr_mid")
    await before("subagent", "ses_gr_mid", { agent: "general", description: "d", prompt: "p" })
    await before("sandbox_bash", "ses_gr_leaf", { argv: ["true"] })
    expect(logCount("ses_gr_leaf")).toBe(0)
    expect(logText()).toContain("workflow key status=valid (session: ses_gr_leaf)")
  })

  test("positive control: a child of a parent with no key is still warned", async () => {
    child("ses_nk_child", "ses_nk_parent")
    await before("sandbox_bash", "ses_nk_child", { argv: ["true"] })
    expect(logCount("workflow key status: missing")).toBe(1)
  })

  test("a child cannot authorize itself: its own skill load does not replace the parent's key", async () => {
    child("ses_self_child", "ses_self_parent")
    await before("skill", "ses_self_child", { id: ODD })
    await after("skill", "ses_self_child", { id: ODD }, { content: [{ type: "text", text: "route" }] })
    expect(hasFile("ses_self_child", `${ODD}.key`)).toBe(false)
    await before("sandbox_bash", "ses_self_child", { argv: ["true"] })
    expect(logCount("workflow key status: missing")).toBe(1)
  })

  test("a root session is not linked and is still warned without a key", async () => {
    child("ses_plain_root")
    await before("sandbox_bash", "ses_plain_root", { argv: ["true"] })
    expect(existsSync(sessionDir("ses_plain_root"))).toBe(false)
    expect(logCount("workflow key status: missing")).toBe(1)
  })

  test("a failed session lookup does not fail the call and is tried again on the next call", async () => {
    seedKey("ses_retry_parent", ODD)
    await expect(before("sandbox_bash", "ses_retry_child", { argv: ["true"] })).resolves.toBeUndefined()
    expect(logCount("ses_retry_child")).toBe(1)
    child("ses_retry_child", "ses_retry_parent")
    await before("sandbox_bash", "ses_retry_child", { argv: ["true"] })
    expect(logCount("ses_retry_child")).toBe(1)
  })

  test("a lookup that throws synchronously is also tried again", async () => {
    seedKey("ses_sync_parent", ODD)
    child("ses_sync_child", "ses_sync_parent")
    const original = v2.ctx.session.get
    v2.ctx.session.get = (() => { throw new Error("sync failure") }) as typeof original
    try {
      await before("sandbox_bash", "ses_sync_child", { argv: ["true"] })
    } finally {
      v2.ctx.session.get = original
    }
    expect(logCount("ses_sync_child")).toBe(1)
    await before("sandbox_bash", "ses_sync_child", { argv: ["true"] })
    expect(logCount("ses_sync_child")).toBe(1)
  })

  test("a key that a child minted before the link does not count after the link", async () => {
    // The first lookup fails, so the child's skill load mints its own key.
    await before("skill", "ses_early_child", { id: ODD })
    await after("skill", "ses_early_child", { id: ODD }, { content: [{ type: "text", text: "route" }] })
    expect(hasFile("ses_early_child", `${ODD}.key`)).toBe(true)
    child("ses_early_child", "ses_early_parent")
    await before("sandbox_bash", "ses_early_child", { argv: ["true"] })
    expect(logCount("workflow key status: missing")).toBe(1)
  })

  test("a direct key written after the link does not count: only the parent's key does", async () => {
    child("ses_late_child", "ses_late_parent")
    await before("read", "ses_late_child", {})
    expect(hasFile("ses_late_child", "inherited.key")).toBe(true)
    seedKey("ses_late_child", ODD) // a skill load that overlapped the link finishes its write here
    await before("sandbox_bash", "ses_late_child", { argv: ["true"] })
    expect(logCount("workflow key status: missing")).toBe(1)
    // Positive control: the same child is valid when its parent has the key.
    seedKey("ses_late_parent", ODD)
    await before("sandbox_bash", "ses_late_child", { argv: ["true"] })
    expect(logCount("workflow key status: missing")).toBe(1)
    expect(logText()).toContain("workflow key status=valid (session: ses_late_child)")
  })

  test("a hung session lookup delays the session once and never blocks it", async () => {
    process.env.SYSTEMATIC_ROUTING_GUARD_WRITE_TIMEOUT_MS = "150"
    const original = v2.ctx.session.get
    let calls = 0
    v2.ctx.session.get = () => { calls++; return new Promise(() => {}) }
    try {
      await before("sandbox_bash", "ses_hung", { argv: ["true"] })
      const start = Date.now()
      await before("sandbox_bash", "ses_hung", { argv: ["true"] })
      expect(Date.now() - start).toBeLessThan(100)
      expect(calls).toBe(1)
    } finally {
      v2.ctx.session.get = original
      delete process.env.SYSTEMATIC_ROUTING_GUARD_WRITE_TIMEOUT_MS
    }
  })

  test("an unsafe parent id is not linked", async () => {
    child("ses_bad_child", "../../escape")
    await before("sandbox_bash", "ses_bad_child", { argv: ["true"] })
    expect(hasFile("ses_bad_child", ".parent")).toBe(false)
    expect(logCount("workflow key status: missing")).toBe(1)
  })
})

describe("V2 agent-observation log", () => {
  test("each setup instance labels its observation with the V2 hook, and no V1 label appears", async () => {
    process.env.SYSTEMATIC_ROUTING_GUARD_OBSERVE_AGENT_HOOKS = "1"
    try {
      const other = makeV2()
      const stop = await guard.default.setup(other.ctx)
      await other.hooks["tool:execute.before"]({ tool: "read", sessionID: "ses_label", agent: "gentle-orchestrator", input: {} })
      await stop()
      // A second setup instance on the same V2 context (this replaces the former V1 server instance).
      const stopSecond = await guard.default.setup(v2.ctx)
      await v2.hooks["tool:execute.before"]({ tool: "read", sessionID: "ses_label_second", agent: "gentle-orchestrator", input: {} })
      await stopSecond()
    } finally {
      delete process.env.SYSTEMATIC_ROUTING_GUARD_OBSERVE_AGENT_HOOKS
    }
    const lines = logText().split("\n").filter((l) => l.includes("TEMP agent-hook"))
    // Positive controls: both instances wrote an observation line, so the absence below is meaningful.
    expect(lines.some((l) => l.includes("hook=tool.execute.before") && l.includes("session=ses_label "))).toBe(true)
    expect(lines.some((l) => l.includes("hook=tool.execute.before") && l.includes("session=ses_label_second "))).toBe(true)
    expect(lines.some((l) => l.includes("hook=chat.message"))).toBe(false)
  })
})
