/**
 * Q178 S0d diagnostic hook (throwaway reviewer server only). Spec r7 init-timing gate (Opus r6 B2): when does
 * plugin setup run (serve start or first request for a location), how often per server generation, and which
 * location identity does it receive? Each setup call appends one JSON line to $R/s0d/init.jsonl (R = parent of
 * XDG_STATE_HOME) and echoes it to the server log. Registers no hooks. Logs key names, paths and counters only.
 */
import { appendFileSync, mkdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { randomUUID } from "node:crypto";
const MODULE_ID = randomUUID(); // a new value means the module was evaluated again
const MODULE_LOADED_AT = new Date().toISOString();
let moduleCount = 0;
const G = globalThis as any;
const K = Symbol.for("q178.s0d.initCount");
const keysOf = (o: any) => (o && typeof o === "object" ? Object.keys(o).sort() : typeof o);
const IDENT = ["id", "directory", "worktree", "root", "path", "projectID", "name", "vcs"];
const ident = (v: any) => {
  if (v === undefined || v === null || typeof v !== "object") return typeof v === "string" ? v.slice(0, 300) : v ?? null;
  const out: Record<string, unknown> = { keys: keysOf(v) };
  for (const k of IDENT) if (typeof v[k] === "string" || typeof v[k] === "number") out[k] = String(v[k]).slice(0, 300);
  return out;
};
const procStart = () => { // field 22 of /proc/self/stat: start time in clock ticks since boot
  try { const s = readFileSync("/proc/self/stat", "utf8"); return s.slice(s.lastIndexOf(")") + 2).split(" ")[19] ?? null; }
  catch { return null; }
};
export default {
  id: "q178-s0d-hook",
  async setup(ctx: any) {
    G[K] = (G[K] ?? 0) + 1;
    moduleCount += 1;
    const rec = {
      ts: new Date().toISOString(),
      pid: process.pid, ppid: process.ppid, procStartTicks: procStart(), timeOrigin: performance.timeOrigin,
      moduleID: MODULE_ID, moduleLoadedAt: MODULE_LOADED_AT, moduleCount, processCount: G[K],
      cwd: process.cwd(),
      ctxKeys: keysOf(ctx),
      location: ident(ctx?.location), directory: ident(ctx?.directory), worktree: ident(ctx?.worktree),
      project: ident(ctx?.project),
    };
    const line = JSON.stringify(rec);
    console.log(`[s0d-hook] init ${line}`);
    try {
      const st = process.env.XDG_STATE_HOME;
      if (!st) throw new Error("XDG_STATE_HOME unset");
      const dir = join(dirname(st), "s0d");
      mkdirSync(dir, { recursive: true });
      appendFileSync(join(dir, "init.jsonl"), line + "\n");
    } catch (e: any) { console.log(`[s0d-hook] write-error ${e?.message ?? e}`); }
  },
};
