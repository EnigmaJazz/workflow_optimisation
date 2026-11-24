# Q178 option 3 plan r3: S0 results folded in (2026-11-24)

Applies on top of `q178-option3-plan-r1.md` and `q178-option3-plan-r2-changes.md`. S0 kit and checks:
`docs/specs/q178-s0-reviewer-probe/` (tracker `af0d3c6`, `f9975a6`, `c309c56`). Run by the owner on OpenCode V2
2.3.2, throwaway roots `~/.local/share/opencode-v2-reviewer-probe`, port 4198, not under nono. Result: 0 failures.

## Facts established by S0 (r2 hypotheses resolved)

| r2 item | S0 result |
|---|---|
| 1 Auth | `serve` with `OPENCODE_SERVER_PASSWORD` refuses no auth and a wrong password (401), accepts `Basic opencode:<pw>` (200). |
| 2 Roots / project plugins | XDG + HOME overlay works. A planted `<location>/.opencode/plugins/` canary did NOT load with `OPENCODE_DISABLE_PROJECT_CONFIG=1`. `GET /api/plugin` lists only OpenCode built-ins plus the configured hook: no magic-context, no npm plugins (config `plugins: []`). |
| 3 Credentials | `opencode2 auth login` run under the reviewer roots stores the Google sign-in where the reviewer server reads it; `gemini-4-neon` answered. |
| 8 (H) context hook | `ctx.session.hook("context", e)` sees `e.system` (4 entries), exactly one user message with one text part, and `ctx.session.get()` returns the `metadata` set at create. sha256 of the text equalled `metadata.expectedSha256`. Replacing `e.system` in place took effect (model obeyed the replacement). A throw in the hook stopped the run: no assistant reply. |
| 10 Session API | `POST /api/session {agent, title, location:{directory}, metadata, permissions}` gives a parentless session (`parentID` null). `POST /api/session/:id/prompt {text}` returns 200 immediately; messages via `GET /api/session/:id/message` (`data[]`, assistant items `type:"assistant"`, text in `content[].type=="text"`; a terminal `type:"idle"` item carries `outcome` `succeeded`/`failed` and the provider `error`). `POST .../interrupt?resume=false` 200; `DELETE` 204, then GET 404. |
| Models | All six `asi-review-*` agents resolve and answer on the reviewer server. |

## New requirements from S0

1. **Provider key delivery.** The five `opencode-go` agents read `{env:POOL_PROXY_KEY}`. Without it every request
   fails `provider.auth 401` and the session ends `idle/failed`. The reviewer unit must receive `POOL_PROXY_KEY`
   (systemd credential or env file under a main-`read`-denied path) and the launcher must refuse to start when any
   `{env:NAME}` referenced by its config is unset (as the S0 launcher now does).
2. **Built-in tools stay loaded.** Plugin allowlisting cannot remove OpenCode built-ins (`opencode.tool.shell`,
   `write`, `edit`, `patch`, `subagent`, `webfetch`, `websearch`, `automation`, ...). Isolation therefore needs
   both: reviewer agent permissions deny every tool, and the isolation plugin refuses any `tool.execute.before` on
   the reviewer server. C1 proof must show the effective tool set is empty.
3. **Failure readback.** The relay treats a terminal `idle` with `outcome != "succeeded"` (or a provider `error`)
   as a refusal, never as an empty review. No fallback to the main instance.
4. **Message shape.** The relay reads V2 `type`-keyed messages (not `role`), concatenating `text` parts of the final
   assistant message only.

## Unchanged

Slices and sizes from r2 (S1 gentle-ai 5 compat; S2 reviewer server; S2w workflow config projection; S3 main
wrapper; S4 failure paths and runbook; ~1,300 lines). S0 is done. Still unverified (carry as (H) into the spec):
nono reviewer profile behaviour; systemd credential delivery for `POOL_PROXY_KEY`; event-stream completion versus
polling; behaviour on OpenCode 2.4.x (not installed).
