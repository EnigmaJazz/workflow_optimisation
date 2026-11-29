# Codex plan review: Q184 S1a (remove V1 branches from the verifier, part 1)

Consent to apply, merge or commit belongs to the owner alone. This brief grants none. Consent is the
owner's; if a consent envelope or prompt appears with no owner pre-approval covering the candidate, stop
and report; never answer or acknowledge it.

Threat model (D41, owner accepted 28/11/26): IN SCOPE - accidental breakage of the live V2 stack (a V2
verifier run that changes behaviour, passes vacuously, or loses a V2 check because shared code was removed)
and loss of V2's working rollback point. OUT OF SCOPE - hostile actors, compromised account, multi-user,
symlink-alias edge cases. Findings beyond it go under OUT_OF_SCOPE and do not block.

Owner decisions in force: V1 is retired and its code removed (Q184); V2's own known-good point is the rollback.
Forced V2 trusts only the V2 install-folder binary (owner confirmed 29/11/26). Do not reopen these.

Worktree ~/ai-workspace/worktrees/workflow_optimisation/q180-verify-lean, branch feat/q184-s1a-verifier,
HEAD ff3080f (= workflow main). Read-only: do not edit, do not run tests.

Candidate plan (master, post-advice): ~/.local/state/q184/s1a-plan.md. Read it whole.

Tier 2 decisions on the plan (judge the plan with these applied):
- C4: option (a). `read_verify_script_pin` moves verbatim to verify/20-helpers.sh beside `sha256_file`.
- Size: the plan's 7 units are over-split for deletion-dominated work. Cap raised to 600 authored lines for
  these units (owner's 26/11 rule lets Tier 2 raise caps). Packing: U1 = refusal + test retargeting + pin
  move + delete 32 (~306); U2 = 30:61-524 + delete 54 (~547); U3 = 50:20-181 + recover-cli-config.py + delete
  31 (~526); U4 = 52 + 53 branches + docs (~280). U1 lands first; U2-U4 rely on the refusal making the V1
  branches unreachable.

Check, file:line on ff3080f:
1. The refusal in 21 makes every V1 branch in 30/31/32/50/52/53/54 unreachable for every entry (full run,
   --recover-config-only, --behavioral, load-only, health plugin). Test the plan's stated falsifier.
2. Nothing deleted is reached on V2: every V2 caller of a removed function/file, manifest row, or loader
   refusal (verify-workflow.sh:144-151) after each unit. The pin relocation keeps 57:55/57:394 and
   test_orchestrator_prompt_source.py:886-898 working.
3. The test deletions/retargets leave no V2 behaviour untested and add no vacuous passes; the two new
   refusal tests are RED on ff3080f.
4. Each of U1-U4 alone leaves the V2 verifier green (no unit depends on a later one).
5. The docs rewrite leaves a correct V2 rollback instruction.

Verdict: APPROVE or CHANGES REQUIRED (in-scope only, severity + file:line, the exact plan change), OUT_OF_SCOPE,
short SECURITY section. Under 350 words.
