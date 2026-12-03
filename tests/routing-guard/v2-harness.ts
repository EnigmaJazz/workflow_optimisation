// Shared OpenCode V2 plugin context for the routing-guard suites (not a test file).
// Shapes from the B1 probe (OpenCode V2 2.2.0): tool hooks carry a host-supplied `agent`;
// session.created events carry only data.sessionID (the parent comes from ctx.session.get).
// Each subscriber gets its own iterator, so two setup() instances can share one context.

export function makeV2() {
  const hooks: Record<string, (event: any) => any> = {}
  const sessions = new Map<string, any>()
  const subscribers = new Set<{ queue: any[]; wake?: () => void; stopped: boolean }>()
  let disposed = 0
  const reg = (kind: string) => async (name: string, cb: (event: any) => any) => {
    hooks[`${kind}:${name}`] = cb
    return { dispose: async () => { disposed++ } }
  }
  const ctx = {
    session: { hook: reg("session"), get: async ({ sessionID }: { sessionID: string }) => {
      if (!sessions.has(sessionID)) throw new Error("unknown session")
      return sessions.get(sessionID)
    } },
    tool: { hook: reg("tool") },
    event: { subscribe: () => ({ [Symbol.asyncIterator]() {
      const sub: { queue: any[]; wake?: () => void; stopped: boolean } = { queue: [], stopped: false }
      subscribers.add(sub)
      return {
        next: () => new Promise<any>((resolve) => {
          const go = () => {
            sub.wake = undefined
            if (sub.stopped) return resolve({ done: true })
            if (sub.queue.length) return resolve({ value: sub.queue.shift(), done: false })
            sub.wake = go
          }
          go()
        }),
        return: async () => { sub.stopped = true; subscribers.delete(sub); sub.wake?.(); return { done: true } },
      }
    } }) },
  }
  return {
    ctx, hooks, sessions,
    emit: (event: any) => { for (const sub of subscribers) { sub.queue.push(event); sub.wake?.() } },
    disposed: () => disposed,
  }
}
