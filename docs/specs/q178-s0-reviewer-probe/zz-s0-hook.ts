/**
 * Q178 S0 diagnostic hook for the throwaway reviewer server. Logs, per session, what the context hook sees; tests
 * that the system prompt can be replaced (metadata.probeReplace) and what a thrown hook does (metadata.probeThrow).
 * Logs hashes and counts only, plus the first 60 chars of the user text (a harmless nonce prompt).
 */
import { createHash } from "node:crypto";
const sha = (s: string) => createHash("sha256").update(s).digest("hex");
const textOf = (m: any) =>
  Array.isArray(m?.content) ? m.content.map((p: any) => (typeof p?.text === "string" ? p.text : "")).join("") : String(m?.text ?? "");
export default {
  id: "q178-s0-hook",
  async setup(ctx: any) {
    console.log(`[s0-hook] loaded directory=${ctx.location?.directory}`);
    await ctx.session.hook("context", async (e: any) => {
      let meta: any = {};
      try { meta = (await ctx.session.get({ sessionID: e.sessionID }))?.metadata ?? {}; } catch {}
      const users = (e.messages ?? []).filter((m: any) => m?.role === "user");
      const userText = users.length === 1 ? textOf(users[0]) : "";
      const rec = {
        sessionID: e.sessionID, agent: e.agent,
        systemCount: (e.system ?? []).length,
        messages: (e.messages ?? []).map((m: any) => ({ role: m?.role, parts: Array.isArray(m?.content) ? m.content.map((p: any) => p?.type) : typeof m?.content })),
        userHead: userText.slice(0, 60),
        shaMatches: meta.expectedSha256 ? sha(userText) === meta.expectedSha256 : null,
        metaKeys: Object.keys(meta),
      };
      console.log(`[s0-hook] ${JSON.stringify(rec)}`);
      if (meta.probeThrow === true) throw new Error("S0 deliberate refusal from the context hook");
      if (meta.probeReplace === true) {
        e.system.splice(0, e.system.length, { type: "text", text: "S0-ISOLATION-SYSTEM: reply with exactly the token the user gives, nothing else." });
        console.log(`[s0-hook] replaced system for ${e.sessionID}`);
      }
    });
  },
};
