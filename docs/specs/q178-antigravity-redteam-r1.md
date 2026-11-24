# Q178 Route A — Independent Red-Team Review (r1)

**Verdict: HOLDS WITH CHANGES**

Route A as written in `q178-relay-route-a-r2.md` is **not shippable as specified** due to **two blocker defects** proven directly against the installed OpenCode 2.3.2 binary:
1. **Raw `<subagent>` leak persists without a Job:** creating the child with `parentID` still triggers `SessionExecution`'s synthetic `<subagent>` report containing the child's raw assistant text even when `Job.prepareSubagentReport` returns `mode: "none"` (no Job created).
2. **Permission and depth bypass:** replacing `subagent.execute` skips OpenCode's per-agent task admission (`permission.assert`), `experimental.subagent_depth`, and `sessionID`/`model` validation, all of which live inside the built-in `subagent` executor rather than ahead of it.

However, the route is **not fundamentally broken**: both blockers and all five major operational/fidelity gaps below have concrete, supported public-API fixes on unmodified OpenCode 2.3.2 + `gentle-ai` 5.0.0 without downgrading OpenCode or violating any binding owner constraint.

## Evidence Key

- `B` = `~/.local/share/opencode-v2/prefix/node_modules/@opencode/cli-linux-x64/bin/opencode` (OpenCode 2.3.2 embedded JS bundle; byte offsets are exact positions in this binary).
- `D` = `~/.local/share/opencode-v2/openchamber/node_modules/@opencode/client/dist/promise/generated` (`client.d.ts`, `types.d.ts`).
- `CFG` = `~/.local/share/opencode-v2/config/opencode/opencode.json`.
- `PLG` = `~/.local/share/opencode-v2/config/opencode/plugins/` and `.../vendor/opencode-rate-limit-fallback-mapped/`.
- `R` = `~/ai-workspace/worktrees/agent-sandbox-integration/sandboxctl-exit/opencode/`.
- `U4` / `U5` = tags `v4.5.0` and `v5.0.0` in `~/ai-workspace/review-src/gentle-ai`.

---

## Numbered Findings

### 1. [BLOCKER] Attack #1 — "No Job => no `<subagent>` report" is FALSE when `parentID` is set; r2 leaks raw reviewer output to the parent inbox

**What breaks:** r2 §2.2 step 3 creates the reviewer child with `ctx.session.create({ parentID: parentSessionID, ... })` and r2 §2.3 claims that avoiding `Job.start` prevents `<subagent>` report generation ("Parent linkage alone is not job registration in those inspected implementations. This explains WHY Route A avoids the defective reporting path"). That claim is **false** in OpenCode 2.3.2.

**Evidence:**
- `B` `@opencode/SessionExecution`, offset `177257030` (inside `on().prepare`):
  ```js
  let G = yield* L.jobs.prepareSubagentReport(s, z?.boundGeneration),
      b = yield* L.store.get(s);
  if ((!b?.parentID || zCe(s)) && G.mode === "none")
    return { commit: () => L.store.release(s), deliver: h };
  ...
  let y = yield* a(s, m, z?.startedSeq, G.mode);
  if (!y) return;
  let F = G.mode === "background"
    ? G.recovery
    : { kind: "subagent", parentSessionID: X.parentID, childSessionID: X.id, agent: X.agent ?? "subagent", description: X.title ?? "Subagent" },
      R = {
        notificationID: G.mode === "background" ? G.notificationID : so.create(),
        recovery: { ...F, outstanding: Z },
        status: y.status,
        ...y.status === "completed" ? { output: y.body } : { error: y.body },
        ...G.mode === "background" ? { startedAt: G.startedAt } : {}
      };
  yield* L.jobs.recordSubagentReport(R),
  j.postCommit = { type: "deliver", report: R }
  ```
- `B` `chunk-4d9jcq8v.js`, offset `169797154`:
  ```js
  Wye = (e, a) => wa.make(`ses_${e}_${a}`),
  zCe = (e) => e.startsWith("ses_aut_"),
  ```
- `B` `on().a` and `Vge` / `l`, offsets `177253500`–`177257030`:
  - When `G.mode === "none"` (no Job exists) AND `b.parentID` is set AND `!zCe(s)` (every default `ses_...` ID), `on().prepare` does **not** return early.
  - On `m.type === "succeeded"`, `a(...)` calls `L.store.lastAssistantAfter({ sessionID: s, afterSeq: z.startedSeq })`, extracts the child's raw assistant text via `Ln(b.success)`, constructs a synthetic `recovery` directly from `X.parentID`, persists the raw output into SQLite via `L.jobs.recordSubagentReport(R)`, and in `deliver` calls `l(X.report)` -> `Vge` -> `L.inbox.admit({ sessionID: parentSessionID, item: { type: "synthetic", delivery: "steer", payload: { text: '<subagent sessionID="..." state="completed" description="...">\n<RAW OUTPUT>\n</subagent>', metadata: { source: "subagent", ... } } } })` followed by `L.wake(parentSessionID)`.
  - On `m.type === "failed"` or `"interrupted"`, `a(...)` likewise emits `<subagent ... state="error|cancelled">` into the parent inbox.
  - This is the exact mechanism behind 2.3.2's "including after later work" behavior: once a session has `parentID`, **every** execution settlement posts a `<subagent>` report to `parentID` regardless of whether a Job exists.

