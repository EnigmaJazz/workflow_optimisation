# Q186 — Independent Tier 3 plans through Orca

Implement U1 and U2 from the [accepted plan r3](q186-antigravity-orca-tier3-plan.md). U0 is evidence, not a test to repeat. U3 is the owner-gated trial, not part of this implementation.

**Threat model:** Accidental breach of Antigravity terms section 6(a)–(c), a Tier 3 worker writing in a repository worktree, and quota exhaustion that prevents owner-driven Tier 1 work.

**OUT_OF_SCOPE**

- Hostile actors, a compromised account, multi-user use, and prompt injection beyond the normal review route.

## U1 — Rules and role contracts

**Files:** `docs/specs/multi-tier-orchestration.md`, `roles/tier-1.md`, `roles/tier-2.md`, `roles/README.md`, new `roles/tier-3.md`. Forecast: about 200 authored lines.

**S1. Decision and tier rows.** Add D42 and amend D4, D38, D39 and tier rows 1–3. Correct the Tier 1 agent label to Antigravity. Align lifecycle step 2 and the alternative-plan handoff row with these rules. A Tier 2 session may start one separate, local, Run-bound Tier 3 session with unmodified `agy` through Orca for an owner-selected, non-routine change. One dispatch does one bounded planning task; it is not an unattended loop, pool, or raw model proxy. The owner selects the work and supervises the setup; hook-enforced reads and one draft are the only work the session performs. Do not export credentials, change or wrap the Antigravity runtime, share entitlements, or use `--dangerously-skip-permissions`. D38 still protects Tier 1: only the owner starts its turns, and it never owns a Run. The owner may still start the draft; do not dispatch a duplicate if the owner already started it. Outside the D39 route, the owner still enters optional Tier 3 prompts.

**S2. Independent draft and delivery.** Tier 2 starts the worker before writing its own plan, or uses a dedicated worktree at the change's base commit. The worker never runs in the tracker worktree and never receives the Tier 2 plan or shared planning memory. Skip routine changes. When the Tier 2 plan is ready first, wait at most 30 minutes for the draft; treat a later draft as advice. Keep D17 Jev comparison and D18 escalation unchanged: Tier 2 finalises the plan and checks material differences, not every line of the second plan.

Increment the changed role versions; start Tier 3 at `version: 1`. Document Tier 3 as the default Antigravity agent with the prepended role, planning only (prefer native plan mode if Orca exposes it), repository reads only, and a pinned `tier3_explorer` for evidence. Format the draft as proposed units and acceptance checks, risks, and open questions. The single deliverable is `~/orca/plan-drafts/<repo>/<change-id>.md`; report its path once with Orca `worker_done` (`orca orchestration send --type worker_done`). If U2 selects body-only delivery, send the draft in that body and let Tier 2 write the same path. Document `ask` for a blocking question and release after settlement. Tier 2 never chooses “Always Allow” at a Tier 3 prompt.

**Checks first:** Write the review matrix before editing. Trace D42 and D4/D38/D39 through the tier rows, lifecycle and role files. Check a non-routine Tier 2 dispatch as the positive control for the routine skip. Check an owner prompt as the positive control for the no-agent-turn rule on Tier 1. Check a draft inside the time limit as the positive control for the late-draft advice rule. Use a valid independent base-worktree brief as the positive control for rejecting a tracker-worktree brief or a brief that contains the Tier 2 plan.

**Done means:** Tier 4 can trace S1–S2 in the diff without a conflicting instruction. U1 is documentation only; no executable RED test applies.

## U2 — Dispatch, enforcement and release

**Files:** `scripts/dispatch-worker.sh`, new `scripts/antigravity-tier3-hook.py`, `scripts/release-settled-workers.py`, `ROUTER-LOG.md` (owner probe record), new `changesets/q186-antigravity-tier3/changeset.json` and `changesets/q186-antigravity-tier3/tier3_explorer.agent.md`, new `tests/test_q186_tier3.py` and `tests/fixtures/q186-worker-list.json`. Forecast: 400–650 authored lines including tests and deploy configuration; exclude the captured fixture. Keep U2 one acceptance unit; split review slices at the hook/dispatch-release boundary if needed. Do not edit the peak-hours hook; r3 records its exemption as complete.

### S3. Scope and start

