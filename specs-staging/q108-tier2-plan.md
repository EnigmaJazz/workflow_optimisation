# Q108 — Tier 2 initial plan (written 2026-11-21, before reading the Antigravity alternative)

Goal: D37 as amended 2026-11-21. Owner pre-approves review consent at the start of the day, native review
runs on staged work through the day, and the final apply and commit happen with the owner.

## What the code already gives us (read 2026-11-21)

- `broker/src/review-consent.ts:11-16`: consent is per **owner-declared change label**, expires at the end of
  the confirming local day, and one owner statement may name a **list** of labels. There is deliberately no
  project-, lane- or wildcard-level blanket form.
- `broker/src/types.ts:575`: a staging chain stores its owner-declared label; review start on a chain consumes
  a label-only (legacy) consent record for that label (P1e t3). A payload `label` from an agent is refused.
- `review-consent.ts:94-99, 226`: one review start per **arm**. Only an owner re-arm clears it.
- Q162 candidate records (`--commit` / `--branch`) pin a sha **at recording**, so they cannot pre-approve a commit
  that does not exist yet. They fit direct-route commits at commit time, not the start of the day.

## Binding decision (recommended)

**Bind by label, using the existing label-only chain consent.** At the start of the day, Tier 1 and the owner
pick the day's changes and give each a label (the queue id, for example `q108`). The owner runs one
`sandboxctl consent-record <projectDir> q108,q173,... "<note>"` per repository. Tier 2 creates each staging chain
with that label. A review start on the chain consumes the matching record during the day.

Rejected:
- **Repository-wide "today" scope.** It is a blanket form that the consent module rejects on purpose
  (`review-consent.ts:12-13`). It would also cover unscheduled work.
- **Q162 commit or branch records at the start of the day.** The commit does not exist yet, and a branch is pinned
  to its tip at recording.

Consequences:
- Work that was not scheduled that morning has no consent. Its review stops and reports. The owner adds its label
  with one more `consent-record`, or it waits for tomorrow.
- **Re-review after a correction needs a re-arm.** One arm funds one review start. This is the one real gap in
  "runs throughout the day without the owner". The options are for the spec to settle: (a) the owner re-arms when
  told (accepting the interruption), or (b) let a correction on the same review lineage continue under the
  original arm, if gentle-ai's lineage model allows it without a second start. **Check first** whether a correction
  cycle on an existing lineage calls `reviewStart` again. If not, there is no gap.
- Direct-route (D40) commits keep Q162 commit consent, recorded at commit time, when the owner is present anyway.

## Work units

- **U1, workflow repo, roles and prompts (about 150 lines, no code).** The daily routine in `roles/tier-1.md`:
  schedule, label, the per-repository `consent-record` command, and an end-of-day sign-off for apply and commit.
  `roles/tier-2.md`: create chains with the scheduled label; review dispatch briefs carry the step-9 consent line.
  `roles/tier-5.md` and the deployed prompts (gentle-orchestrator, pm-odd, pm-systematic in
  `global-config/opencode.json`): run native review on a staged candidate when it reaches review; on any `CONSENT_*`
  refusal or consent prompt, stop and report and never answer. Remove the "owner present" and "relay consent live"
  wording. Contract tests (needles with positive controls) in `tests/`. Deploy: verifier or `derive --apply`, then
  the owner restarts.
- **U2, sandbox repo, only if the check above finds a gap (size set by the spec).** Either a re-arm helper so the
  owner can re-arm with one command from a report, or same-lineage correction continuity. Belongs to the sandbox
  Tier 2, after Q167 and Q173 on the same consent path.
- **U3, trial.** One real scheduled change, start to finish: morning record, staged work, review during the day
  without an owner prompt, end-of-day apply and commit. Record the evidence in `docs/TODO.md` Q108.

## Risks and cuts

- **Risk:** a mislabelled chain consumes another change's consent. Mitigation: the label is owner-declared and
  stored on the chain (agents cannot set it), and the morning list is the owner's.
- **Risk:** prompt drift re-introduces agent-granted consent. Mitigation: the step-9 line, Q173 enforcement, and a
  contract test.
- **Cut (YAGNI):** no repository-wide consent, no new consent kinds, no automatic re-arm, no dashboard.
