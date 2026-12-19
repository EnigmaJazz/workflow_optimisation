# Q195 brief: native review and fixes first in OpenCode; the master sends to Codex itself

Owner direction 19/12/26. Purpose: less Claude Code and Codex usage from relays between tiers.

## Outcome

1. The OpenCode master builds the change, then runs the native review on the staged candidate under the
   recorded owner pre-approval (`sandboxctl consent-record`, D37). The master applies the bounded native-review
   corrections in OpenCode.
2. After the native review is approved, the master sends the candidate to Codex (Tier 4) itself, through a new
   fixed host tool. Tier 2 does not relay the diff or the spec.
3. Codex returns `PASS` or `FLAWS_FOUND` (roles/tier-4.md). On `PASS`, the master reports done to Tier 2. On
   `FLAWS_FOUND`, the verdict goes to Tier 2, which decides the fix route (Codex finding fixes go to the master).
4. Tier 2 still answers each permission prompt (Allow once) after it reads what the master does.

## Host tool (sandbox broker repository, owned by the sandbox Tier 2)

A fixed host tool, for example `host_codex_review`, that the master calls with a candidate reference only:

- Input: the staged candidate or result commit (full 40-hex base and head), the spec path, the Run id. No free
  shell text, no model choice, no extra arguments.
- Action: a Run-bound, one-shot Codex dispatch (the same contract as `scripts/dispatch-worker.sh --agent codex`:
  roles/tier-4.md prepended, read-only, reviews the unapplied diff, does not run tests). Codex effort follows the
  security level (memory: low, medium, high).
- Output: the Codex verdict returns to the master and also to the Run inbox, so Tier 2 sees every verdict.
- Permission: `ask` for the master (Tier 2 answers Allow once). Deny for every other agent.
- The brief that the tool sends carries the `Threat model:` line from the spec and the test evidence from the
  master's report.

## Workflow repository changes (owned by the workflow Tier 2)

- `roles/tier-5.md` Flow: build, native review and corrections, then `host_codex_review`, then report.
- `roles/tier-2.md` Delegating step 4 and `~/.claude/rules/delegation.md` step 4: Tier 2 dispatches Codex
  only for the spec and for escalations; the result review comes from the master.
- `global-config/opencode.json`: permission for the new tool on `gentle-orchestrator` (ask) and deny elsewhere;
  derive and verifier checks to match.

## Constraints

- Consent stays the owner's. The master uses only a recorded pre-approval that covers the exact candidate. On any
  `CONSENT_*` refusal it stops and reports (roles/tier-2.md step 9).
- The owner must record the daily consent for the scheduled labels at start of day (roles/tier-1.md D37).
- Native review first, Codex second. Codex reviews the post-correction candidate only.

## Risk and threat model

- **Risk class:** high. New host tool across the sandbox boundary; permission others consume.
- **Threat model:** in scope: a sandboxed agent that gets host execution or arbitrary Codex prompts through the
  tool; a Codex run without a Run binding (verdict lost); a review that skips the native review or consent.
  Out of scope: hostile models, hostile Orca output, enterprise adversaries.

## Route

D44: two plan drafts (OpenCode master, Antigravity Gemini) and a judge, then the Codex spec, then the build.
The sandbox Tier 2 plans and builds the host tool; the workflow Tier 2 changes roles and config after the tool
contract is fixed.
