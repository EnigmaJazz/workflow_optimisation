# Q178 S0b contract probe: results (2026-11-25)

Kit: `docs/specs/q178-s0-reviewer-probe/` (`checks-s0b.sh`, `zz-s0b-hook.ts`), commit `2988376`.
Server: OpenCode V2 2.3.2 probe on 127.0.0.1:4198, disjoint roots, `POOL_PROXY_KEY` set.
Outcome: 0 failures. Raw JSON: `~/.local/share/opencode-v2-reviewer-probe/s0b/` (owner machine).

## Findings that change S3/S4

| # | Finding | Consequence |
|---|---|---|
| B0a | `GET /api/plugin` returns `[]` although two file plugins (`zz-s0-hook.ts`, `zz-s0b-hook.ts`) were loaded and logging. | The plugin list cannot be attested through the API. |
| B0b | `GET /api/agent` lists only the seven built-ins (`build`, `general`, `explore`, `plan`, `compaction`, `title`, `summary`). The six configured `asi-review-*` agents are absent, yet sessions created with them work. | The agent set cannot be attested through the API either. |
| B0c | Built-in `build` and `general` carry `{"action":"*","resource":"*","effect":"allow"}`. | The reviewer config must deny or disable every built-in agent, and the isolation hook must refuse any session whose agent is not one of the six. |
| B1 | Creating a session with agent `asi-review-risk` and a different model (`opencode-go/glm-5.3`) is accepted and stored. The server does not bind agent to model. | The isolation hook must compare the session's model and variant with the agent's configured model and refuse a mismatch. The main-side client must send no model, or the expected one. |
| B2/B6 | With an explicit title, the proxy saw exactly one routed request for the run. Experimental `wait` returned 204 after the run. Message pagination works (`limit`, `next`/`previous` cursors); items are newest first: `idle`, `assistant`, `user`. | Always send an explicit title. `wait` plus a paged message read is a usable completion path; the `idle.outcome` must be `succeeded`. |
| B3 | `GET /api/session` items carry `metadata`. `active` returns `{}` when idle. | The S4 sweep can select reviewer sessions by metadata. |
| B4 | A throw in `tool.execute.before` makes the tool part `error` and keeps the tool's output from the model (no hostname). But the run still ends `idle.outcome: succeeded`, and the model writes a reply about the failure. | A hook throw blocks a tool; it does not fail the run. The client must refuse the result if any tool part exists, whatever the outcome. Permissions still deny every tool (defence in depth). |
| B5 | Prompt bodies of 1, 4, 8 and 16 MiB were accepted with status 200, and the context hook saw each one intact (sha256 match). | The 16 MiB body limit is not the server's; S3 sets its own cap and the hook verifies the frozen-prompt hash. |

## Attestation: proposed definition (for spec r5)

The API cannot attest plugins or agents (B0a, B0b), so attestation moves to two sources the
main side controls or can check:

1. **Static, before start (owner-installed bytes):** the reviewer service's config file and
   plugin directory are written by the installer. The main-side wrapper checks, before each
   review, the sha256 of the reviewer `opencode.json` and the exact file list and hashes of its
   plugin directory against a manifest produced by the installer. Any difference refuses.
2. **Live, per server start:** the isolation plugin, at load, writes a self-report (OpenCode
   version, its own hash, the six agent ids with model and variant, the denied built-ins) to a
   file only it writes, under the reviewer state root; the wrapper reads it and compares it
   with the manifest. `GET /api/info` `version` must equal the manifest's version.

A missing, stale (older than the server's start) or mismatched self-report is a refusal.

## S0c (2026-11-25): what the isolation hook can see (Opus r5 required change 4)

Kit `checks-s0c.sh` + `zz-s0c-hook.ts` (`7f4e420`, fix `fca9612`). No model calls; 0 failures.

| # | Finding | Consequence |
|---|---|---|
| C-a | The `context` event carries `agent` and the **effective** `model` (`providerID/id:variant`; the variant sits inside `model`, there is no top-level `variant`). | The hook can bind agent to model at the context event, before inference. |
| C-b | With an explicit mismatched model at create (C2: `asi-review-risk` + `opencode-go/glm-5.3:default`), the context event shows the mismatched model. | Mismatch is detectable; the hook refuses it. |
| C-c | With no model at create (C3), the context event shows the agent's configured model (`google/gemini-4-neon:medium`) while the stored session `model` is `null`. | Compare the **context** model, not the stored session model, with config. |
| C-d | Plugin API cannot load agent config: `ctx.config` absent, `ctx.agent.list` → `[]`, `ctx.agent.get("asi-review-risk")` → not found. | Not an authority (same as B0b). |
| C-e | The plugin can read its own `$XDG_CONFIG_HOME/opencode/opencode.json` and recover all six agent → provider/model/variant pairs. `asi-review-validator` has no variant. | Use an independent file load (pinned by the S2a manifest hash) as the config source. A missing variant must be an explicit, named value in the binding, not a wildcard. |
| C-f | Plugin context exposes `session.create/prompt/wait`, `generate.text`, `experimental.generate`, `worktree`, `vcs`, `storage`, `websearch`. | Any allowed plugin can start sessions or model calls; the exact plugin allowlist and manifest are load-bearing. |

Result: no fallback needed for Opus change 4. The binding is feasible on V2 2.3.2.