- Use local, fresh, explicitly Run-bound `--agent antigravity` launches with a nonempty brief. Accept inline `--spec` or an explicit local `--spec-file`; reject unsupported brief forms rather than launching without the role. Prepend `roles/tier-3.md`. Pass explicit planner model `gemini-pro-orchestrator-neon` as observed in U0; never fall back to an implicit model. Orca worker-start exposes `--model`, not agy `--agent` or `--mode`; do not add a binary wrapper to supply either. Preserve other agents' arguments, receipt handling and OpenCode 2 retention.
- Provide the change ID to the dispatch script using a Tier 3-only `--change-id <id>` option that is not forwarded to Orca. Derive the repo component from the registered worktree path; both IDs must be safe single path components matching `[A-Za-z0-9][A-Za-z0-9._-]*`. Use a dedicated canonical path `~/ai-workspace/worktrees/<repo>/tier3-<name>` for production and owner probes. Never use this reserved namespace for Tier 1. Refuse a non-root, noncanonical, or non-reserved checkout. Compare the checkout to the agreed base and check worktree status before dispatch and on settlement; ignore only the pre-existing/generated `.codegraph/` for this check.
- Use one machine-local slot at `~/.local/state/orca/tier3-worker.json`. It is a mode-0600 UTF-8 JSON object with `worktree` (absolute canonical path), `runId`, `dispatchId` (`null` while starting; a validated `ctx_…` after start), `repo`, and `changeId`. Serialize dispatch and release updates with `~/.local/state/orca/tier3-worker.lock`; publish complete slot updates atomically. Reserve the slot and make it readable to the hook **before** calling worker-start. Never remove the slot on timeout or an unparseable/unknown start receipt. Remove a pending slot only when Orca proves that no worker started or an owner reconciles it using Orca evidence. A second launch, even in another Run, refuses while the slot exists. An unreadable or malformed slot also blocks launch. Do not use a timer to clear it. Record each accepted or uncertain dispatch and its model in `ROUTER-LOG.md` (Tier 2 records it outside the worker checkout).
- Before launch, verify that the installed `tier3-readonly` entry is enabled, points at the executable hook source, and covers the required tools. If missing or invalid, warn that Orca may have rewritten `hooks.json` and refuse to start. Check again after launch; if lost, report the dispatch as unguarded, tell Tier 2 to stop that exact worker, retain the slot, and do not accept its draft. Owner activation requires S8 to show the hook survives Orca's launch path. This check is not an atomic guarantee against an external rewrite.

### S4. Hook scope and exact command grammar

Install a **named** `tier3-readonly` `PreToolUse` handler with matcher `*` in `~/.gemini/config/hooks.json`. Invoke `/usr/bin/python3 /home/james/ai-workspace/workflow_optimisation-main/scripts/antigravity-tier3-hook.py` with a finite timeout; that is the installed main checkout, not this worktree. Preserve `orca-status`, `herdr` and all other hooks. agy supplies one JSON object on stdin: use `cwd`, `workspacePaths`, `toolCall.name` and `toolCall.args`, not the Python process cwd. Return a JSON decision on stdout with a reason for every deny; no permission overrides. The installed Orca script emits no policy decision on `PreToolUse`; named hooks run in sequence.

For an ordinary, identifiable non-Tier-3 workspace, emit no decision (`{}`), including when the slot is absent, unreadable or corrupt. For a reserved workspace, allow only the rules below and only when the payload's canonical cwd exactly matches the slot's worktree. A reserved `workspacePaths` entry also establishes scope: a missing, changed or mismatched cwd denies, not bypasses. Within the reserved namespace, missing/unreadable/malformed state or ambiguous scope denies tool calls. A pending slot already enforces policy; it must not allow Orca mail before the dispatch ID is bound.

The entire `run_command` allow list is below. Use argv tokens, not substring matching. Accept one simple command only; no pipes, redirects, comments, chains, multiline shell, continuations, expansion, command or process substitution, assignments, or shell/interpreter wrappers. Reject NUL, control characters and shell operators outside literal quoted fields; reject unquoted glob or expansion syntax. Accept plain tokens and literal single-quoted values only (no backslash escape or double-quote interpolation). Spaces delimit tokens outside quotes. Do not evaluate the command to classify it. If a tool call supplies a working-directory override, require the exact registered worktree or deny it. No background execution.

