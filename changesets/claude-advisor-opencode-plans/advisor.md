# Advisor

The advisor is billed per call and receives the caller's whole conversation, so a call from a long
session costs the size of that session. Use the escalation ladder below instead. This rule
replaces the harness's default advice to consult before starting and before declaring done.

## When to escalate

1. **Stuck.** The same failure, error or typed refusal returns after a change meant to fix it; a
   retry hook fires (for example a "Jev-retry" notice); or a second dispatch round on one blocker
   brought no new evidence. A retry hook counts only when the cause is not already known: a known,
   self-inflicted failure (for example a command that killed its own shell) is fixed, not escalated.
2. **A genuine discrepancy between recommended plans.** Two plans, designs or pieces of advice
   conflict and the evidence in hand does not settle which is right.
3. **Final acceptance of a plan for a big change.** Before a large or high-risk plan is locked and
   delegated (Task Size "large", or a Risk line naming a high-risk item). Small and routine work
   does not qualify. The Opus review is of Tier 2's initial plan, before it goes to Codex for the
   spec (D1); the fine-grained code plan is checked against that spec by the OpenCode
   `advisor-spec-pre`, not by Opus.

Outside these points, decide without escalating: raise effort, add a check (test, build, script)
or ask the owner one question instead. A cause stated without evidence is still a hypothesis;
label it as one.

## The ladder

1. **Focused Opus subagent (all three triggers).** Dispatch an Opus subagent at high effort with
   a self-contained brief on this problem only: the question, the options with their evidence,
   what was tried and what it showed, and the files it may read. It does not call the advisor.
   Its answer is evidence, checked by the usual pre- and post-change checks (tests, builds,
   verifier), not approval.
2. **Codex contrasting view (trigger 2 only, after step 1).** If the conflict remains, dispatch a
   Run-bound Tier 4 Codex review with each plan and its evidence, asking for the case against
   each. Codex reviews and does not run tests.
3. **Advisor, from a fresh subagent (only when steps 1 and 2 leave it unresolved).** Start a new
   subagent whose brief carries the problem and the findings of the earlier steps, at most about
   15K tokens. Its first and only action is `advisor()`, before any other tool call, and it
   returns the advice verbatim. Never call `advisor()` from the main session or from a subagent
   that has already used tools, unless the owner asks for it.

Run the read-only checks the advice names in one batch, then act on them. If the advice
contradicts evidence already in hand, state the conflict in one more step-3 call instead of
switching silently.
