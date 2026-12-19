/**
 * astra-sol-upgrade
 *
 * Creates hidden, per-dispatch Astra aliases for every non-implementation
 * subagent whose fully resolved OpenCode model is GPT-6 Sol. Because this
 * local plugin loads after configured npm plugins, aliases inherit the live
 * Gentle AI/Systematic prompt, tools, permissions, and mode rather than copying
 * plugin-owned agent definitions.
 *
 * V2-only (Q184 S2): OpenCode V1 is retired, so this file exports `setup` only.
 * The V1 `config` hook is gone; the alias rule is unchanged.
 */

const SOL_MODEL = "openai/gpt-6.2-sol"
const ASTRA_MODEL = "openai/gpt-6.2-astra"
const ASTRA_VARIANT = "xhigh"
const ASTRA_SUFFIX = "-astra"
const MISSING_ORCHESTRATOR_MESSAGE = "astra-sol-upgrade: gentle-orchestrator is missing"

function normalizeModel(value: unknown): string | undefined {
  if (typeof value === "string") return value
  if (!value || typeof value !== "object" || Array.isArray(value)) return undefined

  const model = value as Record<string, unknown>
  const providerID = model.providerID ?? model.providerId
  // The V2 agent model is { providerID, id, variant? }; the V1 modelID spelling is not read.
  const modelID = model.id
  return typeof providerID === "string" && typeof modelID === "string"
    ? `${providerID}/${modelID}`
    : undefined
}

function isImplementationRoute(name: string): boolean {
  return (
    name === "general" ||
    name === "jd-fix-agent" ||
    name === "design-iterator" ||
    name === "bug-reproduction-validator" ||
    name === "pr-comment-resolver" ||
    name === "systematic-implementer" ||
    /(^|-)apply($|-)/.test(name) ||
    /(^|-)implement(er|ation)?($|-)/.test(name)
  )
}

// Native review actors are read-only relay lanes; an Astra upgrade of one is never wanted.
function isReviewActor(name: string): boolean {
  return /^(asi-)?review-(risk|resilience|readability|reliability|refuter|validator)$/.test(name)
}

// V2 agent shape (B1 probe, OpenCode 2.2.0): { id, name, model?: { providerID, id, variant? },
// mode, hidden, description?, permissions: [{ action, resource, effect }] } with ordered rules.
//
// V2 differences that shape this adapter (all observed on 2.2.0):
//  - the editor inside ctx.agent.transform holds only built-in agents; agents defined in config are
//    layered on afterwards, so the full list comes from ctx.agent.list() ({ location, data });
//  - editor.update(id, fn) on an unknown id creates the agent, and ctx.agent.reload() re-runs the
//    transform;
//  - a plugin cannot amend a config-defined agent's permissions, so the orchestrator's right to
//    dispatch the aliases is a static rule in config: { action: "subagent", resource: "*-astra",
//    effect: "allow" } (queue Q43), not something this plugin adds.
type AgentV2 = {
  id: string
  name?: string
  mode?: string
  hidden?: boolean
  description?: string
  model?: unknown
  permissions: Array<{ action: string; resource: string; effect: string }>
  [key: string]: unknown
}

type AgentEditorV2 = {
  update: (id: string, update: (agent: AgentV2) => void) => void
}

type AgentDomainV2 = {
  transform: (callback: (editor: AgentEditorV2) => void) => Promise<{ dispose: () => Promise<void> | void }>
  list: () => Promise<{ data: readonly AgentV2[] }>
  reload: () => Promise<void>
}

type EventDomainV2 = {
  subscribe: () => AsyncIterable<{ type: string }>
}

// Pure: the aliases to create for a fully resolved agent list, plus problems worth reporting.
function planAliasesV2(agents: readonly AgentV2[]): { aliases: AgentV2[]; problems: string[] } {
  if (!agents.some((agent) => agent.id === "gentle-orchestrator")) {
    return { aliases: [], problems: [MISSING_ORCHESTRATOR_MESSAGE] }
  }
  const byId = new Map(agents.map((agent) => [agent.id, agent]))
  const [astraProvider, ...astraModelParts] = ASTRA_MODEL.split("/")
  const aliases: AgentV2[] = []
  const problems: string[] = []

  for (const source of agents) {
    if (
      source.id.endsWith(ASTRA_SUFFIX) ||
      source.mode === "primary" ||
      normalizeModel(source.model) !== SOL_MODEL ||
      isImplementationRoute(source.id) ||
      isReviewActor(source.id)
    ) {
      continue
    }
    const aliasId = `${source.id}${ASTRA_SUFFIX}`
    const existing = byId.get(aliasId)
    if (existing) {
      // Ours from an earlier pass (already on the Astra model) is fine; anything else is not ours to replace.
      if (normalizeModel(existing.model) !== ASTRA_MODEL) {
        problems.push(`astra-sol-upgrade: refusing to overwrite agent ${aliasId}`)
      }
      continue
    }
    const copy = JSON.parse(JSON.stringify(source)) as AgentV2
    aliases.push(
      Object.assign(copy, {
        id: aliasId,
        name: `${source.name ?? source.id} (Astra)`,
        description: `${source.description ?? source.id} — selectable Astra upgrade`,
        hidden: true,
        model: { providerID: astraProvider, id: astraModelParts.join("/"), variant: ASTRA_VARIANT },
      }),
    )
  }
  return { aliases, problems }
}

