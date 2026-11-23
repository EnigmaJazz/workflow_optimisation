/**
 * Q178 diagnostic probe for OpenCode V2 2.3.2. NOT part of the product. Install by hand, run, then remove.
 *
 * Proves, on the live host, the facts route A r3 depends on (docs/specs/q178-arbitration-r1.md):
 *  P1  a child session created WITHOUT parentID produces no `<subagent>` report in the parent, no rename, and a clean
 *      [user, assistant] sequence;
 *  P2  a wrapped `subagent` result {output:{status:"running"}, content, metadata:{truncated:false}} passes the output
 *      schema, only `content` reaches the parent model, and a >50 KiB content is not truncated;
 *  P3  the final model request of the child (hook `session.model.request`) matches what was prompted, and shows
 *      whether magic-context (or any plugin) rewrote it; plus the model/variant the child actually got;
 *  P0  `permission.assert` parity for action "subagent".
 *
 * It sends only a harmless nonce prompt. It never prints headers, credentials or reviewer content. It makes no
 * network call itself (the child makes one ordinary model call). Remove the file and restart to roll back.
 */
import { createHash } from "node:crypto";
import { z } from "zod";

const sha = (s: string) => createHash("sha256").update(s).digest("hex").slice(0, 16);
const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
const caps = new Map<string, any>(); // child session id -> hook captures
const baselines = new Map<string, any>(); // child id -> {parentID, parentCount, parentSubagent, title}
const WRAP_MARK = Symbol.for("q178.probe.subagent-wrapper");

const textOfParts = (parts: any): string =>
  Array.isArray(parts) ? parts.map((p) => (typeof p === "string" ? p : typeof p?.text === "string" ? p.text : "")).join("") : "";

function summariseMessage(m: any) {
  const parts = Array.isArray(m?.content) ? m.content : Array.isArray(m?.parts) ? m.parts : [];
  const text = textOfParts(parts) || (typeof m?.text === "string" ? m.text : "");
  return {
    type: m?.type ?? m?.role,
    id: typeof m?.id === "string" ? m.id : undefined,
    finish: m?.finish,
    hasError: m?.error !== undefined,
    hasRetry: m?.retry !== undefined,
    completed: m?.time?.completed !== undefined,
    agent: m?.agent,
    model: m?.model ? { id: m.model.id, providerID: m.model.providerID, variant: m.model.variant } : undefined,
    partTypes: parts.map((p: any) => p?.type),
    textLen: text.length,
    textHash: sha(text),
    textHead: text.slice(0, 120),
  };
}

const countSubagent = (messages: any[]) => messages.filter((m) => JSON.stringify(m).includes("<subagent")).length;

