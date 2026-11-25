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