async function setupV2(ctx: { agent: AgentDomainV2; event: EventDomainV2 }) {
  let pending: AgentV2[] = []
  let stopped = false
  const reported = new Set<string>()

  // Bounded readiness retry: a fixed small count times a fixed short delay.
  const MAX_READINESS_RETRIES = 10
  const READINESS_DELAY_MS = 50

  // A cancellable delay so cleanup never waits on a pending retry.
  let timer: ReturnType<typeof setTimeout> | undefined
  let wakeDelay: (() => void) | undefined
  const delay = (ms: number): Promise<void> =>
    new Promise((resolve) => {
      if (stopped) {
        resolve()
        return
      }
      const done = () => {
        if (timer !== undefined) {
          clearTimeout(timer)
          timer = undefined
        }
        wakeDelay = undefined
        resolve()
      }
      wakeDelay = done
      timer = setTimeout(done, ms)
    })

  const report = (problems: readonly string[]) => {
    for (const problem of problems) {
      if (reported.has(problem)) continue
      reported.add(problem)
      console.error(problem)
    }
  }

  // Subscribe and start consuming BEFORE registration: an agent.updated raised during startup is
  // queued here instead of lost. Passes wait on `ready`, resolved once the transform is registered.
  const iterator = ctx.event.subscribe()[Symbol.asyncIterator]()
  let markReady!: () => void
  const ready = new Promise<void>((resolve) => {
    markReady = resolve
  })

  const runPass = async (): Promise<void> => {
    try {
      for (let attempt = 0; attempt <= MAX_READINESS_RETRIES; attempt++) {
        if (stopped) return
        const listed = await ctx.agent.list()
        const { aliases, problems } = planAliasesV2(listed.data)
        report(problems)
        if (aliases.length > 0) {
          // Each pass replaces the plan. Aliases created earlier already exist in the host, so a
          // later plan holds only aliases still missing.
          pending = aliases
          await ctx.agent.reload()
          return
        }
        // No aliases wanted: no reload. If the orchestrator is absent the config is not layered on
        // yet, so retry a bounded number of times; later events schedule another pass as well.
        if (attempt === MAX_READINESS_RETRIES || !problems.some((p) => p.includes(MISSING_ORCHESTRATOR_MESSAGE))) {
          return
        }
        await delay(READINESS_DELAY_MS)
      }
    } catch (error) {
      console.error("astra-sol-upgrade: alias refresh failed:", error)
    }
  }

  // Serialize passes so an event cannot interleave with a plan/reload pass.
  let passes: Promise<void> = Promise.resolve()
  const schedulePass = (): void => {
    passes = passes.then(async () => {
      if (stopped) return
      await ready
      if (stopped) return
      await runPass()
    })
  }

  const loop = (async () => {
    try {
      for (let step = await iterator.next(); !step.done && !stopped; step = await iterator.next()) {
        if (step.value.type === "agent.updated") schedulePass()
      }
    } catch (error) {
      console.error("astra-sol-upgrade: alias refresh failed:", error)
    }
  })()

  const registration = await ctx.agent.transform((editor) => {
    for (const alias of pending) {
      editor.update(alias.id, (target) => {
        Object.assign(target, JSON.parse(JSON.stringify(alias)))
      })
    }
  })
  markReady()
  // One initial pass from the full list after registration, independent of any startup event.
  schedulePass()

  return async () => {
    stopped = true
    markReady()
    if (timer !== undefined) {
      clearTimeout(timer)
      timer = undefined
    }
    wakeDelay?.()
    wakeDelay = undefined
    await iterator.return?.()
    await registration.dispose()
    await loop
    await passes
  }
}

// V2-only default export (Q184 S2): V2 loads a plain object with `setup`. Do not add named
// function exports: V2 treats each function export as a second plugin.
export default {
  id: "astra-sol-upgrade",
  setup: setupV2,
}
