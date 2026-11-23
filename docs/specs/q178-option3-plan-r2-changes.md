# Q178 option 3 plan r2: changes from the Opus final-acceptance check (ACCEPT WITH CHANGES, 2026-11-23)

Applies on top of q178-option3-plan-r1.md. Unverified items marked (H).

1. Auth: built-in server password (always required; `Basic opencode:<password>`). Reviewer gets its OWN
   OPENCODE_SERVER_PASSWORD, stored in a file under a path main `read` denies (e.g. **/secrets/**), never env-forwarded.
2. Roots: `~/.local/share/opencode-v2-reviewer` (outside every main-profile allow/read root); XDG + HOME overlay as
   start-secure-opencode-v2:101-105; OPENCODE_DISABLE_PROJECT_CONFIG=1, OPENCODE_DISABLE_CLAUDE_CODE=1; reviewer
   sessions get `location` = empty non-git dir (sidesteps .opencode/plugins discovery (H)). Same V2_BIN.
3. Credentials (missing in r1): V2 stores them in the reviewer's own DB `credential` table; owner logs in against
   reviewer roots (or key files). Never copy OAuth rows between DBs.
4. nono: main profile adds the reviewer port; reviewer profile has no project roots, network limited to model
   providers (googleapis, 8788 proxy, models source).
5. Config: six agents projected by workflow `derive-v2-config.py` from `global-config/opencode.json` (new slice S2w,
   workflow repo). Sandbox `reviewer-relay-agents.jsonc` is stale; not a reference.
6. C1 proof: equal model, variant, prompt; empty effective tool set; permission differences only toward deny.
7. Accepted differences: no rate-limit fallback (rate limit -> refusal); no astra-sol-upgrade (no reviewer uses Sol).
8. Reviewer isolation plugin (~80 lines): system := TRANSPORT_ISOLATION_SYSTEM; exactly one user message with one
   text part; sha256 equals metadata.expectedSha256 set at create; only the six agents. (H) throw in context hook
   aborts the request; (H) no synthetic parts on direct prompts.
9. Main side: fetch client (no SDK in plugin deps); refuse any LOCAL asi-review-* session (defence in depth).
10. Async prompt: poll/events then GET /context; on abort/deadline/dispose POST /interrupt; sweep
    /api/session/active at relay start; delete reviewer session after readback.
11. gentle-ai 5.0.0 ships plugins-v2/opencode-review-transport.ts (same leak): `gentle-ai sync` must not install it
    in either root.

Slices: S0 owner probe | S1 gentle-ai 5 compat ~200 (parallel) | S2 reviewer server: launcher, nono, unit, password
file, credential runbook, isolation plugin ~350 | S2w config projection (workflow repo) ~120 | S3 main wrapper, fetch
client, guards, main nono port, local refusal ~400 | S4 failure paths, sweep, tests, runbook ~250. ~1,300 total.

S0 probe: throwaway `serve` with disjoint roots, new password and port, one diagnostic context-hook plugin; curl:
401 without auth; create with id, agent=asi-review-validator, metadata, empty location; context hook sees exactly one
replaceable user message and metadata; canary .opencode/plugins in location not loaded; prompt, poll /context,
/interrupt, delete; credential login; all six models resolve.