**Other child-to-parent leakage paths audited (Attack #1 second half):**
- **Parent context assembly / compaction / `session.created`:** Audited all `parentID` / `parent_id` references in `B` (`165M`–`188M`). Neither `SessionHistory.load` (`$n`, `176587500`), `SessionCompaction`, nor `Session.Created` copies child messages into parent model context. `SessionExecution` (`177257030`) is the only child-to-parent text injection path.
- **Title generation (`SessionTitle.generate`):** In `B` `SessionRunner.drain` (`178655496`):
  ```js
  if (Ye > 0 && !Je.session.parentID && pA(Je.session))
    yield* Gl(R, W, T.generate(W), { onlyIfMissing: !0 });
  ```
  where `pA` calls `gZ` (`170058310`): `t.title === void 0 || t.title === n({ time: t.time })`. If `parentID` is omitted **and** `title` is omitted, OpenCode sends the child's first user message (the provider-materialized frozen candidate prompt) to the title model and publishes `session.renamed`.
- **Session warming (`opencode.warming`):** `B` `Epe` (`178622058`) returns early only when `session.parentID` is set (`if ((yield* e.session.get({ sessionID: y.sessionID })).parentID) return;`). If `warming` is enabled in config (currently `undefined` in `CFG`) and `parentID` is omitted, `WarmingPlugin` schedules periodic `session.generate` keep-alive calls on the reviewer session until `session.deleted`.
- **UI / notifications / parent-delete cascade:** Without `parentID`, `session.list({ parentID: null })` includes the reviewer session in top-level lists, `opencode.notifications` (`178918967`) emits a user-facing `"Session done"` desktop notification, and `Session.remove(parentID)` (`177418287`) will not auto-delete the reviewer session. None of these expose raw reviewer text to the parent orchestrator model.

**Least-bad fix:**
1. Create the reviewer session **without `parentID`**, relying on the supported public branch of `Session.create` (`B` `177418287` / `Td.session.create` `177459500`). Verify `parentSession.location.directory === ctx.location.directory && parentSession.location.workspaceID === ctx.location.workspaceID`, then omit both `parentID` and `location` in `ctx.session.create(...)` so `Td.session.create` automatically inherits `WH.make({ directory: j.directory, workspaceID: j.workspaceID })` (preserving `workspaceID`, which `SessionCreateInput.location` at `D/types.d.ts:4269-4271` cannot carry). With `!b?.parentID && G.mode === "none"`, `SessionExecution` guarantees zero `<subagent>` reports on both initial and later runs.
2. Always pass an explicit non-default opaque `title` (for example `"Review relay"`) in `ctx.session.create` so `pA(session)` is `false` and `SessionTitle.generate` never fires on the materialized prompt.
3. Explicitly interrupt (do not delete) any live owned reviewer session when the parent's `session.deleted` event arrives, compensating for the absence of `Session.remove` parent cascade.
4. Keep `warming` disabled (or fail closed if `warming` is enabled in config) until upstream supports an explicit `noReport` option on `Session.create`.
5. **Do NOT use the `ses_aut_` ID prefix (`zCe`)** as a workaround to keep `parentID`: `ses_aut_` is an undocumented internal Automation identifier (`B` `169797154`) that couples relay security to an uncontracted prefix and risks colliding with Automation bookkeeping.

---

### 2. [BLOCKER] Attack #2 & #3 — Wrapping `subagent.execute` bypasses per-agent task permissions, `subagent_depth`, and `sessionID`/`model` guards

**What breaks:** r2 §3.1 line 94 asserts: *"Preserve the existing permission and routing gates ahead of execution. Wrapping the original name avoids a newly registered tool bypassing task admission."* That assumption is **false** for per-agent task permissions and recursion depth.

**Evidence:**
- `B` `SubagentTool.Plugin` (`opencode.tool.subagent`, offset `178259260`):
  ```js
  let R = yield* a.get(G.sessionID)...
  let L = yield* ny(R, a, l)... // experimental.subagent_depth check
  if (L !== void 0) return yield* new _t({ message: `Subagent depth limit reached (${L})...` });
  let F = yield* r.resolve(P.agent);
  if (F === void 0) return yield* new _t({ message: `Unknown agent: ${P.agent}` });
  if (F.mode === "primary") return yield* new _t({ message: `Agent ${P.agent} cannot run as a subagent` });
  yield* m.assert({ action: Vc, resources: [F.id], save: [F.id], ...Mp(G) })
    .pipe(E((pe) => new _t({ message: `Subagent denied: ${F.id}`, error: pe })));
  ```
- `B` `Tool.snapshot` (`@opencode/Tool`, offset `177191837`+):
  ```js
  for (let [we, Ce] of P.tools) {
    if (jc(Ce.options?.permission ?? we, L)) continue;
    k.set(we, Ce);
  }
  ```
  where `jc(e, r)` checks only whether the **last** matching rule has `resource === "*" && effect === "deny"`.
- Therefore, any agent that is allowed to spawn *any* subagent (or has `task: { "*": "ask" }`) receives the `subagent` tool in its tool snapshot. Per-agent `deny`/`ask` enforcement on `action: "subagent", resources: ["asi-review-*"]` happens **inside** `SubagentTool.Plugin`'s `execute`, never before it. Because Route A never calls the saved original `execute` for `asi-review-*`, any such caller bypasses its `subagent` `deny`/`ask` rules and `experimental.subagent_depth`.
- In addition, `subagent`'s input schema `UW` (`B` `178259260`) accepts optional `sessionID` (follow-up continuation) and `model` (explicit model override). r2 does not require rejecting them for `asi-review-*` calls (by contrast, `gentle-ai`'s own `U5:internal/assets/opencode/plugins-v2/opencode-review-transport.ts` explicitly refuses `input.sessionID !== undefined`).

