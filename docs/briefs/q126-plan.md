# Q126 plan (Tier 2, r1, 10/12/26): verifier check for the V2 `.codegraph` worktree grant

Repository: workflow_optimisation, base `main` 9b55bb2. Route: direct (D40) candidate, Codex review (verifier = contract others consume, digest pin).

Threat model: in scope: an accidental edit or upgrade of the deployed `opencode-v2-secure` profile drops the worktree `.codegraph` grant, and CodeGraph in worktree sessions turns read-only without notice. Out of scope: a hostile same-user process; worktrees outside `~/ai-workspace/worktrees`; the V1 profile (removed, Q184).

## Facts
- Deployed profile: `~/.config/nono/profiles/opencode-v2-secure.json`; source in the sandbox repo `nono/profile/opencode-v2-secure.json` (S17, not edited here).
- Grant line today: `"$HOME/ai-workspace/worktrees/*/*/.codegraph"` in `filesystem.allow` (count 1 in the deployed file).
- The verifier has no nono profile check today (no `nono` reference in `verify/*.sh`).

## Change
1. `verify/60-section-9a-9b-secure-service.sh`: new subsection "9c. V2 profile CodeGraph worktree grant", only when `OC_MAJOR=2`.
   - Path override `WORKFLOW_VERIFY_V2_NONO_PROFILE` (default the deployed path above), for fixtures.
   - Parse JSON with `python3 -c` (no jq dependency); pass if `filesystem.allow` contains the exact string `$HOME/ai-workspace/worktrees/*/*/.codegraph`; else `fail "V2_CODEGRAPH_WORKTREE_GRANT_MISSING: ..."`. Missing or unparsable file: `fail "V2_NONO_PROFILE_UNREADABLE: ..."`.
   - Stable marker: the fail codes, not prose.
2. `python3 scripts/verifier_manifest.py update` (manifest + `VERIFY_SCRIPT_SHA256` pin).
3. Test `tests/test_verifier_codegraph_grant.py`: run the subsection against fixture profiles via the override: (a) grant present -> no fail code (positive control); (b) grant removed -> `V2_CODEGRAPH_WORKTREE_GRANT_MISSING`; (c) invalid JSON -> `V2_NONO_PROFILE_UNREADABLE`. Read the module through `tests/verifier_source.py`.

Size: about 25 shell + 50 test lines.

## Verify
- `python3 -m unittest tests.test_verifier_codegraph_grant -v`; full `python3 -m unittest discover -s tests`.
- `python3 scripts/verifier_manifest.py check`.
- Live: the new subsection against the deployed profile passes (execute the module function, not only parse).
- Deploy (owner): derive `--apply` re-mirrors the health-check plugin; restart `secure-opencode-v2.service` (user service).

## Risks
- Exact-string match breaks if the sandbox repo rewrites the grant spelling (e.g. `/home/james/...`). Accept: the fail then names the code and the owner checks it.