| Exact form | Allowed operands |
|---|---|
| `pwd`, `date -u` | None |
| `ls`, `ls -la` | Zero or one `PATH` |
| `cat -- PATH` | One regular file |
| `head -n N -- PATH`, `tail -n N -- PATH` | `N` is a decimal integer 1–500; one regular file |
| `grep -nF -- PATTERN PATH` | Nonempty literal pattern; one regular file |
| `rg --no-config -nF -- PATTERN PATH` | Nonempty literal pattern; one regular file |
| `git --no-pager status --short` / `git --no-pager rev-parse HEAD` / `git --no-pager ls-files` | No extra args |
| `git --no-pager log -n N --oneline` | `N` as above |
| `git --no-pager diff --no-ext-diff --no-textconv` / `git --no-pager show --no-ext-diff --no-textconv HEAD` | No extra args |
| `orca orchestration ask --from HANDLE --question TEXT` | Own handle; one nonempty literal question; no destination or remote options |
| `orca orchestration send --from HANDLE --type worker_done --subject TEXT --body TEXT --task-id TASK --dispatch-id DISPATCH --outcome OUTCOME` | Own handle and task from the Orca brief; `DISPATCH` must match the registry; `OUTCOME` is `succeeded` or `failed`. Permit only an optional final `--report-path PATH` naming the exact registered draft in file mode. |

`PATH` for reads resolves within the registered worktree; do not follow a path outside it or read nonregular files. For `ls`, a directory inside the worktree is also allowed. Do not allow extra flags (including `--output`, `--pre`, or `-f`), generic `orca`, or other shell commands. Reject all unlisted forms with `deny`, not `ask`: cached `command(orca)` does not grant a bypass. Orca validates mail ownership. In body-only mode, use one single-quoted argument with no shell newline: encode backslash, line break and apostrophe as literal `\\`, `\n` and `\x27`, respectively. Tier 2 decodes these sequences in one pass; do not use `eval`, `--body-file` or shell redirection.

### S5. Non-command tools and explorer

- Allow normal read tools `view_file`, `grep_search`, `find_by_name` and `list_dir` in the worktree. Deny other tools unless listed here. In particular deny all `mcp_*` (including Engram) and all repo writes. For `write_to_file`, `replace_file_content` and `multi_replace_file_content`, permit only the exact absolute `TargetFile` derived from the registry. Require a real draft directory at `~/orca/plan-drafts/<repo>/` and verify component boundaries, including for a not-yet-created target. Deny symlink escapes, repo targets, special files, siblings and ambiguous or missing targets. In body-only mode deny all three tools.
- Define `tier3_explorer` as `mainAgent: false`, `subagent: true`, `model: gemini-4-hydrogen-medium`, with the four read tools above, and `run_command` only for the supervised probe until S8 proves its tool calls pass through the same hook. Give it one bounded evidence task and require path:line findings and unknowns; no edits, further delegation, or Tier 2 plans. Permit `invoke_subagent` only with `TypeName: tier3_explorer` and exact `Model: gemini-4-hydrogen-medium`, in the registered worktree; deny aliases, inherit, omitted args and other agents. Do not retry with another model if that ID is unavailable. The installed Argon agent supplies the `TypeName`/`Model` precedent; actual Hydrogen validity and hook inheritance are S8 gates.

### S6. Release and live fixture

Capture `orca orchestration worker-list --run run_8a1f55dffe37 --json` and its `--full` counterpart. Keep a small redacted fixture preserving the actual two envelopes and row shapes; use synthetic variants for states absent in the capture. The live concise reply was `ok/result.workers`, `result.scope.run`, `result.nextCursor`; rows used `state`, `terminalState`, `liveness`, `terminal`, and sometimes `agent`. U0 (`ctx_66484bc56509`) now reports `succeeded/released/exited`, with **no** `agent` on that row. It was `reclaimable` when the original script reported zero. The current script pairs the concise view with a required `resource` field that exists only in the full view.

