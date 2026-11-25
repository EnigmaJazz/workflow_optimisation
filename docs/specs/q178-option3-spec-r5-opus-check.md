# Q178 spec r5: Opus final-acceptance check (2026-11-25) — ACCEPT WITH CHANGES

Read-only check of `q178-option3-spec-r5.md` against r4, the r4 Opus changes, S0b results and plan r3.
Nothing was run. Line numbers refer to r5. Host facts checked: main nono profile is Landlock-based
(`nono/README.md` "Linux note"; `allow_file` exact-file grants exist in `opencode-v2-secure.json`), and
the existing V2 launcher is a bash script (`scripts/start-secure-opencode-v2`).

## Q1 — r4 Opus changes carried out

| r4 change | r5 | Status |
|---|---|---|
| 1 S0b probe | S0b results table (16-23) | Done |
| 2 Attestation definition | Replaced (52-90); the r4 definition was disproved by B0a/B0b, so replacement is correct | Done, see R1-R3 |
| 3 Hook binding (keys, types, location, null parent, model/variant vs loaded config) | 34-37, 135-140 | Done |
| 4 Closed refusal enum, exact-code RED | 189-212, 176 | Done |
| 5 Secret deny on every file tool + test + owner proof | 43-50, owner check 1 | Owner proof yes; **repo test missing** (R5) |
| 6 `v2-launch.test.ts` in S3 surfaces | 101 | Done |
| 7 Isolation plugin never in main `V2_PLUGIN_FILES`; arm only in reviewer roots | 104-106, 31-32 | Done |
| 8 Non-debug logging, canary greps | 32-33, owner check 3 | Done |
| 9 Credential source outside main grants; env isolation | 48-50, owner check 1 | Done |
| 10 8788 same-model failover under C1 | owner check 2 | Done |
| 11 One upstream request per run via proxy logs; title/summary/compaction | owner check 2 | Done |
| 12 Chained PR plan | 286-303 | Done |

## Q2 — attestation soundness

The core idea is sound: the per-start derived Basic password makes the listener itself prove the
generation, so a stale readiness record from a dead start yields 401 rather than acceptance. Manifest
plus self-report is honestly labelled as local attestation under the trusted-owner model. Steps that
rest on capabilities S0/S0b did not prove:

- **Landlock vs atomic replace (blocking).** Landlock binds a rule to the inode open at sandbox start.
  An exact-file read grant on the readiness record (79-80) stops covering it after an atomic rename,
  and cannot be created at all if main starts before the reviewer (r4 allows that order). "Clear the
  slot before start" has the same problem. See R1.
- **"After both hooks are registered" (76).** A plugin factory cannot observe hook registration, and
  B0a shows the API cannot either. Publication can only mean "plugin loaded and policy validated".
- **Hook observation of persisted agent/provider/model/variant (34-36).** S0 showed `ctx.session.get()`
  returns `metadata`; neither probe showed the hook sees the persisted model/variant, or that the plugin
  can load the *effective* agent config (B0b: custom agents are invisible to the API). Unproven.
- **Launcher HMAC in bash.** Feasible, but the obvious tools (`openssl dgst -mac HMAC -macopt key:`)
  put the key on argv (`/proc/<pid>/cmdline`). The KDF input encoding is also unspecified, so the bash
  launcher and the TS client can silently disagree.
- **nono exact-file read-only grant for the seed:** plausible (`allow_file` exists) but read-only
  semantics remain (H), correctly left as owner proof. Seed rotation requires a main restart (inode).

## Q3 — S2/S2w deltas

Too large to fold whole into in-flight S2 (~380 lines): manifest generation, launcher measurement, KDF,
readiness publication and their tests add an estimated 150-250 S17 lines. Split as in R4.
Blocking for S2/S2w acceptance: hook binding of agent/model/variant and built-in refusal (B0c/B1), arm
only in reviewer roots, pinned non-debug logging, built-in agent neutralization in the reviewer config,
and removal of `/api/plugin`/`/api/agent` from acceptance (r4's S2 owner proof otherwise asserts an
impossible check). Not blocking S2: the manifest/readiness/derived-credential machinery (only S3a
consumes it) and the main-side secret-deny expansion (blocks S3b, where the main grants land).

## Q4 — over-engineering

Mostly proportionate for a security boundary. Candidates to cut are listed as O1-O3.

## Required changes

1. **Readiness file under Landlock.** Replace "exact-file read of the final fixed file" with a dedicated
   readiness directory, provisioned by the installer and existing before either service starts, that
   holds only the record. Main gets a read-only directory grant on it. Staging goes in a sibling
   directory on the same filesystem, which main cannot read. Publish by rename into it; "clear" means
   unlink inside it. Owner proof: main reads a record replaced after main started, and cannot read the
   staging directory. State that the seed's exact-file grant requires a main restart after rotation.
2. **Readiness semantics.** Reword 75-80: the record attests "isolation plugin loaded under the expected
   roots, and its policy validated against the manifest", not hook registration. Hook firing under
   the pin is an owner proof per pin (S0 already showed both hooks fire on 2.3.2), plus the S3 readback
   checks. Name the event that publishes the record (plugin init after validation).
3. **KDF definition.** Fix the exact construction: domain literal, byte encoding of start ID and
   manifest digest (hex text or raw), field separator, and output encoding of the Basic password. Add
   one shared test vector asserted by both the launcher test and `v2-reviewer-server-client.test.ts`.
   The launcher must never place the seed or derived password on any helper argv or exported env
   other than the reviewer server's own (`python3 -I` reading the seed from a file descriptor, or an
   equivalent; no `openssl -macopt key:`).
4. **Split and probe before S2 completes.** (a) Fold only the S2-blocking deltas listed in Q3 into
   S2/S2w. (b) Add slice **S2a attestation** (installer manifest, launcher measurement and KDF,
   readiness publication, launcher/plugin tests; S17, owner commits), ordered S2 → S2a → S3a; S3a's
   fixtures target S2a's readiness schema. (c) Extend the S0 kit by a few checks now (S0c): can the
   context hook read the persisted agent, providerID, model and variant, and can the plugin load the
   six agents' configured model/variant from the reviewer config? If it cannot, the spec must state the
   fallback as an owner decision (for example, create readback plus terminal readback by the only
   credential holder) rather than an open-ended hard gate (37).
5. **Repo test for the secret deny (r4 change 5).** S2w adds a projection test that derives the
   file-capable tool set from the pinned installed tool inventory (plus wrapper aliases and per-agent
   overrides). It fails when any such tool lacks the deny for the reviewer root, seed, readiness
   directory and credential source, and when an unknown tool appears. Host proof alone is not enough
   for regressions.

## Optional changes

- O1. Remove the "proved-quiescent request handler" route (226) for lost create or prompt
  acknowledgements; it is not provable on this runtime. Make owner restart of the reviewer generation
  plus a full sweep the only recovery. This simplifies S4 and its RED set.
- O2. State that the OS-backed lease is a `flock` on a fixed private file held for the process
  lifetime. There is one main service per host; nothing more elaborate is needed.
- O3. Note in S4 that the reviewer store has no Magic Context, so an orphan costs storage and possibly
  compute, not a leak. Keep `cleanup_blocked`, but the tombstone and fence detail can stay minimal.
- O4. S3a/S3b/S4 estimates (310/310/360) leave little headroom under 400. Recount after R4, because S2a
  takes the readiness reader's counterpart off S3a.
