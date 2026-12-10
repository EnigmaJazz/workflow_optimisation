# Q126 plan (Tier 2, r3, 10/12/26 (Codex r1 CHANGES REQUIRED msg_75f9e137e1cc folded in); r2 adopts the Tier 3 draft structure, D17 verdict read): verifier check for the V2 `.codegraph` worktree grant

Repository: workflow_optimisation, base `main` 9b55bb2. Route: direct (D40) candidate, Codex review (verifier = contract others consume, digest pin).

Threat model: in scope: an accidental edit or upgrade of the deployed `opencode-v2-secure` profile drops the worktree `.codegraph` grant, and CodeGraph in worktree sessions turns read-only without notice. Out of scope: a hostile same-user process; worktrees outside `~/ai-workspace/worktrees`; the V1 profile (removed, Q184).

## Facts
- Deployed profile: `~/.config/nono/profiles/opencode-v2-secure.json`; source in the sandbox repo `nono/profile/opencode-v2-secure.json` (S17, not edited here).
- Grant line today: `"$HOME/ai-workspace/worktrees/*/*/.codegraph"` in `filesystem.allow` (count 1 in the deployed file).
- The verifier has no nono profi## Change
1. New `verify/checkers/v2-codegraph-grant-check.py` (~35 lines): CLI `<profile>`; strict `json.loads`; root dict, `filesystem` dict, `filesystem.allow` list; exact string membership of `$HOME/ai-workspace/worktrees/*/*/.codegraph`. Print `clean\t<detail>` exit 0, else `error\t<detail>` exit 1 (same contract as `v2-sandbox-plugins-check.py`). Missing, unreadable or malformed file is `error`.
2. `verify/10-env.sh`: `V2_NONO_PROFILE="${WORKFLOW_VERIFY_V2_NONO_PROFILE:-$HOME/.config/nono/profiles/opencode-v2-secure.json}"`.
3. `verify/60-section-9a-9b-secure-service.sh`: new "9c" block after the 9b closing `fi` (keeps the 9b partition in `tests/test_verifier_v2_github_mcp.py`), only when `OC_MAJOR=2`. Run `python3 -B` (the loader refuses unlisted files under `verify/checkers/`, so no `__pycache__`). `clean` -> ok; otherwise `fail "V2_CODEGRAPH_WORKTREE_GRANT_MISSING: ..."`.
4. `python3 scripts/verifier_manifest.py update`.
5. `tests/test_verifier_v2_codegraph_grant.py` (~45 lines): positive control (fixture with the grant -> clean); grant dropped, grant under a non-allow key, missing `filesystem`, non-list `allow`, invalid JSON, missing file -> error; wiring: section 9c run with `OC_MAJOR=2` and the override gives FAIL=0 / FAIL=1 with the code, and no check with `OC_MAJOR=1`.

Decisions on the draft open questions (Tier 2): deployed profile only (the source is the sandbox repo's, S17; YAGNI); literal `$HOME/...` only (an expanded spelling fails loudly, owner checks); `filesystem.allow` only, no deny-list parse (threat model is an accidental drop).

Size: about 95 authored lines.

ier_source.py`.

Size: about 25 shell + 50 test lines.

## Codex r1 fixes (folded in)
- P1: before derive and restart, copy the candidate `verify-workflow.sh` and `verify/` modules to the health-check plugin's `VERIFY_SCRIPT` location and check the runtime manifest and pin match (`workflow-health-check.ts:88,115-135`).
- P2a: a test runs the real `verify/10-env.sh` override initialisation (`WORKFLOW_VERIFY_V2_NONO_PROFILE` set and unset), not a re-typed copy.
- P2b: subprocess tests keep stderr separate from stdout (as `tests/test_verifier_v2_sections.py:134-136`).
- P2c: tests assert the checker exit status and output; the checker rejects `NaN`/`Infinity` (`json.loads(..., parse_constant=reject)`).
- P2d: run the new test by focused discovery: `python3 -m unittest tests.test_verifier_v2_codegraph_grant -v`.

## Verify
- `python3 -m unittest tests.test_verifier_codegraph_grant -v`; full `python3 -m unittest discover -s tests`.
- `python3 scripts/verifier_manifest.py check`.
- Live: the new subsection against the deployed profile passes (execute the module function, not only parse).
- Deploy (owner): derive `--apply` re-mirrors the health-check plugin; restart `secure-opencode-v2.service` (user service).

## Risks
- Until derive `--apply`, the deployed health-check pin mismatches the new verifier digest (owner deploy step).
- Static check only: it does not prove the service restarted after a profile change.
- Exact-string match breaks if the sandbox repo rewrites the grant spelling (e.g. `/home/james/...`). Accept: the fail then names the code and the owner checks it.
