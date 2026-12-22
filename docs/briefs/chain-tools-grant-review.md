# Codex review brief: grant of the staging chain tools (Q108)

Worktree: `~/ai-workspace/worktrees/workflow_optimisation/chain-tools-grant`, branch `feat/chain-tools-grant`, HEAD `da61f508`. Review the staged diff (`git diff --cached`, tree `8f8511f3952d1ade5c6c4e4c565fcbf29ed33e9b`). Do not run tests. Do not edit files.

The sandbox broker adds three tools: `host_chain_create`, `host_chain_attach` and `host_chain_status` (Codex PASS, sandbox tree `e204da86`, not merged yet). They change broker chain records only. The owner approved them for the orchestrator only.

Requirements:

- **G1** The three tools are `allow` for `gentle-orchestrator` and `deny` globally.
- **G2** No other agent has an effective decision other than `deny` for them.
- **G3** The change adds no stage decision tool to any agent and changes no other permission.
- **G4** `roles/tier-2.md` step 10 names the tool and keeps the label rule unchanged.
- **G5** The two digest pins change only because of G1.

Evidence: tests first (6 failures), then `tests/test_orchestrator_only_grants.py` OK. The tool-decision checker is clean for 59 tools with the fixture of the sandbox branch. The derive dry run against a trial merge of the sandbox branches reports no error. The full suite runs now.

The orchestrator prompt does not change: it has 3 free characters, and the tool descriptions give the order of use.

Risk: high (permission surface).
Threat model: in scope: an agent other than the orchestrator that gets a chain tool; the orchestrator that gets a stage decision tool. Out of scope: a hostile owner account, a hostile OpenCode host process. Put findings beyond this under `OUT_OF_SCOPE`. They do not block.

Return G1 to G5 as MET or NOT MET, a SECURITY section, `OUT_OF_SCOPE`, and one verdict: PASS or FLAWS_FOUND. Give each finding with file and line.
