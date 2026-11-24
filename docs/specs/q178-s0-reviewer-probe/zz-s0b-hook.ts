/**
 * Q178 S0b diagnostic hook (throwaway reviewer server only). Answers two contract questions:
 *  - does a throw in tool.execute.before stop a BUILT-IN tool? (session metadata.probeToolThrow === true)
 *  - which tool events fire at all for a reviewer session (logged by tool name and event keys only).
 * Also logs the size of the single user message the context hook sees, to prove large prompts arrive intact.
 * Logs names, counts, sizes and hashes only.
 */
import { createHash } from "node:crypto";
const sha = (s: string) => createHash("sha256").update(s).digest("hex");
const textOf = (m: any) =>
  Array.isArray(m?.content) ? m.content.map((p: any) => (typeof p?.text === "string" ? p.text : "")).join("") : String(m?.text ?? "");
export default {
  id: "q178-s0b-hook",
  async setup(ctx: any) {
    console.log(`[s0b-hook] loaded`);
    const meta = async (sessionID: string) => {
      try { return (await ctx.session.get({ sessionID }))?.metadata ?? {}; } catch { return {}; }
    };
    await ctx.tool.hook("execute.before", async (e: any) => {
      const m = await meta(e?.sessionID);
      const tool = e?.tool?.id ?? e?.tool?.name ?? e?.tool ?? e?.name ?? "?";
      console.log(`[s0b-hook] tool.before ${JSON.stringify({ sessionID: e?.sessionID, tool: typeof tool === "string" ? tool : "?", keys: Object.keys(e ?? {}) })}`);
      if (m.probeToolThrow === true) {
        console.log(`[s0b-hook] tool.before THROW for ${e?.sessionID}`);
        throw new Error("S0b deliberate refusal from tool.execute.before");
      }
    });
    await ctx.tool.hook("execute.after", async (e: any) => {
      console.log(`[s0b-hook] tool.after ${JSON.stringify({ sessionID: e?.sessionID, keys: Object.keys(e ?? {}) })}`);
    });
    await ctx.session.hook("context", async (e: any) => {
      const users = (e.messages ?? []).filter((m: any) => m?.role === "user");
      const t = users.length ? textOf(users[users.length - 1]) : "";
      console.log(`[s0b-hook] context ${JSON.stringify({ sessionID: e.sessionID, agent: e.agent, users: users.length, bytes: Buffer.byteLength(t), sha256: sha(t) })}`);
    });
  },
};
