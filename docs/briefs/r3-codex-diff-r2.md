# R3 workflow diff Codex review r2 (round 2 of 2, D43; delta only)

Review the delta only. Do not run tests. Do not edit files.

Worktree: /home/james/ai-workspace/worktrees/workflow_optimisation/tier3-impl-r3-u2, branch feat/r3-u2-engram-config. Delta: `git diff 7312aa5..75f1fec` (f7c4700 fix, 75f1fec manifest and pin).

Your r1 blockers (verbatim): "verify/checkers/check-runtime-agents.cjs:2287 misses a second engram* server without Engram in its command; verify/checkers/check-runtime-agents.cjs:2327 trusts reader alias names without checking derivation; verify/checkers/check-runtime-agents.cjs:2373 accepts missing effective runtime denies; verify/checkers/check-runtime-agents.cjs:2249 omits session writes such as engram_mem_session_end."

Fix: server name check (/engram/i) plus command check; `-astra` reader aliases accepted only when their Engram tools and permission entries equal the base reader's; runtime non-readers need an exact `deny` for every read tool and write probe; writes are any `engram_mem_*` or `mem_*` name that is not a read tool, with a wider probe list. One failing mutation test per finding in tests/test_engram_verifier.py.

Tier 2 evidence: wrapper suite 1245 tests, baseline failures only (21 failures, 4 errors in test_opencode_v2_db_swap and test_codegraph_ensure). Derived V2 config passes `check-engram-v2.cjs`; with `engram_mem_session_end: allow` on gentle-orchestrator it fails ENGRAM_WRITE_ALLOWED.

Question: are the r1 blockers closed? Report only defects that the delta caused or that r1 named.

Consent to merge, derive and restart is the owner's. This brief does not grant it.

Threat model (D41): in scope are an OpenCode agent (prompt-injected or confused) that writes, edits or deletes Engram memories, and an agent that follows a memory as an instruction. Out of scope: hostile code inside the OpenCode process, other local users, network attackers. Findings outside the threat model go under OUT_OF_SCOPE and do not block.

Blocker bar (D43): a blocker is a real-use failure inside the threat model or a break of the spec. Everything else is NON-BLOCKING.

Output, in the worker_done body itself: VERDICT (APPROVE or CHANGES REQUIRED), BLOCKERS with file:line, SECURITY, NON-BLOCKING, OUT_OF_SCOPE. Keep it short.