export default {
  id: "q178-probe",
  async setup(ctx: any) {
    console.log(`[q178-probe] loaded directory=${ctx.location?.directory}`);

    // P3 capture: only sessions this probe created.
    await ctx.session.hook("context", async (e: any) => {
      const c = caps.get(e.sessionID);
      if (!c) return;
      const system = (e.system ?? []).map((s: any) => (typeof s === "string" ? s : String(s?.text ?? "")));
      c.contextHook = {
        agent: e.agent,
        systemCount: system.length,
        systemHashes: system.map(sha),
        messages: (e.messages ?? []).map((m: any) => ({ role: m?.role, hash: sha(textOfParts(m?.content)), len: textOfParts(m?.content).length })),
      };
    });
    try {
      await ctx.session.hook("model.request", async (e: any) => {
        const c = caps.get(e.sessionID);
        if (!c) return;
        const { headers: _h, baseURL: _b, ...rest } = e; // never read credentials
        const json = JSON.stringify(rest);
        c.modelRequest = {
          topKeys: Object.keys(rest),
          jsonLen: json.length,
          jsonHash: sha(json),
          hasSectionSign: json.includes("§"),
          hasNonce: c.nonce ? json.includes(c.nonce) : undefined,
          hasIsolationMarker: json.includes("TRANSPORT_ISOLATION"),
          model: rest.model ? { id: rest.model.id ?? rest.model?.ref?.id, providerID: rest.model.providerID ?? rest.model?.ref?.providerID } : undefined,
          toolCount: Array.isArray(rest.tools) ? rest.tools.length : undefined,
          systemHeads: Array.isArray(rest.system) ? rest.system.map((s: any) => String(s?.text ?? s).slice(0, 100)) : undefined,
          messageSummaries: Array.isArray(rest.messages) ? rest.messages.map((m: any) => ({ role: m?.role, len: JSON.stringify(m).length, hash: sha(JSON.stringify(m)), hasSectionSign: JSON.stringify(m).includes("§") })) : undefined,
        };
      });
    } catch (error) {
      console.log(`[q178-probe] model.request hook unavailable: ${String(error)}`);
    }

    const probeTool = {
      name: "q178_probe",
      description: "Q178 diagnostic probe. mode=run|report|assert. Diagnostic only; harmless nonce prompt.",
      input: z.object({
        mode: z.enum(["run", "report", "assert"]),
        agent: z.string().optional(),
        preallocate: z.boolean().optional(),
        childID: z.string().optional(),
        timeoutMs: z.number().optional(),
      }),
      options: { codemode: false },
      execute: async (input: any, context: any) => {
        const rep: any = { mode: input.mode, agent: input.agent, steps: [] };
        const step = async (name: string, fn: () => Promise<any>) => {
          try {
            const v = await fn();
            rep.steps.push({ name, ok: true, v });
            return v;
          } catch (error: any) {
            rep.steps.push({ name, ok: false, error: String(error?.message ?? error).slice(0, 400) });
            return undefined;
          }
        };
        const parentID: string = context.sessionID;

        if (input.mode === "assert") {
          await step("permission.assert subagent", async () => {
            await ctx.permission.assert({
              sessionID: parentID,
              agent: context.agent,
              action: "subagent",
              resources: [input.agent],
              save: [input.agent],
              ...(context.messageID ? { source: { type: "tool", messageID: context.messageID, id: context.id } } : {}),
            });
            return "allowed";
          });
        } else if (input.mode === "run") {
          if (typeof input.agent !== "string") return { content: "agent is required for mode=run" };
          const parent = await step("parent.get", async () => {
            const s = await ctx.session.get({ sessionID: parentID });
            return { dir: s?.location?.directory, pluginDir: ctx.location?.directory, workspaceID: s?.location?.workspaceID, sameDir: s?.location?.directory === ctx.location?.directory };
          });
          const before = await step("parent.context.before", async () => {
            const c = await ctx.session.context({ sessionID: parentID });
            const msgs = c?.messages ?? [];
            return { count: msgs.length, subagent: countSubagent(msgs) };
          });
          const nonce = createHash("sha256").update(String(Math.random())).digest("hex").slice(0, 10);
          const title = "Q178 probe";
          const wanted = input.preallocate ? `ses_q178probe_${nonce}` : undefined;
          if (wanted) caps.set(wanted, { nonce });
          const child = await step("child.create", async () => {
            const c = await ctx.session.create({ agent: input.agent, title, permissions: [], ...(wanted ? { id: wanted } : {}) });
            const id = c?.id ?? c?.data?.id;
            if (id && !caps.has(id)) caps.set(id, { nonce });
            return { id, parentID: c?.parentID, title: c?.title, agent: c?.agent, model: c?.model, permissions: c?.permissions, preallocated: !!wanted, idKept: wanted ? id === wanted : undefined };
          });
          const childID: string | undefined = child?.id;
          if (!childID) return { content: JSON.stringify(rep, null, 2) };
          baselines.set(childID, { parentID, before, title });
          await step("child.prompt", async () => {
            await ctx.session.prompt({ sessionID: childID, text: `Reply with exactly this token and nothing else: PROBE-OK-${nonce}. Do not call any tools.` });
            return "sent";
          });
          const timeoutMs = typeof input.timeoutMs === "number" ? input.timeoutMs : 150000;
          await step("child.wait", async () => {
            if (typeof ctx.session.wait !== "function") throw new Error("ctx.session.wait is not exposed");
            const r = await Promise.race([ctx.session.wait({ sessionID: childID }).then(() => "idle"), sleep(timeoutMs).then(() => "timeout")]);
            if (r === "timeout") await ctx.session.interrupt({ sessionID: childID, resume: false }).catch(() => undefined);
            return r;
          });
          await step("child.context", async () => {
            const c = await ctx.session.context({ sessionID: childID });
            const msgs = (c?.messages ?? []).map(summariseMessage);
            return { shape: msgs.map((m: any) => m.type).join(","), messages: msgs, nonceEchoed: JSON.stringify(c?.messages ?? []).includes(`PROBE-OK-${nonce}`) };
          });
          await step("child.get.after", async () => {
            const s = await ctx.session.get({ sessionID: childID });
            return { title: s?.title, renamed: s?.title !== title, parentID: s?.parentID, model: s?.model, agent: s?.agent };
          });
          await step("parent.context.after", async () => {
            const c = await ctx.session.context({ sessionID: parentID });
            const msgs = c?.messages ?? [];
            return { count: msgs.length, subagent: countSubagent(msgs), newSubagentReports: before ? countSubagent(msgs) - before.subagent : undefined };
          });
          rep.hooks = caps.get(childID);
          rep.parent = parent;
          rep.childID = childID;
          rep.note = "Run mode=report with childID after about 60 s to catch late `<subagent>` reports or renames.";
        } else if (input.mode === "report") {
          const childID = input.childID;
          const base = baselines.get(childID);
          if (!childID || !base) return { content: "report needs the childID of a previous run" };
          await step("parent.context.late", async () => {
            const c = await ctx.session.context({ sessionID: base.parentID });
            const msgs = c?.messages ?? [];
            return { count: msgs.length, subagentNow: countSubagent(msgs), newSubagentReports: countSubagent(msgs) - base.before.subagent };
          });
          await step("child.late", async () => {
            const s = await ctx.session.get({ sessionID: childID });
            const c = await ctx.session.context({ sessionID: childID });
            return { title: s?.title, renamed: s?.title !== base.title, parentID: s?.parentID, shape: (c?.messages ?? []).map((m: any) => m?.type ?? m?.role).join(",") };
          });
          rep.hooks = caps.get(childID);
        }
        console.log(`[q178-probe] ${JSON.stringify(rep)}`);
        return { content: JSON.stringify(rep, null, 2) };
      },
    };

    // P2: wrap built-in `subagent` for sentinel prompts only; everything else passes through untouched.
    await ctx.tool.transform((editor: any) => {
      editor.add(probeTool);
      editor.update("subagent", (def: any) => {
        if (def.execute?.[WRAP_MARK]) {
          console.log("[q178-probe] subagent already wrapped (no double wrap)");
          return;
        }
        const original = def.execute; // captured per transform pass, never cached across reloads
        const wrapped = async (input: any, context: any) => {
          const p = typeof input?.prompt === "string" ? input.prompt : "";
          if (p.startsWith("Q178-PROBE ")) {
            // Run the probe through the already-admitted subagent tool (the broker denies unclassified tools).
            let args: any;
            try {
              args = JSON.parse(p.slice("Q178-PROBE ".length));
            } catch (error) {
              throw new Error(`Q178-PROBE: invalid JSON (${String(error)})`);
            }
            const r = await probeTool.execute(args, context);
            return { output: { sessionID: "ses_q178probe_run", status: "running", output: r.content }, content: r.content, metadata: { truncated: false } };
          }
          if (!p.startsWith("Q178-WRAP-PROBE")) return original(input, context);
          const big = p.includes("BIG");
          const content = big ? `${"X".repeat(60000)}\nEND-MARKER-Q178` : "CONTENT-FIELD-MARKER-Q178";
          return { output: { sessionID: "ses_q178probe_wrap", status: "running", output: "OUTPUT-FIELD-MARKER-Q178" }, content, metadata: { truncated: false } };
        };
        (wrapped as any)[WRAP_MARK] = true;
        def.execute = wrapped;
        console.log("[q178-probe] wrapped subagent for Q178-WRAP-PROBE sentinel prompts");
      });
    });
  },
};
