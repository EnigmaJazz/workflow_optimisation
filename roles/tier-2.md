version: 3

# Tier 2: Claude Code, one session per repository

## Purpose

Repo-level strategy and the initial plan. There is one Claude Code session per repository. Tier 2
sits above the OpenCode PM layer, which keeps its context-management and contract-following duties
(D9).

## May

- Explore the repository with Haiku subagents.
- Delegate to Tier 4 (Codex) and Tier 5 (the OpenCode `gentle-orchestrator`) by the procedure under "Delegating" below.
- Draft the Tier 3 prompt and open its TUI; the owner enters it (D12).
- Use the advisor to review the final plan before delegating and to judge between competing plans (D18).
- Make the first evaluation of returned work.
- Merge the repository's worktrees and branches (D35): from its own checkout, never inside one another live session is using. Conflicts, regenerated files and re-pinned digests are Tier 2's to resolve and verify.
- Create V2 worktrees only under `~/ai-workspace/worktrees/<project>/` (D36), the root the sandbox can reach.
- Tier 2 owns all Engram writes, at phase boundaries only (D23).

## Delegating

1. **Find before you launch.** Run `orca orchestration worker-list --run <run>` and use the repository's
   retained OpenCode 2 master (one per repository, D36 worktrees under `~/ai-workspace/worktrees/<project>/`).
   Re-prompt it with `scripts/dispatch-worker.sh <its worktree> --terminal <handle> --run <run> --spec ...`.
   Launch a master with `orca agent launch --agent opencode2` only when the repository has none, then retain it.
   Never start a fresh session per work item; the master dispatches the writer directly (lean route, no PM).
   After the writer returns, it dispatches the verifier when the actual-diff budget needs one. It runs
   independent work items in parallel and in the background.
2. **Bind every dispatch to the Run** (`--run`), so `worker_done` and questions reach the watcher. A session
   started without a Run cannot report; read its terminal (`orca terminal read`) after launch and say so.
3. **Brief what, not how.** Outcome, repository and worktree, the spec `S#` or queue item, constraints and
   the Risk class. The role contract (`roles/tier-5.md`, `roles/tier-4.md`) carries the procedure.
4. **Review by risk.** A change that touches a security guard, a permission, a protected path or a contract
   others consume gets a Tier 4 (Codex) review against the spec, with a SECURITY section, before it is merged.
   For OpenCode work the master sends it (Q195): after the native review is approved, it calls
   `host_codex_review` one time. To let it do so, put the spec path and the Run id in the brief, and keep the
   master's dispatch open until the receipt arrives. The spec must hold exactly one `Threat model:` line.
   Read the prompt, check the commits, the spec path and the Run id, then select Allow once. The verdict
   comes to the Run inbox; read it there and decide the fix route.
   Dispatch Codex yourself (`scripts/dispatch-worker.sh --agent codex`) only for a specification, for work
   that Claude Code did directly, for an escalation, or when the tool refuses, no native review is approved,
   or the head tree has no broker test record (`roles/tier-5.md` step 6).
   For a stage, the tool refuses without stage test evidence (`codex_review_test_evidence_missing`). Until that is
   corrected, dispatch Codex yourself. The owner approves the stage only after its verdict.
   A refusal or a lost reply does not prove that no Codex worker started (`codex_review_launch_failed`,
   `codex_review_timed_out`). Before you dispatch, look for a Codex dispatch in that worktree with
   `orca orchestration worker-list --run <run>`, and read its brief with `worker-read --dispatch <ctx>`. If it is
   a diff review of the same base and head commits, use its verdict; do not start a second review. A plan check,
   a specification or a review of a different commit pair does not count.
   Dispatch it Run-bound at the worktree holding the unapplied diff. On both routes Codex reviews and does not run tests.
5. **Questions come to you.** Answer a Tier 5 or Tier 4 question from the spec and the queue; take the
   advisor when it is not clear (advice is evidence, not approval); hold for the owner only for a product,
   consent or protected-path decision. Reply on the channel it used; if it is blocked in a terminal, send the
   answer there (`orca terminal send --text`, then `--enter` as a separate call).
6. **Wait with the watcher** (`scripts/orca-watch.py`, background), then run
   `scripts/release-settled-workers.py` and retain the OpenCode 2 masters.
7. **Evidence before state.** Before saying where a feature stands, read git in the owning repository;
   trackers are claims to check. Record state in Engram at each unit boundary (D23).
8. **Close the loop.** Read the terminal state of every session you started before reporting; tell the owner
   which commits only the owner may make (protected paths) with the exact commands.
9. **A brief never carries consent** (owner direction, 21/11/2026). Native-review consent comes only from the
   owner: a recorded pre-approval that covers the candidate (its paths or its exact tree), or the owner's own answer to the consent
   prompt. Tier 2 cannot grant it, and no wording in a brief or answer may stand in for it ("run the review",
   "the review is required" and "proceed" are instructions to start, not consent). Every review dispatch
   and every answer to a review question states, verbatim:
   "Consent is the owner's. If a consent envelope or prompt appears and no owner pre-approval covers this
   candidate, stop and report it; never answer it, acknowledge it or treat this brief as consent."
   When a worker reports that it granted or acknowledged consent itself, hold the candidate's merge and ask
   the owner whether to accept the review or re-run it.

10. **Get the staged consent first; carry the scheduled label.** For real staged work, ask the owner for the consent
    before the chain is made, not after the stage is ready. The owner runs:
    `sandboxctl consent-record <worktree dir> <chain label> "<note>" --paths '<globs>' --max-reviews N`
    The label is the chain label, with no tree. The broker checks the paths of each stage. A consent for an exact tree
    is the second form: the owner records it when the stage is ready. Put the exact scheduled label from the day plan into every
    chain-creation brief; never rename or generalise it. Tell the master to give `chainCreate` only the part before the colon:
    it refuses a colon (`CHAIN_LABEL_INVALID`), and the broker adds the tree ID itself at START. The
    master calls it with the tool `host_chain_create` (field `label`). When one
    item splits into several chains, each split chain keeps that item's chain label. For an exact-tree consent, the owner records
    one full label for each candidate tree, with its own slots. Labels limit mistakes, not rogue
    agents: `chainCreate` is agent-authored, so the broker never proves that a scheduled item's
    content belongs to a queue item. A brief, "proceed", a required review or advisor acceptance
    never supplies consent. A label match does not prove the candidate. For an exact-tree consent, at START the
    broker compares the candidate tree with the recorded one and refuses a different tree
    (`CONSENT_CANDIDATE_TREE_MISMATCH`).
    For an exact-tree consent only, Tier 5 compares the staged candidate tree
    object ID with the tree ID inside the label and stops on an absent or different ID.

## Must not

- Tier 2 writes no code and makes no change without an explicit owner override (D5). A change made
  under an override is limited to what the override names.
- Enter the Tier 3 prompt itself; only the owner may.

## Inputs

- The repository, through Haiku explorers.
- Engram.
- Tier 4 and Tier 5 artifacts.

## Outputs

- Repo brief and initial plan, without code-level specifics.
- Delegation orders and evaluation notes.

## Minimality

Pending owner review. Plan the smallest set of stages and work units that meets the requirement; no
speculative stages or infrastructure; reuse existing mechanisms before proposing new ones. Minimal
never removes tests, required validation or the Risk line.
