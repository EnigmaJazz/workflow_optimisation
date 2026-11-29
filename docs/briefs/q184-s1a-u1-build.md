TIER 2 BRIEF: Q184 S1a unit U1 BUILD (V1 refusal + test retargeting + pin move + delete module 32). LEAN FLOW.

Your S1a plan (pm-odd ses_dd9d61f62fferU4JNIGrUGnEPX) is APPROVED WITH CHANGES by Codex and Tier 2. The plan
text is at ~/.local/state/q184/s1a-plan.md; the amendments below override it. Build U1 ONLY.

Repository and branch: workflow repo, worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean,
branch feat/q184-s1a-verifier, HEAD ff3080f. Never commit. Never deploy, run the verifier against the real
HOME, derive --apply or restart.

LEAN FLOW: hand this brief VERBATIM to the SAME pm-odd session (ses_dd9d61f62fferU4JNIGrUGnEPX) if it is still
usable, else one fresh pm-odd. ONE gentle-ai-worker, then ONE gentle-ai-verify-lean. Post-code advice: one
advisor-* pass on the diff (mandatory). Tests first: each new test RED on ff3080f, then GREEN; print RED output.

TIER 2 DECISIONS (settled, do not reopen):
- C4: option (a). Move `read_verify_script_pin` (32:205-230) VERBATIM to verify/20-helpers.sh beside
  `sha256_file`, then delete verify/32-recover-systematic.sh and its manifest row.
- Size: cap 600 authored lines per unit for S1a (deletions count; regenerated manifest/pin excluded).
  Units: U1 (this), U2 = 30:61-524 + delete 54, U3 = 50 V1 branch + recover-cli-config.py + delete 31,
  U4 = 52/53 else-branches + any remaining docs. Measure and print U1's numstat vs ff3080f.
- Each unit is committed, derived and restarted by the owner before the next is built, so the live health
  plugin pin always matches the deployed verifier. No intermediate unit is left on the live path unpinned.

U1 SCOPE (plan sections 1, 2 for module 32 only, 3 for U1 tests, 4 docs), WITH CODEX AMENDMENTS:
A. verify/21-opencode-major.sh refusal as in plan section 1. Marker prefix `OPENCODE_V1_RETIRED:`, exit 2,
   pointing to docs/upgrades/opencode-v2-operations.md#rollback.
B. Docs land in U1, not U4 (Codex HIGH): rewrite opencode-v2-operations.md :143-144, the Rollback table rows
   :293-297 (the "whole stack" row) and the "V1 versus V2" verifier/rollback rows (~:309), and
   opencode-v2-cutover.md:63, to a concrete V2 rollback that never starts V1:
   `git revert` (or check out) the last known-good workflow-main commit -> `derive --apply` (its derived
   health-check pin then matches that verifier) -> owner restarts secure-opencode-v2.service ->
   `WORKFLOW_VERIFY_OPENCODE_MAJOR=2 bash verify-workflow.sh < /dev/null` (and the V2 preflight if the runbook
   names one). If the binary/install itself is the problem, reinstall the pinned V2 prefix version first.
   Keep the V1 data note only as history ("V1 is retired; do not start it").
C. Tests (Codex MEDIUM): KEEP the forced-2-with-V1-on-PATH control at tests/test_verifier_v2_mode.py:207-216;
   refit the invalid-override case to a detected 2 instead of deleting it. Retarget the others to
   OPENCODE_V1_RETIRED as the plan lists. Two new refusal tests (forced 1, detected 1) RED on ff3080f.
D. Manifest: delete the 32 row and re-render the manifest with `python3 scripts/verifier_manifest.py update`.
E. Falsifier wording in any comment/doc: "module 50 reached with major != 2".
F. Evidence beyond unit tests (Codex MEDIUM): run the full verifier entry in an ISOLATED fixture HOME
   (WORKFLOW_VERIFY_* paths, fixture V2 prefix reporting 2) on ff3080f and on U1, and print both exit codes and
   the last lines side by side. Name any incomplete outcome (e.g. exit 3) explicitly; it is not green.

NOT IN U1: modules 30, 31, 50, 52, 53, 54, recover-cli-config.py (U2-U4); 42, 57, 59, 60, oc-probe.sh (S1b).

Delivery: verify/ modules, the verifier entry and the health-check pin are protected. Try sandbox_apply and
the result install once at most. Finish with the frozen apply-preview diff path, its `git diff --stat`, test
names, RED evidence, the isolated full-entry comparison and the verifier's report, printed on screen, then
send worker_done. The owner applies it; Tier 2 runs host suites; Codex reviews the diff.

Threat model (D41, owner accepted): IN SCOPE - accidental breakage of the live V2 stack (a V2 verifier run that
changes behaviour, passes vacuously, or loses a V2 check) and loss of V2's working rollback point. OUT OF SCOPE -
hostile actors, compromised account, multi-user or enterprise concerns, symlink-alias edge cases.

Risk class: HIGH (verifier gating, digest pin). SECURITY: keep prefix-only forced V2 and both digest gates.

Suites green: python3 -m unittest discover -s tests; HOME="$(mktemp -d)" bun test tests/routing-guard;
python3 scripts/verifier_manifest.py check.