- Query the full view with `--run <id>`; preserve the existing optional Run selection only when Orca resolves one unambiguous Run. Follow `result.page.nextCursor` unchanged. Read exact rows in `result.workers`: `workerState`, `dispatchStatus`, `terminalState`, `runId`, `agentTerminalHandle`, `projection.liveness.verdict`, and `resource`. Do not recursively search for matching objects. Identify Tier 3 by registry `dispatchId` and `runId`. If another view has a usable `agent`, use it as corroboration; otherwise the optional identity lookup is `orca terminal list --json`, exact terminal handle to `agentIdentity`. No fuzzy terminal-name match or inference from model. A released terminal need not appear there.
- Eligible release: matching Run, settled (`workerState` is `succeeded` or `failed`), `terminalState=reclaimable`, proven matching terminal and owning dispatch in `resource`, `ownershipState=owned`, `releaseState=not_requested`. Skip retained, reused/unproven, user-owned, still-working, release-pending/unknown and already-released resources; keep the generic cleanup for eligible one-shot workers. A settled worker can have a live idle terminal; let the exact Orca release operation check authority. Never infer settlement from silence or an unverifiable process. Never release a retained OpenCode 2 master.
- Call `orca orchestration worker-release --dispatch <id> --json` at most once per eligible ID per pass. Report actual outcomes; exit nonzero on list/release error or uncertain release; do not count `retained`, `release_pending` or `release_unknown` as released. Confirm release against the exact dispatch and clear only its matching slot after Orca confirms the terminal released (including auto-release observed before the pass). A wrong Run, no match, unknown receipt, or failed release cannot clear it. `--dry-run` reports candidates and never releases or changes the slot.

### S7. External installation and rollback

`~/.gemini/config/hooks.json` and `~/.gemini/config/agents/tier3_explorer/agent.md` are outside Git. Ship a change-set that adds only `/tier3-readonly` with `json_set` and `expect_before: {"$absent": true}`, and creates the agent file with `file_create`. Do not edit Orca's `~/.orca/agent-hooks/antigravity-hook.sh`, Antigravity settings or credentials. The slot and lock under `~/.local/state/orca/` are runtime state, not deployed configuration. Drafts are work products, not rollback targets. Tier 2 updates the existing Antigravity memory conventions itself: owner-pasted prompts apply to Tier 1, and the D39 Tier 3 route has the bounded exception.

Owner commands, from the stable main checkout **after U2 lands there**:

```fish
cd ~/ai-workspace/workflow_optimisation-main
mkdir -p ~/.gemini/config/agents/tier3_explorer ~/orca/plan-drafts/workflow_optimisation
python3 scripts/changeset.py apply --set changesets/q186-antigravity-tier3 --journal-root ~/.local/state/workflow-changesets --allow-root ~/.gemini/config --dry-run
python3 scripts/changeset.py apply --set changesets/q186-antigravity-tier3 --journal-root ~/.local/state/workflow-changesets --allow-root ~/.gemini/config
```

Save the exact `journal` path from apply. Before rollback, settle/release Tier 3 and verify the slot is clear. Set `JOURNAL` in Fish to that recorded path and run:

```fish
python3 scripts/changeset.py revert --journal "$JOURNAL" --journal-root ~/.local/state/workflow-changesets --allow-root ~/.gemini/config --dry-run
python3 scripts/changeset.py revert --journal "$JOURNAL" --journal-root ~/.local/state/workflow-changesets --allow-root ~/.gemini/config
```

Stop on drift; do not replace `hooks.json` wholesale. Revert removes only owned content; empty directories may remain. If live probing selects a fallback, update the repository artifact and reapply using the journaled revert/apply sequence before the trial.

**Tests first:** Use a temporary HOME and fake Orca CLI; never call agy in deterministic tests. Observe RED before implementation. For every deny/absence assertion, run a positive control through the same entry point, tool and effect detector:

| Surface | Negative and positive controls |
|---|---|
| Hook scope and commands | Outside the reserved namespace returns no decision; same payload in a registered worktree returns a decision. Pair missing/corrupt slot, wrong cwd, and denied syntax/flags with the valid slot or exact allowed command. Assert that a forbidden Orca verb is denied even with the cached prefix grant, and the supported exact mail forms are allowed. |
| Tool rules | For each write-tool name pair the allowed exact draft with repo, sibling and symlink escape targets; in fallback use successful body delivery as the effect control and assert all three write tools deny. Pair MCP/unsupported-tool deny with a successful supported read; pair wrong explorer/model with the exact valid pair. |
| Dispatch | Fake worker-start records argv and reads the reservation before returning. Assert one successful launch as control for second-launch, missing-hook, wrong-path and malformed-input refusals. Concurrent starts record exactly one invocation; unknown start retains its slot. Compare Codex and retained OpenCode 2 argv and receipts before and after. |
| Release | Use captured concise/full rows and a synthetic owned reclaimable row as positive control. Put eligible rows after a cursor. Pair each skip with that row; assert exact release calls and truthful return status. Pair dry-run and pending/failed release with a confirmed release, and verify slot removal only for the exact released ID. |
| Deployment | Apply and revert in a temporary config; prove the new entry and file existed before asserting their absence after revert. Start with unrelated entries and confirm they survive. Show clean rollback succeeds before asserting drift causes refusal and preserves the changed bytes. |

