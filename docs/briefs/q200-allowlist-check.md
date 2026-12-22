# Check brief: Gemini model in the advise allowlist (Q200)

Review tracker commit 6d46fab1 in this repository. Do not run tests. Do not edit files.

The commit adds `gemini-pro-orchestrator-neon` to the `advise` mode of the Tier 3 hook (`scripts/antigravity-tier3-hook.py`) and of `scripts/dispatch-worker.sh`.

Requirements:
- S1. The two tables agree. No other mode changes.
- S2. The Gemini model in `advise` mode has the same limits as the Claude model: read-only, one advice file, no subagent.
- S3. A slot without a model, or with a model outside the list, is still refused in `advise` mode.

Evidence: tests/test_q186_tier3.py, 116 tests OK.
Risk: low (one model name in an allowlist).
Threat model: in scope: an advice worker that writes outside its advice file, or a mode that accepts a model it must refuse. Out of scope: a hostile owner account. Put other findings under OUT_OF_SCOPE. They do not block.

Return S1 to S3 as MET or NOT MET, a SECURITY section, and one verdict: PASS or FLAWS_FOUND.
