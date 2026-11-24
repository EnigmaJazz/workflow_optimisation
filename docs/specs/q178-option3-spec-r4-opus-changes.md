# Q178 spec r4: Opus final-acceptance check (2026-11-24) — ACCEPT WITH CHANGES

S1, S2, S2w may start. S3/S4 implementation waits for an owner contract probe S0b (change 1) and the attestation
definition (change 2). Read-only check; nothing was run. Line numbers refer to q178-option3-spec-r4.md (c28ebac).

1. (228-229, 280, 361-365) S0b gate before S3, reusing the S0 kit: POST /api/session model+variant fields; message
   pagination and finish/error shape; whether session list carries metadata (sweep); whether a throw in
   tool.execute.before stops a built-in tool; largest accepted prompt body (frozen candidates are MBs); whether an
   explicit title suppresses title/summary model calls.
2. (218-219) Define attestation: /api/info version == pinned; /api/plugin ids == built-in set + isolation plugin
   exactly; /api/agent == the six agents with expected model/variant. Server-reported, trusted only via the password.
3. (141-142 vs 222) Concrete hook binding: exact metadata key set and types (64-hex sha, invocationID format);
   session model/variant vs the plugin's loaded agent config; location == fixed path; parentID null.
4. (275) Closed refusal enum (e.g. reviewer_unavailable, auth, capability, model_failed, readback_invalid, deadline,
   aborted, cleanup_blocked, local_reviewer_refused, permission_denied); RED tests assert exact codes.
5. (115-117) Reviewer secrets deny must cover every main file-access permission (grep, glob, list, aft_zoom/
   aft_outline, ast_grep_search, codegraph) and external_directory, with a test and per-tool owner proof; nono grant
   read-only (single-file read-only syntax is (H)).
6. (197) Add broker/tests/v2-launch.test.ts to S3 surfaces (port 4198 and file grant break its parity pin).
7. (86-90, 127-129) Main V2_PLUGIN_FILES (secure-launcher-v2.conf:46-52) must never include the isolation plugin or
   its policy lib (test); plugin refuses to arm unless under the reviewer roots.
8. (106-110) Reviewer log hygiene: pinned non-debug log level; owner greps journal and reviewer log for canary
   digests (acceptance 4, 5).
9. (106-107) LoadCredential source outside every main nono/OpenCode read grant. Real secret toward main is the server
   password (main already holds POOL_PROXY_KEY). process_info_mode: isolated blocking /proc/<pid>/environ is (H),
   owner proof.
10. (123, C1) 8788 proxy may fail over between backends for the same logical model mid-session: accepted as C1.
11. Owner proofs 3-4: exactly one upstream model request per reviewer run (proxy CAPTURE=true shape logs + Google
    evidence) to catch hidden title/summary/compaction calls. (H) a V2 title agent may run despite explicit title.
12. S3 likely >400 lines: plan as chained PR. S4 ~280 tight but plausible.

Blocking: S3/S4 implementation on changes 1-2. Activation (not implementation) on confined nono, systemd credential
delivery, generation-safe sweep, magic-context DB proof (already gated at 306-341). No fallback path to main found
(11, 207-208, 343-346).