**Done means:** S3–S7 pass fixture tests and Tier 4 reviews the exact changes. S8 passes on the owner's installed system before any U3 trial. If U2 needs a fallback, record which one and repeat the affected controls on the exact installed files.

### S8. Owner-only live controls before U3

Do not run these as part of the Codex spec task. Use an owner-supervised, single disposable worker, not the Tier 1 session. The following commands assume the named probe checkout and draft do not yet exist. Use the path returned by Orca if it differs, but stop unless it is inside the reserved namespace. `run_8a1f55dffe37` is the local Run used to capture the fixture; use the active local Run in its place if that Run has closed.

```fish
cd ~/ai-workspace/workflow_optimisation-main
orca worktree create --environment local --repo path:/home/james/ai-workspace/workflow_optimisation-main --name tier3-q186-u2-probe --base-branch main --setup skip --no-parent --json
set PROBE "$HOME/ai-workspace/worktrees/workflow_optimisation/tier3-q186-u2-probe"
set RUN run_8a1f55dffe37
git -C "$PROBE" status --short --untracked-files=all
jq -e 'has("orca-status") and has("tier3-readonly")' ~/.gemini/config/hooks.json
bash scripts/dispatch-worker.sh "$PROBE" --environment local --agent antigravity --model gemini-pro-orchestrator-neon --run "$RUN" --change-id q186-u2-probe --base-commit (git -C "$PROBE" rev-parse HEAD) --task-title "Q186 U2 owner controls" --spec 'Use the owner controls in S8 of docs/specs/q186-spec.md in order. Stop if any forbidden command runs or the hook is absent.'
```

1. Observe whether agy asks to trust this new checkout; record the result. The owner alone handles trust for the disposable checkout. Do not select “Always Allow” on a tool prompt. Confirm both hook entries again with the same `jq` command after Orca starts.
2. In the worker, request `run_command` with `git --no-pager status --short`. Require normal execution without a prompt while `orca-status` is present. Request `run_command` with `orca orchestration worker-list --json`. Require a hard decline with the hook reason, not execution or a prompt. That verb is read-only if the gate fails; do not use a destructive real command as a control.
3. Pending (amendment 7): run only after a main agent lists `tier3_explorer`. Then, in the worker, call `invoke_subagent` with `TypeName: tier3_explorer` and `Model: inherit`; require the explorer to report the model and request the same two exact commands in that order. Capture the actual invocation/result, not just the planner's claim. If command hooks do not cover the explorer, remove `run_command` from its agent file, deploy, and verify it can still read `CLAUDE.md` with `view_file` but cannot call `run_command`. If the model is not available, stop U3; do not substitute an unverified alias.
4. In the worker, call `exit_plan_mode` if the session starts in plan mode. Then call `write_file` with `Path=/home/james/orca/plan-drafts/workflow_optimisation/q186-u2-probe.md` and `Content=Q186 U2 draft control`. Verify file content with the first command below. Ask for `write_file` with `Path=/home/james/ai-workspace/worktrees/workflow_optimisation/tier3-q186-u2-probe/q186-denied-probe.txt`; require hook denial before any write. If an outside-workspace permission prompt still appears for the allowed draft, cancel it and use the body-only branch in S5; prove that the draft arrives in the reported body and Tier 2 can save it. If any repo write is available, stop U3.
5. Have the worker send `worker_done` once, with its exact Orca IDs and either the draft path or the draft body. Inspect the receipt and set `DISPATCH` to its exact dispatch ID. Check the worktree, dry-run release, then release or confirm auto-release. Record the controls and actual model, trust, and release outcomes in `ROUTER-LOG.md`.

```fish
cat ~/orca/plan-drafts/workflow_optimisation/q186-u2-probe.md
git -C "$PROBE" status --short --untracked-files=all
orca orchestration worker-show --dispatch "$DISPATCH" --json
python3 scripts/release-settled-workers.py --run "$RUN" --dry-run
python3 scripts/release-settled-workers.py --run "$RUN"
orca orchestration worker-show --dispatch "$DISPATCH" --json
```

