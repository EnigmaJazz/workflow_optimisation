# Q178 probe: runbook (owner actions, Fish)

Source: `zz-q178-probe.ts` (this folder). Diagnostic only. Sends one harmless nonce prompt per run; prints no headers or reviewer content. It wraps built-in `subagent` ONLY for prompts starting `Q178-WRAP-PROBE`; every other call passes through.
Not an S17 deliverable: it never enters the sandbox repo. You install and remove it by hand.

## 0. Install (V2 live config; local plugins sort before npm plugins, `zz-` loads last of the local ones)
```fish
set P ~/.local/share/opencode-v2/config/opencode/plugins
cp ~/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/docs/specs/q178-probe/zz-q178-probe.ts $P/
touch /tmp/q178-mark
systemctl --user restart secure-opencode-v2.service
journalctl --user -u secure-opencode-v2.service -n 40 --no-pager | grep q178-probe
```
Expect `[q178-probe] loaded` and `wrapped subagent for Q178-WRAP-PROBE sentinel prompts`. If `bun`/`zod` import fails, the plugin is disabled and nothing else changes.

## 1. Drive it (from OpenChamber / a primary session that may call plugin tools; the global deny may hide the tool, so use the orchestrator session)
Ask the session to call, in order, and paste back the full JSON each returns:
1. `q178_probe {mode:"assert", agent:"asi-review-risk"}`, then the same with `agent:"general"` (P0: orchestrator allowed, others ask or denied).
2. `q178_probe {mode:"run", agent:"advisor-spec-pre"}` (P1 and P3 with a non-relay agent that has no variant, like the validator).
3. `q178_probe {mode:"report", childID:"<id from step 2>"}` about 60 s later (late `<subagent>` report or rename).
4. `q178_probe {mode:"run", agent:"asi-review-readability"}` (real reviewer agent, no variant; the installed relay will likely refuse or intervene, which is itself evidence).
5. `q178_probe {mode:"run", agent:"advisor-spec-pre", preallocate:true}` (does `id` pre-allocation work and is the id kept).
6. P2: ask the session to call the `subagent` tool with agent `general`, prompt exactly `Q178-WRAP-PROBE`, and quote the result verbatim; then again with prompt `Q178-WRAP-PROBE-BIG` and say whether it sees `END-MARKER-Q178` and any truncation notice.

## 2. Pass criteria
| Probe | Pass |
|---|---|
| P1 | step 2/4: `child.create.parentID` absent; `parent.context.after.newSubagentReports` = 0 and still 0 in the late report; `renamed:false`; `child.context.shape` = `user,assistant` with finish `stop`, no error/retry, one text part; `nonceEchoed:true` |
| P2 | no schema error; parent quotes `CONTENT-FIELD-MARKER-Q178` and never `OUTPUT-FIELD-MARKER-Q178`; BIG result ends with `END-MARKER-Q178`, no truncation notice |
| P3 | `hooks.modelRequest.hasSectionSign:false`; `hasNonce:true`; message hashes equal `hooks.contextHook` hashes (nothing rewrote text after the context hook); `topKeys` shows where system/messages live; `hasIsolationMarker` is false for the non-relay agent (expected) |
| P0 | `assert` allowed for the orchestrator, refused or ask for a caller whose policy denies `asi-review-*` |
| Variant | `child.create.model.variant` and `child.get.after.model.variant` for readability and validator: record what shows (`default` vs absent) |

## 3. Out-of-band checks (magic-context and Jobs)
```fish
# files touched by magic-context since install (primary-mode state or historian output would show here)
find ~/.local/share ~/.config -newer /tmp/q178-mark \( -iname '*magic*' -o -iname '*cortexkit*' \) 2>/dev/null | head -30
# the child must be a root session and no background job rows may exist for it
set DB (find ~/.local/share/opencode-v2 -name 'opencode.db' | head -1)
sqlite3 $DB ".tables" | tr -s ' ' '\n' | grep -i -E 'job|notif|report|subagent'
sqlite3 $DB "select id,parent_id,title from session where title='Q178 probe' order by rowid desc limit 5;"
```
Then `sqlite3 $DB "select count(*) from <table>"` on the job/report tables, before and after a run: must not grow for the child id. Send me the outputs.

## 4. Roll back
```fish
rm ~/.local/share/opencode-v2/config/opencode/plugins/zz-q178-probe.ts
systemctl --user restart secure-opencode-v2.service
```
Child sessions titled `Q178 probe` can be deleted from the UI; they hold only the nonce prompt.
