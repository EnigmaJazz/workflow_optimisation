/**
 * Q178 S0c diagnostic hook (throwaway reviewer server only). Opus r5 required change 4: can the isolation hook
 *  - see the session's persisted agent, provider, model and variant at the context event, and
 *  - load the configured agent -> model map, through the plugin API or by reading its own config file?
 * Logs key names, agent ids and model ids only. A session with metadata.s0cStop === true is refused in the
 * context hook, so the probe makes no model call.
 */
import { readFileSync } from "node:fs";
import { join } from "node:path";
const keysOf = (o: any) => (o && typeof o === "object" ? Object.keys(o).sort() : typeof o);
const modelOf = (m: any) =>
  m && typeof m === "object" ? `${m.providerID ?? "?"}/${m.id ?? m.modelID ?? "?"}:${m.variant ?? "-"}` : m ?? null;
const log = (tag: string, v: unknown) => console.log(`[s0c-hook] ${tag} ${JSON.stringify(v)}`);
export default {
  id: "q178-s0c-hook",
  async setup(ctx: any) {
    log("setup.ctx.keys", keysOf(ctx));
    for (const k of Object.keys(ctx ?? {})) log(`setup.ctx.${k}.keys`, keysOf(ctx[k]));
    // Route 1: plugin API accessors, if any exist on this build.
    const tries: [string, () => any][] = [
      ["config.get", () => ctx.config?.get?.()],
      ["agent.list", () => ctx.agent?.list?.()],
      ["agent.get", () => ctx.agent?.get?.({ agentID: "asi-review-risk" })],
    ];
    for (const [name, f] of tries) {
      try {
        const v = await f();
        if (v === undefined) { log(`api.${name}`, "absent"); continue; }
        const agents = v?.agent ?? v?.agents ?? v?.data ?? v;
        const map = Array.isArray(agents)
          ? agents.map((a: any) => [a?.id ?? a?.name, modelOf(a?.model)])
          : agents && typeof agents === "object" && !("model" in agents)
            ? Object.entries(agents).map(([id, a]: any) => [id, modelOf(a?.model)])
            : [[agents?.id ?? agents?.name, modelOf(agents?.model)]];
        log(`api.${name}`, map.filter(([id]: any) => String(id ?? "").startsWith("asi-review-")));
      } catch (e: any) { log(`api.${name}`, `error: ${e?.message ?? e}`); }
    }
    // Route 2: independent load of the plugin's own config file.
    try {
      const p = join(process.env.XDG_CONFIG_HOME ?? "", "opencode", "opencode.json");
      const cfg = JSON.parse(readFileSync(p, "utf8"));
      log("file.agents", Object.entries(cfg.agent ?? {}).map(([id, a]: any) => [id, a?.model ?? null, a?.variant ?? null]));
    } catch (e: any) { log("file.agents", `error: ${e?.message ?? e}`); }

    await ctx.session.hook("context", async (e: any) => {
      log("context.keys", keysOf(e));
      log("context.identity", { agent: e?.agent ?? null, model: modelOf(e?.model), variant: e?.variant ?? null });
      let s: any = {};
      try { s = (await ctx.session.get({ sessionID: e.sessionID })) ?? {}; } catch (err: any) { log("session.get", `error: ${err?.message ?? err}`); }
      const d = s?.data ?? s;
      log("session.keys", keysOf(d));
      log("session.identity", { agent: d?.agent ?? null, model: modelOf(d?.model), parentID: d?.parentID ?? null });
      if (d?.metadata?.s0cStop === true) { log("context.stop", e.sessionID); throw new Error("S0c refusal before inference"); }
    });
  },
};