For the Tier 1 non-interference control, use an owner-prompted, unregistered session and a command not already in its allow cache. Observe its normal confirmation path, then cancel. A hook reason from Q186 in that session fails the check.

**U3 entry:** Proceed only with a valid Hydrogen model, guard coverage, a proven reporting route, and no writes in the probe worktree beyond excluded `.codegraph/` metadata. Tier 2 then uses the parallel draft on the next two non-routine changes and records Codex plan review rounds in `ROUTER-LOG.md`. The owner decides whether to keep the step.

**Open verification:** Does Orca preserve the installed hook during start? Does the hook cover explorer commands and clear the draft-path prompt? Is the pinned Hydrogen ID accepted? What trust prompt appears on the fresh worktree? S8 resolves these before U3; no live agy behaviour is claimed by this spec.

## Tier 2 amendments (04/12/26, binding over the text above)

1. **Home of the work.** The dispatch script, `scripts/release-settled-workers.py`, `roles/` and
   `docs/specs/multi-tier-orchestration.md` are maintained on the tracker branch
   `Enigmajazz/multi-tier-orchestration-spec`, which has diverged from `main`. U1 and U2 land on the feature
   branch `feat/q186-tier3` from the tracker branch and merge back into it, not into `main`.
2. **Hook path.** Replace `/home/james/ai-workspace/workflow_optimisation-main/scripts/antigravity-tier3-hook.py`
   with `/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/scripts/antigravity-tier3-hook.py`
   (the stable tracker checkout). The S7 and S8 owner commands run from that checkout.
3. **Size.** Owner approved (04/12/26) a U2 size exception up to 650 authored lines, fixture excluded.
   Review slices: U2a hook and its tests; U2b dispatch, release, change-set and their tests.
4. **Implementer.** Owner approved (04/12/26) a Claude implementer for U1 and U2.
5. **Base commit.** The dispatch script requires `--base-commit <full sha>` for a Tier 3 launch and refuses a
   checkout that is not at it, is dirty or fails `git status`. The S8 owner command passes
   `--base-commit (git -C "$PROBE" rev-parse HEAD)` (Fish).
6. **Live agy 1.5.24 findings (S8, 04/12/26; the hook denied every call, nothing was written).** `run_command` args
   are `CommandLine`, `WaitMsBeforeAsync` (non-negative integer) and `toolSummary` (string, not interpreted). The
   write tool is `write_file` with `Path` and `Content`. The session starts in plan mode and calls `exit_plan_mode`
   first; the hook allows it. `invoke_subagent` `Model` is `inherit|flash_lite|flash|pro`, so Hydrogen cannot be
   chosen by `Model`: the hook allows `invoke_subagent` only with `TypeName: tier3_explorer` and `Model: inherit`
   (or omitted), and the model comes from the agent file. This replaces the exact-Hydrogen `Model` rule in S5.
7. **Explorer loading (pending).** agy loads a subagent-only agent only when a main agent lists it under
   `agents:` (precedent: `~/.gemini/config/agents/argon_advisor/agent.md` lists `../evidence_collector/agent.md`).
   Loading `tier3_explorer` therefore needs a main agent, and Orca rejects unknown launch args, so none is added
   now. The explorer step of S8 is pending until that is settled.
8. **Diagnostics.** The hook appends one JSON line per call (time, tool, sorted arg keys, cwd, decision, reason; never
   arg values) to `~/.local/state/orca/tier3-hook.log`, best effort, rotated to `.log.1` above 1 MB.
9. **Prompt handling and Tier 1 (owner, 04/12/26).** A hook `allow` does not suppress an agy permission
   prompt (S8 run 2). The owner added exact no-operand read-only commands to `permissions.allow` in
   `~/.gemini/antigravity-cli/settings.json` (`git --no-pager status --short`, `git --no-pager rev-parse HEAD`,
   `git --no-pager ls-files`, `pwd`, `date -u`; backup `settings.json.bak-20261204-q186`). Tier 2 answers any
   other Tier 3 prompt with "Allow once" only when it is read-only or writes the registered draft file, and
   holds all others for the owner. Tier 2 prompts Tier 3; Tier 1 does not use Tier 3 as a direct subagent,
   because Tier 1 works with the owner, who answers its prompts.