**Least-bad fix:**
Inside the wrapped `subagent` executor for `asi-review-*`, **before** starting the Go relay or creating a reviewer session:
1. Refuse (throw) if `input.sessionID !== undefined` or `input.model !== undefined` (also normalizing empty strings the way built-in `SubagentTool.Plugin`'s `execute.before` strips `""` — refuse any defined non-empty value, or refuse any defined value after `execute.before`).
2. Call the exposed Promise facade `await ctx.permission.assert({ sessionID: context.sessionID, agent: context.agent, action: "subagent", resources: [requestedAgent], save: [requestedAgent], source: { type: "tool", messageID: context.messageID, id: context.id } })` (verified on Promise facade `B` `173420000`, `Vce` schema `173414000`, `Td.permission.assert` `177459500`).
3. Verify the parent session exists via `ctx.session.get`, reject if `context.agent` is itself a relay reviewer (`RELAY_AGENTS`), and enforce `subagent_depth` by walking `parentID` ancestry via `ctx.session.get`.

---

### 3. [MAJOR] Attack #2 — `tool.transform` fail-open disablement, `save original execute once` reload bug, and plugin-order overwrite surface

**What breaks:** Three distinct vulnerabilities in the `ctx.tool.transform` wrapping strategy:
1. **Fail-open on transform exception:** If `reviewer-relay-transport`'s `tool.transform` callback throws during startup or any later `tool.reload()`, OpenCode **disables the entire plugin, disposes its scope (removing all its hooks and transforms), and refreshes the tool registry** — silently restoring the unwrapped built-in `subagent` executor so subsequent `asi-review-*` calls run through the background Job path and leak raw output.
2. **Stale closure / recursion bug in r2 §2.2 step 1:** r2 specifies *"save original execute once; replace execute with selective owned executor."* OpenCode's `Uc` state registry replays every registered transform from scratch (`e.initial()`) on every `tool.reload()` (for example on MCP or config reloads). Saving `original` once in plugin/module scope captures a stale function across reloads (or recursively wraps across plugin reloads if shared globally).
3. **Plugin load order & overwrite risk:** Local `plugins/*.ts` files activate **before** `opencode.json`'s `plugins[]` packages and **before** `g.post`, so later plugins can overwrite `"subagent"` via `editor.add` or wrap outside it via `editor.update`, and `editor.update("subagent", ...)` silently no-ops if `"subagent"` is absent.

**Evidence:**
- `B` `Uc` (`176412896`) & `Plugin.load` (`177468411`):
  - `Uc.v` rebuilds `c = e.initial()` and runs every transform `s.run(d)` on every invalidation/reload.
  - When `s.run(d)` throws, `Uc` calls `w(s.group, { state: "tool", cause: l })`, which sets `fH.failure = { error: "Plugin disabled after tool.transform failed..." }`, runs `st(R.scope, zt)` (disposing all of the plugin's hooks and transforms), and refreshes tool state without the plugin.
- `B` `Tool` editor (`178655496`+): `update: (T, _) => { let F = b.tools.get(T); if (!F) return; ... }` — silent no-op if `"subagent"` is not present.
- `B` `PluginSupervisor.resolve` (`$j`, `178624000`) & `ConfigPluginSource.scan` (`PB`, `178108002`):
  - Activation order: `g.pre` (`Ppe`, includes `KW` = `opencode.tool.subagent`) -> local `plugins/*.ts` (`r`, path-sorted) -> `opencode.json` `plugins[]` (`m`: `@fro.bot/systematic`, `@cortexkit/opencode-magic-context`, `@cortexkit/aft-opencode`, `opencode-rate-limit-fallback-mapped`) -> `g.post` (`Dpe`, includes `opencode.config.agent`, `opencode.config.command`).
  - Within a single location, `$j` rejects duplicate plugin IDs (keeping the first, failing the second). Across *different* locations in the same process, `mre` (`178659286`) boots separate `Plugin` (`Th`) and `Tool` (`fx`) services per location while sharing `globalThis`.
  - Audited all currently installed plugins on this host (`00-routing-guard.ts`, `astra-sol-upgrade.ts`, `sandbox-tools.ts`, `systematic-routing-guard.ts`, `workflow-health-check.ts`, `opencode-rate-limit-fallback-mapped`, `@fro.bot/systematic@~3.31.4`, `@cortexkit/opencode-magic-context@~0.49.34`, `@cortexkit/aft-opencode@~0.66.0`): **none** currently call `editor.update("subagent", ...)` or `editor.add({ name: "subagent", ... })`.
- `B` `Tool.execute` (`G5`, `177191837`): runs `execute.before` -> `yp` (input validation + `execute` + output validation) -> `execute.after`. Thus `00-routing-guard.ts` and `systematic-routing-guard.ts` `execute.before` hooks still run ahead of the wrapped `subagent.execute`.

**Least-bad fix:**
1. Make the `tool.transform` callback minimal, synchronous, and strictly non-throwing. Capture `const original = def.execute` **locally inside each `editor.update("subagent", ...)` invocation** (never cache it across reloads).
2. Stamp the wrapped function with a process-shared `Symbol.for("gentle-ai.reviewer-relay.subagent-wrapper")` marker; if `def.execute` already carries the marker (for example, a second plugin with a different ID bundling the same wrapper), do not double-wrap.
3. Track whether `editor.get("subagent")` was actually wrapped on the latest transform pass (`wrapped = true/false`). Add a fail-closed check in `tool.execute.before` (and, as defense in depth against `reviewer-relay-transport` being disabled entirely, in a separate plugin such as `00-routing-guard.ts`) that refuses any `subagent` call targeting `asi-review-*` unless the relay wrapper is active and registered.
4. For V2 owned calls, perform relay start, child execution, and relay completion **wholly inside the wrapped `execute`** (removing V2 `execute.before` relay start and `execute.after` completion) so no double-start or double-complete is possible.

---

### 4. [MAJOR] Attack #3 — `asi-review-validator` will false-refuse on `variant: "default"`, and `session.hook("retry")` model switching bypasses `SessionRunnerModel.select`

**What breaks:**
1. **Variant normalization mismatch breaks `asi-review-validator`:** In `CFG`, `asi-review-validator` configures `"model": "opencode-go/hy4"` with **no `variant`** (`Agent.Info.model.variant === undefined`), whereas the other five `asi-review-*` agents set `"high"` or `"medium"`. Reading a session back from SQLite replaces missing `variant` with `"default"`, which flows into `SessionRunnerModel.resolve`, `session.hook("context")`, and the persisted assistant message. A strict `observed.variant === configured.variant` check (`"default" === undefined`) will fail closed on every validator run.
2. **Unaddressed `session.hook("retry")` model switch:** r2 §2.1 & §4.1 defend against `SessionRunnerModel.select` fallback and `experimental.model.resolve`, but miss `session.hook("retry")` calling `ctx.session.switchModel(...)`. The installed plugin `opencode-rate-limit-fallback-mapped` uses that exact hook to switch models mid-run on 429/5xx. Today `asi-review-*` is protected only by `excludeAgents` in `rate-limit-fallback.json` (a config-only guard).

**Evidence:**
- `CFG`: `asi-review-validator` has `"model": "opencode-go/hy4"` and no `"variant"` key.
- `B` `Lo` (SessionStore row decoder, `176588348`):
  ```js
  model: e.model ? {
    id: qu.make(e.model.id),
    providerID: uf.make(e.model.providerID),
    variant: Vm.make(e.model.variant ?? "default")
  } : void 0
  ```
- `B` `Cg` (`ModelResolver` variant lookup, `176655706`): `let s = r === "default" ? void 0 : r` — treats `"default"` and `undefined` identically for API requests, while `SessionRunnerModel.resolve` (`176666776`) preserves `ref.variant = "default"` into `session.hook("context")` and `OA.Started`. OpenCode's own `Session.switchModel` (`177418287`) normalizes `(yH.model.variant ?? "default") === (lH.model.variant ?? "default")`.
- `PLG/vendor/opencode-rate-limit-fallback-mapped/src/v2.ts:94-137`: registers `ctx.session.hook("retry")` and executes `await ctx.session.switchModel({ sessionID, model: toRef(target) })` + `event.decision = { retry: true, delay: 0 }`. (`rate-limit-fallback.json` currently lists all six `asi-review-*` in `excludeAgents`, which prevents fallback only while config stays intact.)
- **Permissions and `tools: { "*": false }` fidelity (verified):**
  - `B` `Fse` (`176472696`) converts legacy `agent.<name>.tools` (`{ "*": false, ... }`) into `permissions` entries **before** `Nse` (`176532885`). `ConfigAgentPlugin` (`VV`, `176412896`+) pushes top-level `permissions` first and agent `permissions` after, so `asi-review-*`'s own `Agent.Info.permissions` currently ends in deny rules covering `"*"` (resulting in zero tools in `Tool.snapshot`).
  - `B` `SessionContext.select` (`177347416`) computes `iH = Aq(fH.info.permissions, R.permissions ?? [])` and passes `iH` to `Tool.snapshot(iH, P)`. Because `jc` and `ZS` use `findLast`, any `allow` rule in `R.permissions` (inherited from `fH?.permissions` if `parentID` is set and `permissions` is omitted) **overrides** the agent's `"*": "deny"` and unlocks tools. Project saved allows (`PermissionSaved`, `176593762`+) are evaluated only after `b(y, z)` checks for `"deny"`, so saved allows cannot override `"deny"`.
- **`ctx.agent.get` return shape (verified):** `B` `Td.agent.get` (`177455859`) returns `{ location, data: AgentInfo }`. `fromPromise`'s `oe()` (`173417500`) only unwraps `{ data }` when the success schema has a single property named `data`. `D/types.d.ts:4207-4210` declares `AgentGetOutput = { location: LocationPublicRef; data: AgentInfo }` (two fields), so `ctx.agent.get` returns `{ location, data }` (not bare `AgentInfo`), whereas `session.create`, `session.get`, `session.prompt`, and `session.context` (`D/types.d.ts:4281-4294,4382-4384,4471-4473`) unwrap directly.

**Least-bad fix:**
1. Normalize model variants as `(v === undefined || v === "default") ? "default" : v` in every pre-inference and post-completion equality check.
2. In `session.hook("context")` for owned relay sessions, verify `event.agent === expectedAgent`, `event.model.providerID`/`id`/normalized `variant` match the resolved agent definition (catching `experimental.model.resolve` AND any `switchModel`), AND `Object.keys(event.tools ?? {}).length === 0` (catching any config or permission drift that exposes a tool). **Throw** before inference on any mismatch, and also throw on any **unbound** `asi-review-*` session reaching `context`.
3. Register `ctx.session.hook("retry")` (or monitor `session.model.selected` / reject on model mismatch in `context` and final assistant message) so any retry-time model switch on an owned reviewer session is blocked/refused even if `rate-limit-fallback.json` drifts.
4. Pass explicit `permissions: []` in `ctx.session.create` (in addition to omitting `parentID`) and assert `{ data }` extraction on `ctx.agent.get({ agentID })`.

---

### 5. [MAJOR] Attack #1 & #3 — `subagent` output schema `VW` mandates `status: "running"`, and `ToolOutput.truncate` can spill > 50 KiB provider outputs to disk

**What breaks:**
1. Built-in `subagent` declares output schema `VW = o({ sessionID: Go, status: x("running"), output: t })` (`B` `178259260`). Inside `Tool.execute`, `yp` (`B` `176634953`) validates `execute`'s returned `a.output` against `VW` via `V2(e.output, a.output)` **before** `tool.execute.after` and fails with `"Tool returned an invalid value for its output schema"` on any other `status` literal (such as `"completed"`).
2. r2 §3.2 line 98 states no *"success-shaped pending marker reaches the parent"*, while line 100 forbids fabricating a new status literal or clearing `VW`. Those two statements are in direct tension unless the `output` vs `content` split in OpenCode 2.3.2 is explicitly accounted for.
3. `SessionAttempt` (`B` `178649313`) pipes every tool result through `r.truncate` (`ToolOutput.truncate` @ `176620530`: `maxLines = 2000`, `maxBytes = 51200`). If Go's returned provider continuation/result ever exceeds 50 KiB or 2,000 lines and `metadata.truncated` is unset, OpenCode truncates `content` and writes the full text to `~/.local/share/opencode/tool-output/tool_...`.

**Evidence:**
- `B` `SubagentTool.Plugin` (`178259260`): `VW = o({ sessionID: Go, status: x("running"), output: t })`.
- `B` `yp` (`176634953`): validates `V2(e.output, a.output)` strictly when `e.output !== void 0`.
- `B` `T.toolExecution` (`178647541`):
  ```js
  let Me = St.content;
  if (!oi(Me)) return yield* re(Error(`Tool execution has no content: ${Be}`));
  yield* e.publish(Dl.Success, {
    sessionID: a.sessionID, assistantMessageID: m, id: Be,
    content: Me, ...St.metadata === void 0 ? {} : { metadata: St.metadata },
    executed: Ct.providerExecuted
  });
  ```
  **Key finding:** `Dl.Success` persists and delivers **only `St.content` and `St.metadata`** to the parent session and parent LLM — `St.output` is **not** passed to the parent model (it is only validated by `yp` and visible to `tool.execute.after` hooks).
- `B` `ToolOutput.truncate` (`176620530`): short-circuits cleanly if `l.metadata?.truncated !== void 0`.
- `PLG/systematic-routing-guard.ts:1431-1434`: reads `event.result.metadata?.sessionID` (not `output.sessionID`) and appends `\nsessionID="..."` to its internal `text` buffer if present.

**Least-bad fix:**
1. Keep `VW` unchanged on `subagent`. On successful Go admission, return:
   ```ts
   {
     output: { sessionID: child.id, status: "running", output: providerResult },
     content: providerResult,
     metadata: { truncated: false },
   }
   ```
   This satisfies `VW`, prevents `ToolOutput.truncate` from corrupting large Go continuations, avoids triggering `systematic-routing-guard.ts`'s `metadata.sessionID` append, and delivers **only** `providerResult` in `content` to the parent LLM. Update r2 §3.2 to document explicitly that `output.status: "running"` is a schema-only field never serialized into `Dl.Success` or shown to the parent model.
2. On any relay refusal, **throw** an `Error` containing the typed refusal from the wrapped `execute`. `fromPromise`'s `Q` (`B` `173427882`) converts thrown errors into `Tool.Error` (`fn`), bypassing `VW` output validation and surfacing the typed refusal cleanly to the parent.

---

### 6. [MAJOR] Attack #4 — Final-result provenance traps in `Session.context`, `SessionRunner` auto-continuations/retries, `Session.wait`, and text-part joining

**What breaks:**
1. **Persistence ordering is safe (verified),** but **four `Session.context` / `SessionRunner` behaviors can fool a naive final-message read:**
   - **Compaction erases `input.id`:** `Session.context` calls `SessionHistory.load` (`$n`, `B` `176587500`), which runs `ao(db, sessionID, "latest")` and drops everything before the latest completed compaction. If auto-compaction (`SessionRunner.runStep` -> `b.compact({ reason: "auto" })` or `recoverOverflow`, `B` `178658172`) runs on the reviewer child, `messages[0]` becomes `type: "compaction"` and the first user message disappears.
   - **Automatic `OutputLimit` continuation:** In `SessionRunner.runStep` (`B` `178658172`), when the model returns `finish === "length"`, OpenCode does **not** go idle; it automatically publishes a `synthetic` message (`kF`: `"Your last response hit the output token limit (stop reason: length)..."`) and runs up to two additional assistant steps (`se = so.create()`) before `Session.wait` resolves, leaving `[user, assistant(finish:"length"), synthetic, assistant(finish:"stop")]`. Reading the last assistant message would admit a truncated continuation fragment.
   - **Automatic `Retry` fresh assistant:** On a retryable 429/5xx where `jt.freshAssistant` is set (`B` `178658172`), `SessionRunner.runStep` allocates `se = so.create()` after the failed assistant record, leaving `[user, assistant(error/retry), assistant(finish:"stop")]`. r2 §4.3 says both *"unique terminal assistant response"* and *"no error/retry"*, without explicitly deciding whether a transient upstream retry that produced a prior failed assistant message should fail closed or be tolerated.
   - **Multi-text-part join mismatch:** OpenCode's own `Ln` (`B` `177253500`) joins non-empty assistant text parts with `"\n\n"`, whereas `R/plugins-v2/lib/relay-v2.ts:50` joins with `""`.
2. **`Session.wait` traps:**
   - **Do NOT use `resume: false` + `wait`:** `Session.wait` (`rn.awaitIdle`, `B` `177259612`) immediately returns if the session is not currently in `e` (active map). If `prompt` used `resume: false`, `wait` returns immediately as a no-op while the prompt sits unprocessed in the inbox.
   - **`awaitIdle` spans concurrent wakes:** `rn.awaitIdle` loops (`at(g.done).pipe(Ea, q(G(j)))`) until `e.get(j) === undefined`. If an external wake/prompt arrives while the child is running, `wait` does not return until *both* runs finish; only strict message-sequence inspection catches the second run.
   - **Unbounded query:** `$n` (`B` `176587500`) executes `.all()` with no SQL `LIMIT`.

**Evidence:**
- **Projection sync guarantee (`B` `EventBus.publish`, `176253000` & `rn`, `177259612`):** All `L.project` handlers run synchronously inside the SQLite `IMMEDIATE` transaction before `publish` returns or notifies subscribers. `SessionRunner.drain` (emitting `OA.Ended`) completes before `L.settled` (emitting `i$.Succeeded`), which completes before `ga(g.done, W)` resolves `awaitIdle`. Therefore, after `prompt` (default `resume: true`, which synchronously inserts the session into `rn`'s active map via `a.wake` before returning) followed by `session.wait`, the terminal assistant message is already durably projected in SQLite for `session.context`.
- `B` `$n` (`176587500`), `SessionRunner.runStep` (`178658172`), `Ln` (`177253500`).

**Least-bad fix:**
1. Remove the two-call `resume: false` option from r2 §2.2 steps 5–6 permanently. Use one `ctx.session.prompt({ sessionID: child.id, text: materializedPrompt })` (default `resume: true`) **after** binding `child.id` to the registration synchronously from `ctx.session.create`.
2. After `ctx.session.wait` completes, read `ctx.session.context({ sessionID: child.id })` and enforce an exact sequence invariant:
   - Reject any `compaction`, `synthetic`, `shell`, `skill`, `location-switched`, or second `user` message.
   - Require `messages[0].type === "user" && messages[0].id === input.id`.
   - Require `messages.length === 2` and `messages[1].type === "assistant"` (failing closed on `OutputLimit` continuations, multi-step runs, and later rounds; explicitly decide whether to keep strict fail-closed on prior `freshAssistant` error records or allow only error-only predecessors with identical `agent`/`model` and zero text/tool parts — strict `messages.length === 2` is safest).
   - On the terminal assistant message, require `time.completed !== undefined`, `finish === "stop"`, `error === undefined`, `retry === undefined`, zero `tool` parts, matching `agent` and `model` (with normalized variant), and at least one non-empty `text` part.
   - Join multiple non-empty text parts with `"\n\n"` matching OpenCode's `Ln` (`B` `177253500`) — or reject >1 text part if not observed in P1 — and check total byte length against Go's output bound before sending the `complete` frame.

---

### 7. [MAJOR] Attack #5 — No deadlock in 2.3.2, but lazy `context.signal` and unabortable `ctx.session.wait` risk orphan children and hangs

**What breaks:**
1. **Liveness holds (no parent/child deadlock):** `SessionAttempt` (`B` `178649313`) forks an independent Effect fiber per tool call; `SessionExecution` (`rn`, `B` `177259612`) tracks active runs in a per-`sessionID` `Map` with no global or parent-child lock; `EventBus` (`B` `176253000`) locks per `sessionID` aggregate. Up to `MAX_CONCURRENT_RELAYS=4` concurrent `subagent` calls in one parent turn can await their respective reviewer children without deadlocking the parent or starving child runners.
2. **Lazy `context.signal` cancellation trap:** In `fromPromise`'s `Q` (`B` `173427882`):
   ```js
   let v = !1, f = () => { if (v || !g) return; v = !0, Np(g, { signal: ... }).then(() => T.abort(), () => {}) };
   return Promise.resolve(a.execute(e, { ...R, get signal() { return f(), x }, ... }))
   ```
   OpenCode's user-interrupt `cancel` trigger (`g`) is **only subscribed if `execute` actually reads the `context.signal` getter**. Furthermore, on parent user interruption, `SessionAttempt`'s `R` (`B` `178649313`) waits only `tre = "5 seconds"` (`B` `178654192`) for graceful exit before force-interrupting the tool fiber.
3. **`ctx.session.wait` ignores `AbortSignal`:** `fromPromise`'s `r(k["session.wait"], e.session.wait)` (`B` `173417500`–`173428200`) accepts only `{ sessionID }` and passes no `signal` to `rp(M)`. Directly awaiting `ctx.session.wait` will hang until the child finishes even if the 2,700,000 ms relay deadline fires, the parent is deleted, the Go subprocess exits early, or the plugin is disposed.

**Least-bad fix:**
1. Read `const signal = context.signal` immediately at the top of the wrapped `execute` so OpenCode registers the graceful cancel hook.
2. Race `ctx.session.wait({ sessionID: child.id })` (and `ctx.session.context`) via `Promise.race` against an internal settlement/abort promise driven by: `context.signal`, the 2,700,000 ms relay deadline, parent/child `session.deleted`, provider early exit/failure, and plugin `dispose()`.
3. On any abort/failure while the child may still be running, invoke `ctx.session.interrupt({ sessionID: child.id, resume: false })` bounded to ~3 seconds (fitting inside OpenCode's `5 seconds` `tre` window) and settle once with the typed refusal.

---

### 8. [MINOR] Attack #6 — `gentle-ai` 5.0.0 compatibility holds; one `sync` / V2 hygiene caveat

**Verification (`U4` `v4.5.0` vs `U5` `v5.0.0`):**
- `internal/cli/review_opencode_transport.go`: **only** `/v4` -> `/v5` import paths changed. Wire schema (`gentle-ai.provider-transport/v1`), operations (`start`/`prompt`/`complete`/`result`/`refused`), nonce binding, `validateOpenCodeTransportAgent` (`asi-` stripped to `review-*` at boundary), `openCodeTaskHostOutputLimit` (`reviewResultArtifactLimit + 8<<10`), and 60-minute safety bound are identical.
- `internal/cli/review_transport_capability.go`: **only** `/v4` -> `/v5` imports changed. `GENTLE_AI_OPENCODE_RELAY_CONTRACT=gentle-ai.opencode-relay/v2-staged`, `opencode_provider_injected`, and `opencode.ParseRuntimeMajor` (`^(?:opencode |OpenCode )?v?([12])\.[0-9]+\.[0-9]+$`, accepting `2.3.2`) are identical.
- `internal/reviewerprovider/*` and `internal/opencode/*`: **only** `/v4` -> `/v5` imports changed.
- **Caveat:** `U5:internal/assets/opencode/plugins-v2/opencode-review-transport.ts` is byte-for-byte unchanged from `U4` and still assumes synchronous `child.status === "completed"` on `review-*` (failing closed on 2.3.2). Ensure `gentle-ai sync` during the 5.0.0 upgrade does not introduce `opencode-review-transport.ts` into the V2 derived plugin directory (and keep `review-*` denied in `gentle-orchestrator` while `asi-review-*` stays owned exclusively by `reviewer-relay-transport.ts`).

---

### 9. [INFO] Attack #7 — Is there a simpler design that meets all binding owner constraints?

**None on unmodified OpenCode 2.3.2.** Evaluated alternatives:
- **r1 (`execute.after` rendezvous + report suppression):** Disproven. No pre-enqueue `<subagent>` report veto hook exists in 2.3.2 (`B` `177257030`, `177342355`).
- **`tool.execute.before` short-circuit:** Impossible. `Tool.execute` (`B` `177191837`) runs `execute.before` then unconditionally runs `yp(b, ...)`; throwing in `before` fails the call and cannot return a successful provider capture result.
- **`ctx.session.generate`:** Violates binding owner constraints (not an ordinary `asi-review-*` session turn / different request kind `"generate"`).
- **`ses_aut_` session ID prefix with `parentID`:** Simpler diff than omitting `parentID`, but relies on an undocumented internal Automation prefix (`B` `169797154`) and is not safe as a security boundary.
- **Dedicated plugin tool (e.g., `asi_review_subagent`) instead of wrapping `subagent`:** Avoids `VW`'s `status: "running"` output schema friction and avoids mutating built-in `subagent`, but requires modifying parent orchestration instructions, gentle-ai Task-dispatch conventions, `gentle-orchestrator` permissions, and routing guard rules — strictly larger blast radius than wrapping `subagent`.
- **Upstream OpenCode primitive (e.g., `Session.create({ parentID, report: false })`):** Cleaner long-term (preserves UI nesting and parent-delete cascade without root-session side effects), but requires an upstream OpenCode release.

**Conclusion:** Route A **modified to omit `parentID` (with explicit opaque `title` and `permissions: []`), enforce `ctx.permission.assert` + depth/input guards, and incorporate fixes #3–#7** is the simplest viable design that satisfies all binding owner constraints on OpenCode 2.3.2 + `gentle-ai` 5.0.0 today.

---

## Required Additions to the P0–P3 Live Probe (r2 §7)

Before implementing S1–S4, extend the owner-run P0–P3 probe to verify these five newly identified runtime points:
1. **P0/P1 (Blocker #1 fix):** Confirm that `ctx.session.create` **without `parentID`** and **with opaque `title`** emits **zero** `<subagent>` reports in parent inbox, **zero** SQLite background job rows, and **zero** `session.renamed` / `SessionTitle.generate` invocations on both initial and later runs.
2. **P0 (Blocker #2 fix):** Confirm `ctx.permission.assert({ action: "subagent", resources: [requestedAgent], ... })` denies a fixture caller whose agent policy denies `asi-review-*`, and allows `gentle-orchestrator`.
3. **P1 (Major #4 & #5):** Include `asi-review-validator` (no `variant` in `CFG`) to confirm normalized `"default"` variant equality passes, and verify `{ output: { sessionID, status: "running", output }, content, metadata: { truncated: false } }` passes `VW` schema validation, bypasses `ToolOutput.truncate`, and exposes only `content` to the parent model.
4. **P3 (Major #7):** Trigger a real parent user-interrupt while the wrapped `execute` is awaiting `ctx.session.wait` and confirm `context.signal` fires and `ctx.session.interrupt` settles within OpenCode's `5 seconds` cancel window.
5. **P0 (Major #3):** Trigger a `tool.reload()` (or inspect after MCP startup) and confirm the wrapped `subagent` executor stays active, is not double-wrapped, and does not hold a stale `original` closure.
