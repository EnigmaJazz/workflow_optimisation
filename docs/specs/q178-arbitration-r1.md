# Q178 arbitration: route A r2 vs Antigravity red-team (r1)

Date: 2026-11-23. Rule: D17 (Jev skipped: needs owner consent and key; plans differ materially, which Antigravity's own blockers show) then D18 ladder step 1 (focused Opus high-effort subagent, read-only). Ladder steps 2 and 3 not needed: Opus and Antigravity agree on the design; the residual disagreement is a probe, not a plan conflict.

## Decision: adopt r3 = route A r2 + Antigravity changes + Opus additions

Tier 2 verified in the 2.3.2 binary: B1 (parentID set, no Job: raw `<subagent>` report still emitted) and B2 (permission.assert and subagent_depth live inside the built-in executor). Opus confirmed M3, M4, M5, M7 and the OutputLimit/freshAssistant part of M6 (compaction part unverified, moot: compaction.auto is false).

r3 changes to r2:
1. Child created WITHOUT parentID, explicit opaque title, permissions: [], location check against the plugin location.
2. Wrapper re-implements guards: ctx.permission.assert (action "subagent"), depth, refuse sessionID and model inputs.
3. Opus addition: pre-allocate the child id and bind the registration BEFORE create; disable first-match binding for owned calls (wrong-child race with 4 concurrent relays; core `bindMaterializedToChild` ignores an undefined parent).
4. Variant normalisation for readability AND validator (both lack a variant).
5. Synchronous, non-caching tool.transform; fail-closed routing guard (00-routing-guard.ts, S17 path); dispose() interrupts owned children.
6. Strict readback: exactly [user, assistant], finish stop, no error/retry/tool parts, text parts joined with "\n\n"; abort race with context.signal read at entry and bounded interrupt.
7. Return {output:{sessionID,status:"running",output}, content, metadata:{truncated:false}}; throw typed refusals.
8. Fidelity check at session.hook("context"/"model.request") (payload sufficiency is a hypothesis).

## Open risk (Opus, hypothesis, not in Antigravity's report)
magic-context treats a parentless session as PRIMARY: may inject prefixes or compress text after the relay's isolation step, and its historian may capture raw reviewer output. Must be disproved by probe before coding; mitigate otherwise.

## Probes before coding (owner installs a diagnostic plugin)
P1 parentless child: zero `<subagent>` reports, zero Jobs, no rename.
P2 VW passes; parent sees content only; readability and validator pass the variant check.
P3 final reviewer request is exactly TRANSPORT_ISOLATION_SYSTEM + materialised bytes; magic-context writes no primary-mode state or historian output.
Fold into P0: permission.assert parity. Prove in S3: interrupt, tool.reload.

## Slices (about 1,000 lines vs 780 in r2)
S1 gentle-ai 5 compat ~200 | S2a owned executor, guards, id binding, transform safety ~280 | S2b readback, fidelity, variant ~220 | S3 failure paths, interrupt, dispose, real host, docs, installer conf ~300.
S17 note: new plugins-v2/lib files need scripts/secure-launcher-v2.conf entries; owner reviews and installs.
