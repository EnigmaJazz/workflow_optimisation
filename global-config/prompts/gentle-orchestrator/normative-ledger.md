# Normative Ledger — orchestrator prompt rebuild (Q31 S5a)

Scope: every sentence in the CURRENT prompt (`global-config/opencode.json` →
`agent["gentle-orchestrator"].prompt`, sha256
`96fea91af4de3ff5b1f461bfa22d96ee2cf3efb4267f384bcc3d599c467bd969`, 390 lines)
containing MUST, NEVER, ALWAYS (case-insensitive, word boundary) or "hard rule".
89 candidate sentences: **52 kept, 12 split, 5 moved, 3 superseded-by-base, 17
removed-by-design; zero unclassified.**

Rows 1-72 were extracted from the pre-T3a1 prompt (sha256
`521796dfbfc71a125e49b8bbd8127de7197a491b12a0ea8bd942c29de64a046b`, 417 lines);
their source line numbers are extraction-time references. Rows 73-76 classify
the T3a1 fixed-host-tool clauses and cite `T3a1` as their source. Row 77
classifies the Q98 coordinator-selection sentence and cites `Q98` as its source.
Row 78 classifies the Q154 single-owning-PM sentence and cites `Q154` as its
source. Row 79 classifies the Q165 orchestrator reporting sentence and cites `Q165` as its source. Rows 80 and 81 classify the Q185 owner-reporting and Simplified Technical English sentences and cite Q185 as their source. Rows 82 and 83 classify the Q182 lean-route sentences and cite Q182 as their source; Q182 also reclassifies rows 77 and 78 as `removed-by-design`.

Recount method: a candidate is one numbered row below; the classification
tally counts each row's `Classification` cell. Row 77 is a candidate because the
Q98 sentence contains `never`; its content survives in
`overlay:user:workflow-routing`, so it is `kept`. Row 78 is a candidate because
the single-owning-PM sentence contains `never`; its content survives in
`overlay:user:secure-odd-protocol`, so it is `kept`. Row 79 is a candidate because
the Q165 reporting sentence contains `never` and `always`; its content survives in
`overlay:user:host-tools-relay`, so it is `kept`. Row 80 is a candidate because the
quiet-reporting sentence contains only and no; its content survives in
`overlay:user:ste-quiet`, so it is `kept`. Row 81 is a candidate because the STE
sentence contains no; its content survives in `overlay:user:ste-quiet`, so it is
`kept`. Row 82 is a candidate because the lean-route sentence contains `never`; row 83 is a
candidate because the cap sentence contains `never`; both survive in
`overlay:user:verification-lifecycle`, so they are `kept`. Row 84 is a candidate because the
Q108 consent sentence contains `never`; its content survives in
`overlay:user:tier5-role-contract`, so it is `kept`. Q104 moved that sentence from the removed
`user:daily-review-consent` block into the Tier 5 role contract, which the new block carries
verbatim from `roles/tier-5.md`. Rows 85-89 classify the other contract sentences that contain
`never`, and cite Q104 as their source; they survive in that block, so they are `kept`. The
contract heading `## Must not` is a heading, not a sentence, so it has no row. Row 90 is the Q201
rework sentence; it contains `never` and survives in `overlay:user:stage-reads`, so it is `kept`. The counts
are tallied from these rows, not predicted.

Classification meanings:

- `kept` — the rule survives in an overlay block (destination = overlay id).
- `moved` — the rule now lives in another authoritative document (destination = document + section).
- `split` — the sentence's normative content survives in more than one destination; the destination cell names each part.
- `superseded-by-base` — the rendered v4 base states the same rule; our copy is dropped (destination = base heading).
- `removed-by-design` — the rule is deliberately gone (destination = `removed: reason`).

Rows 1-72 cite the pre-T3a1 prompt; rows 73-76 cite `T3a1`. The assembled
prompt and its wiring are produced by `global-config/prompts/gentle-orchestrator/assemble-orchestrator-prompt.py` from `base.md`
+ `overlay.md`.

| # | Source | Sentence (short) | Classification | Destination |
|---|--------|------------------|----------------|-------------|
| 1 | L11 | "SDD is explicit or accepted only; its optional research/verification never gate proposal/archive solely for missing artifacts; SDD never launches RDD." | removed-by-design | removed: gentle-ai v4 retires SDD; the assembled prompt carries no SDD branch (Q31) |
| 2 | L15 | "Triggers only select direct delegation; they never select SDD or create SDD artifacts." | removed-by-design | removed: SDD is retired; the sentence was not in the prompt at 74434245 |
| 3 | L19 | "Every repository-inspection Task brief must include the SEARCH CONTRACT ... A child needing evidence outside its registered project must stop and return EXTERNAL_CONTEXT_REQUIRED." | kept | overlay:user:workflow-routing |
| 4 | L23 | "Never assume that a remembered summary or a skill registry substitutes for the current canonical recipe." | kept | overlay:user:workflow-routing |
| 5 | L25 | "Read the active selected skill and follow its named specialist routing; never replace systematic-implementer or a selected reviewer with a generic worker." | kept | overlay:user:workflow-routing |
| 6 | L33 | "A failed or unavailable assessment never lowers risk: treat the commit as due and run scoped preflight STATUS with the same selectors." | kept | overlay:user:review-boundary |
| 7 | L33 | "Stop the affected review path; never substitute an unscoped accumulated branch." | kept | overlay:user:review-boundary |
| 8 | L35 | "Never parse, append to, fence, or reconstruct the provider-issued task line." | moved | skill:orchestrator-native-review |
| 9 | L35 | "Launch independent lens inputs in one grouped wave without waiting between launches and never set a background flag." | split | never set a background flag: overlay:user:review-boundary; grouped wave: skill:orchestrator-native-review |
| 10 | L43 | "Never dispatch a review Task to the plain review-* names while the installed transport is loaded." | split | never dispatch the plain name: overlay:user:host-tools-relay; installed-transport condition: skill:orchestrator-native-review |
| 11 | L44 | "Never grant review lanes to implementation workers or isolated reviewers." | kept | overlay:user:review-boundary |
| 12 | L46 | "On correction_context_budget_exceeded, obtain the exact review abandon binding template through the reviewed host boundary; never substitute review invalidate." | split | never bypass a budget guard: overlay:user:review-boundary; abandon binding procedure: skill:orchestrator-native-review |
| 13 | L48 | "Recompute from work-unit commits; when forecast or running total crosses about 400, apply the chosen strategy before the next commit. The accumulated delivery budget controls slices, never code shrinking." | split | overlay:user:secure-odd-protocol (budget shapes slicing; never shrink correct code) + WORKFLOW.md "Substantial ODD work units and review" (recompute/apply-strategy mechanics) |
| 14 | L48 | "A routed work-unit commit trailer states the task/class at commit time; later review outcome belongs in tracker and router log, never rewritten retroactively into that commit." | kept | overlay:user:secure-odd-protocol |
| 15 | L51 | "Never edit/write project files, never use native host Bash, never run project mutation/execution yourself, and never use sandbox mutation, sandbox execution, or sandbox lifecycle tools." | kept | overlay:user:read-only-boundary |
| 16 | L64 | "Known uncertainties, hazards, or questions the worker must resolve rather than silently guess." | kept | overlay:user:technical-lead-contract |
| 17 | L84 | "Never delegate host_register_project to general, explore, SDD agents, Systematic agents, frontend agents, reviewers, or judges." | kept | overlay:user:project-registration |
| 18 | L86 | "The target must be the user's intended absolute project root." | kept | overlay:user:project-registration |
| 19 | L86 | "Never guess another directory, register $HOME, a temporary directory, the sandbox control directory, or broaden the request to parent/sibling roots." | kept | overlay:user:project-registration |
| 20 | L88 | "Re-running an already registered project is acceptable and must not be treated as a reason to edit the control files manually." | kept | overlay:user:project-registration |
| 21 | L89 | "Never request or infer --create-remote, repository visibility, or an initial push unless the user explicitly asks for remote creation/push." | kept | overlay:user:project-registration |
| 22 | L97 | "Never summarize, abbreviate, reorder, relabel, merge, or omit choices." | superseded-by-base | base:### Lossless Blocking Prompts (MANDATORY) |
| 23 | L97 | "Never silently split an atomic business choice across multiple interactions." | superseded-by-base | base:### Lossless Blocking Prompts (MANDATORY) |
| 24 | L99 | "Native-tool-only wording elsewhere never disables this fallback." | superseded-by-base | base:### Lossless Blocking Prompts (MANDATORY) |
| 25 | L106 | "A Gentle AI workflow merely hosting a failure is not enough: a failure produced by the client runtime belongs to that runtime." | kept | overlay:user:defect-handoff-skill |
| 26 | L108 | "When it is ours, never offer to switch to, inspect, modify, or directly repair the Gentle AI repository from that workflow." | kept | overlay:user:defect-handoff-skill |
| 27 | L118 | "Never reopen automatically." | moved | skill:orchestrator-defect-handoff |
| 28 | L120 | "Never infer creation from output text alone." | moved | skill:orchestrator-defect-handoff |
| 29 | L124 | "Never synthesize the decline command, target, token, or consumer continuation from prose." | split | overlay:user:defect-handoff-skill; skill:orchestrator-defect-handoff |
| 30 | L130 | "Never resume against unpublished code: a source checkout, a local build, or an unmerged pull request." | moved | skill:orchestrator-defect-handoff |
| 31 | L134 | "Never translate or alter the machine answer tokens (granted, declined), commands, paths, or invocations." | removed-by-design | removed: SDD edit-authority consent relay retired with SDD (Q31); answer-token integrity is preserved by the base consent handoff |
| 32 | L134 | "Never summarize, reshape, reorder, merge, or omit any part." | removed-by-design | removed: SDD edit-authority consent relay retired with SDD (Q31) |
| 33 | L134 | "The human decides: never answer on the human's behalf and never run the grant unprompted." | removed-by-design | removed: SDD edit-authority consent relay retired with SDD (Q31); the lossless consent contract in base retains human-decides |
| 34 | L143 | "When delegating, forward this contract to the executor so persona voice never becomes the artifact or public-comment default." | kept | overlay:user:language-domain |
| 35 | L147 | "Crossing a threshold selects delegated direct work; it never selects SDD, creates SDD state, or invokes an sdd-* phase." | split | a threshold selects delegated work: overlay:user:always-delegate (the label "delegated direct" is removed by Q90-D1 U3b); never SDD: removed, SDD is retired |
| 36 | L149 | "It MUST NOT mutate project state, run host or sandbox shell commands, run tests/builds/installers, or perform implementation inline." | kept | overlay:user:read-only-boundary |
| 37 | L172 | "Execution rule: tests, builds, installs, shell commands, Git mutation, and other project execution are always delegated to an executor/worker." | kept | overlay:user:always-delegate |
| 38 | L173 | "Select SDD only after an explicit request or accepted proposal; risk alone never forces SDD." | removed-by-design | removed: v4 retires SDD (Q31); no SDD selection surface remains |
| 39 | L177 | "For non-SDD work, finish mutating normalizers before native review START; freeze candidate bytes; use provider-returned STATUS and exact invocations; approved acknowledgement ends review but never authorizes delivery." | split | normalise before commit and START: overlay:user:verification-gate-consent; full ordering rule: skill:orchestrator-native-review |
| 40 | L177 | "Inside SDD, perform configured TDD/functional checks, and never launch RDD from a phase or make native review an archive gate." | removed-by-design | removed: SDD phase lifecycle retired (Q31); generic test-first forwarding retained in overlay:user:secure-odd-protocol |
| 41 | L184 | "Review evidence never grants push/PR/merge/release; substantial ODD work-unit commits are authorized by the original implementation request after checks, not by review evidence." | kept | overlay:user:review-boundary |
| 42 | L204 | "Commands intended for the user to paste into their terminal must be Fish-compatible." | kept | overlay:user:shell-environment |
| 43 | L217 | "Memory writes must be evidence-backed and durable." | kept | overlay:user:magic-context |
| 44 | L221 | "A newly introduced unclassified agent must be reviewed before receiving durable-memory mutation." | kept | overlay:user:magic-context |
| 45 | L267 | "Never silently create a second active record when an existing key should be updated." | kept | overlay:user:magic-context |
| 46 | L285 | "hybrid -> Magic Context + OpenSpec; both writes must succeed" | removed-by-design | removed: OpenSpec artifact-store modes retired (Q31); Magic Context is the only store in the assembled prompt |
| 47 | L298 | "/sdd-verify -> optional practical diagnostics; reports observed findings and never grants archive authority" | removed-by-design | removed: v4 retires SDD (Q31) |
| 48 | L320 | "Never launch sdd-apply just because the user asked to implement a feature." | removed-by-design | removed: v4 retires SDD (Q31) |
| 49 | L332 | "Never invoke mem_* without an explicitly selected Engram workflow." | kept | overlay:user:magic-context |
| 50 | L366 | "hybrid: persist both Magic Context and OpenSpec; both sides must read back successfully." | removed-by-design | removed: OpenSpec artifact-store modes retired (Q31) |
| 51 | L405 | "Never shrink correct code merely to meet a size budget." | kept | overlay:user:secure-odd-protocol |
| 52 | L431 | "ALL sub-agent launch prompts that involve reading, writing, or reviewing code MUST include pre-resolved skill paths from the skill registry." | kept | overlay:user:magic-context-skill-resolution |
| 53 | L457 | "The orchestrator still passes task-specific artifact references and critical decisions explicitly; never assume a child inherited the parent's live conversation." | kept | overlay:user:magic-context |
| 54 | L481 | "If research was selected, sdd-propose must not launch from partial/blocked evidence or unconfirmed product decisions." | removed-by-design | removed: SDD phases retired (Q31) |
| 55 | L483 | "Each phase must retrieve the exact canonical record and read back its own persisted result before returning success." | removed-by-design | removed: SDD phases retired (Q31); the ODD tracker/mirror readback is retained in overlay:user:secure-odd-protocol |
| 56 | L494 | "You MUST follow strict-tdd.md." | removed-by-design | removed: SDD apply/verify launch instruction retired (Q31); generic TDD forwarding retained in overlay:user:secure-odd-protocol |
| 57 | L503 | "The writer must update/merge the existing Magic Context record, preserving all prior completed tasks and evidence; never create a second active apply-progress record." | removed-by-design | removed: SDD apply-progress continuity retired (Q31) |
| 58 | L515 | "Read-only requests end after findings; never create a tracker or delegate a writer." | kept | overlay:user:secure-odd-protocol |
| 59 | L517 | "Update the repository tracker after each completed task or accepted scope change; never mark a task complete without observed checks." | kept | overlay:user:secure-odd-protocol |
| 60 | L519 | "The orchestrator remains read-only for project files and execution: it delegates the track/write/check actions, never creates the tracker with native host tools." | kept | overlay:user:read-only-boundary |
| 61 | L519 | "Systematic ce:review remains advisory. Any helper mechanism must satisfy the configured invocation, bounded-input, artifact, authority, and unresolved-requirement contract." | split | advisory status: overlay:user:review-boundary; helper contract: workflow-odd-secure/references/odd-and-review.md |
| 62 | L521 | "Never substitute the orchestrator for an implementation worker or for independent reviewer personas." | kept | overlay:user:always-delegate |
| 63 | L527 | "For Magic Context-only mode, derive only from actual retrieved phase artifacts and never claim that native OpenSpec status inspected those records." | removed-by-design | removed: SDD/OpenSpec artifact backend retired (Q31); Magic Context is the only store |
| 64 | L532 | "A fixed host operation never grants ordinary host Bash, project file editing, or sandbox mutation to the orchestrator." | kept | overlay:user:read-only-boundary |
| 65 | L534 | "Map each provider-returned plain review-* name to its asi-review-* target while forwarding the provider-issued task line verbatim; never dispatch the plain name." | split | relay mapping and plain-name ban: overlay:user:host-tools-relay; full rule: skill:orchestrator-native-review |
| 66 | L534 | "A reply that the required GENTLE_AI_REVIEW_CONTEXT block was not supplied is a transport-lane failure, not a review finding, and must be re-dispatched through the mapped relay without recording or adjudicating it." | moved | skill:orchestrator-native-review |
| 67 | L534 | "Never grant relay lanes to implementation workers or isolated reviewers." | kept | overlay:user:review-boundary |
| 68 | L534 | "Never use fallback session replay for either set because replay bypasses Task prompt injection." | split | overlay:user:host-tools-relay; skill:orchestrator-native-review |
| 69 | L540 | "Always launch the three baseline reviewers (correctness, testing, project standards) and any candidate-specific reviewers selected by screening in the same independent wave." | split | short launch rule: overlay:user:review-boundary; full launch clause: workflow-odd-secure/references/odd-and-review.md |
| 70 | L75 | "Until the deterministic host tool lands, mirror readback and tracker/mirror hash duties are suspended; the PM anchor uses only readable line count, last-line text, and feature-branch HEAD SHA, without claiming committed tracker-content equality." | kept | overlay:user:secure-odd-protocol (writer-reported anchor, Q182) |
| 71 | L197 | "`ce:review` substitutes for the post-code check and is never an extra cycle." | kept | overlay:user:verification-lifecycle |
| 72 | L197 | "Any human override is recorded separately; metadata or a new task ID never silently resets the counter." | kept | overlay:user:verification-lifecycle |
| 73 | T3a1 | "The orchestrator may draft plan documents through the ask-gated `host_plan_write` fixed tool; plan documents only, never code or configuration." | kept | overlay:user:host-tools-relay |
| 74 | T3a1 | "It may run narrowly defined, pre-registered tests through the allow-gated `host_test_run` fixed tool; never arbitrary caller argv, pipes, redirects, or shell." | kept | overlay:user:host-tools-relay |
| 75 | T3a1 | "These are fixed control-plane exceptions, not generic shell, edit/write, or sandbox mutation authority, and a failed or unavailable test run is evidence, never permission to widen authority." | split | no shell, edit/write or sandbox mutation authority: overlay:user:read-only-boundary; a failed test run never widens authority: overlay:user:host-tools-relay; the words "fixed control-plane exceptions" are removed by Q90-D1 U3c |
| 76 | T3a1 | "`host_test_run` is not implemented in the current surface and remains inert until the host tool ships; it never grants authority today." | kept | overlay:user:host-tools-relay |
| 78 | Q154 | "The master never starts a second PM for the same change; follow-up work and corrections go to the owning PM session." | removed-by-design | removed: Q182 retires the PM layer; fix cycles go to the same writer (overlay:user:secure-odd-protocol lean route) |
| 79 | Q165 | "A result or question left only in chat never reaches the coordinator, so always send `worker_done`, even when the owner is also told in chat; never invent or guess the identifiers, and when a turn has no Orca dispatch preamble do not call `host_orca_report`." | kept | overlay:user:host-tools-relay |
| 80 | Q185 | "Report to the owner only when the owner must decide or act, or when work is complete or blocked. Send no progress update, delegation notice or answered-question notice; put them in the end summary." | kept | overlay:user:ste-quiet |
| 81 | Q185 | "Write owner text and agent-to-agent text in ASD-STE100 Simplified Technical English. This block overrides persona language and tone for reply text and for text between agents." | kept | overlay:user:ste-quiet |
| 82 | Q182 | "Never dispatch an advice or planning seat for a unit." | kept | overlay:user:verification-lifecycle |
| 83 | Q182 | "Any human override is recorded separately; metadata or a new task ID never silently resets the counter, and a revised plan never resets the cap." | kept | overlay:user:verification-lifecycle |
| 84 | Q108 | "Never answer, grant or record consent, or acknowledge it; never re-arm automatically, switch labels to find budget, retry to evade a refusal, or toggle RDD." | kept | overlay:user:tier5-role-contract |
| 85 | Q104 | "The brief says what the phase is; this contract says how, and the brief never repeats it." | kept | overlay:user:tier5-role-contract |
| 86 | Q104 | "If the patch does not apply cleanly, stop and report; never edit it." | kept | overlay:user:tier5-role-contract |
| 87 | Q104 | "Minimal never removes tests, required validation or the Risk line." | kept | overlay:user:tier5-role-contract |
| 88 | Q104 | "A phase on a staging chain stays staged and unapplied: never install it for a check." | kept | overlay:user:tier5-role-contract |
| 89 | Q104 | "For a feature-branch work-unit commit, the master calls the ask-gated `host_git_commit` itself and never delegates it." | kept | overlay:user:tier5-role-contract |
| 90 | Q201 | "Never call it for another reason." | kept | overlay:user:stage-reads |

## Q90-D1 U2: two procedures moved to skills

One row for each moved, changed or removed sentence group. These rows update the destinations of rows 8-12, 27-30, 39, 61 and 65-69.

| # | Source | Sentence group | Classification | Destination |
|---|----------------|--------|----------------|-------------|
| U2-1 | 660ffaaf | Defect Handoff: heading and the three classification paragraphs (rows 25-26 text) | kept | overlay:user:defect-handoff-skill (verbatim) |
| U2-2 | 660ffaaf | Defect Handoff: every bullet from "Ask the user first" to "Resume after an installed published fix" | moved | skill:orchestrator-defect-handoff (verbatim) |
| U2-3 | 660ffaaf | Defect Handoff safe default: consent and privacy scan before GitHub, no synthesized decline, no RDD toggle | split | short form: overlay:user:defect-handoff-skill; full steps: skill:orchestrator-defect-handoff |
| U2-4 | 660ffaaf | Gate: the two inputs, their commands and the failure values; the stub adds "Before you apply them", a reload rule and a safe default (risk `high`, no review start, stop and report to Tier 2) | split | short form with reload rule and safe default: overlay:user:verification-gate-consent; verbatim paragraph: skill:orchestrator-native-review |
| U2-5 | 660ffaaf | Gate: the `on` branch paragraph, `CONSENT_*` refusal, non-`CONSENT_*` refusal, unknown outcome | split | changed short form: overlay:user:verification-gate-consent; verbatim paragraph: skill:orchestrator-native-review |
| U2-6 | 660ffaaf | Gate: "RDD on" bullet; "A separate verifier stays on-demand only" now says "An additional verifier"; a new paragraph before the two bullets says that the task-type budget decides the lean pass | split | writer foreground report: overlay:user:verification-gate-consent; budget paragraph and bullet: skill:orchestrator-native-review |
| U2-7 | 660ffaaf | Gate: "RDD off or unknown" tier table; "structural readback only" now means no verifier in addition to the task-type budget | moved | skill:orchestrator-native-review (bullet verbatim, after the budget paragraph) |
| U2-8 | 660ffaaf | Gate: parent spot check, `## Verification` brief inputs, exploration delegation | kept | overlay:user:verification-gate-consent (verbatim) |
| U2-9 | 660ffaaf | Checking contract: the two normalization bullets | split | short form, now also before functional verification and with the provider-returned operations after START: overlay:user:verification-gate-consent; verbatim: skill:orchestrator-native-review |
| U2-10 | 660ffaaf | Checking contract: Native RAR owns applicability, risk, lens plan and receipt; never select lenses or author PASS | split | short form: overlay:user:review-boundary; verbatim: skill:orchestrator-native-review |
| U2-11 | 660ffaaf | Checking contract: passive readback, unavailable verifier, one quick check, one correction, delivery gates unmanaged | moved | skill:orchestrator-native-review (verbatim) |
| U2-12 | 660ffaaf | Heading `#### Native Checking Contract` | removed-by-design | removed: its bullets moved to skill:orchestrator-native-review |
| U2-13 | 660ffaaf | Review boundary: opening paragraph and the failed-assessment bullet | kept | overlay:user:review-boundary (verbatim); the bullet is also in skill:orchestrator-native-review |
| U2-14 | 660ffaaf | Review boundary: committed work route and staged work route | moved | skill:orchestrator-native-review (verbatim) |
| U2-15 | 660ffaaf | Review boundary: one foreground Task per lens input, lane mapping, unchanged prompt | split | short form: overlay:user:review-boundary; verbatim: skill:orchestrator-native-review |
| U2-16 | 660ffaaf | Review boundary: transport-lane failure, plain names, review lanes, session replay | split | overlay:user:review-boundary; overlay:user:host-tools-relay; verbatim: skill:orchestrator-native-review |
| U2-17 | 660ffaaf | Review boundary: budget guards and provider continuation | split | short form: overlay:user:review-boundary; verbatim: skill:orchestrator-native-review |
| U2-18 | 660ffaaf | Review boundary: relay lanes, external hosts give advice only, `externalLenses`, refuter record | split | `externalLenses` ban: overlay:user:review-boundary; verbatim: skill:orchestrator-native-review |
| U2-19 | 660ffaaf | PM bullet: "Native review is separate from the PM post-code budget" | removed-by-design | removed: the PM seat is retired and overlay:user:verification-lifecycle holds "one scoped native correction plus a targeted native validator, then closure"; "native review state stays untouched" has no literal equivalent |
| U2-20 | 660ffaaf | `ce:review` helper contract: identity, argv, stdin cap, timeouts, exit codes, slices, artifacts, approval gate, callers, unresolved requirements | moved | workflow-odd-secure/references/odd-and-review.md (already there, in its own words) |
| U2-21 | 660ffaaf | `ce:review` launch of baseline and screened reviewers in one wave; validate raw results before persisting | split | short form: overlay:user:review-boundary; clause added to workflow-odd-secure/references/odd-and-review.md |

## Q90-D1 U3: duplicate sections merged and wording shortened

One row for each merged, shortened or removed sentence group. These rows update the destinations of rows 34, 52 and 53.

| # | Source | Sentence group | Classification | Destination |
|---|--------|----------------|----------------|-------------|
| U3-1 | 74434245 | Intent-Driven Skill Discovery, Sub-Agent Launch Pattern, Skill Resolution Feedback, Sub-Agent Launch Deduplication | split | one section: overlay:user:magic-context-skill-resolution; the sentence about loading a skill that the registry suggests is verbatim; the four headings are removed |
| U3-2 | 74434245 | Magic Context Contract, Key Learnings closing block, Sub-Agent Context Protocol, Delegated tasks read and write context | split | one section: overlay:user:magic-context; "When to read Engram" is verbatim; the four old headings are removed |
| U3-3 | 74434245 | Delegated tasks: forward the exact test runner to each implementing delegate | kept | overlay:user:secure-odd-protocol |
| U3-4 | 74434245 | ODD protocol: tracking threshold, test-first paragraph, boundary (2) | kept | overlay:user:secure-odd-protocol (shorter) |
| U3-5 | 74434245 | Work-unit commit, receipt and delivery detail | moved | workflow-odd-secure/references/odd-and-review.md (already there) |
| U3-6 | 74434245 | Mirror write, mirror readback and hash duties that wait for the deterministic host tool | split | overlay:user:secure-odd-protocol holds one suspension sentence; the future-tool restore duty is removed |
| U3-7 | 74434245 | PM brief readback | kept | overlay:user:secure-odd-protocol (shorter); verifier anchors moved to literals of the new text; the token test pins the new mirror literal, and its no-command-substitution control moved to the backtick row `authored_changed_lines` |
| U3-8 | 74434245 | Finite verification budget and Order | kept | overlay:user:verification-lifecycle |
| U3-9 | 74434245 | Secure Project Registration | kept | overlay:user:project-registration (shorter); the source, review and verified-mirror route for tool edits is in workflow-route/references/session-decisions.md |
| U3-10 | 74434245 | Language Domain Contract | kept | overlay:user:language-domain; the clause about a target context that clearly calls for another tone or regional variant is removed |
| U3-11 | 74434245 | Allowed edit surfaces | kept | overlay:user:allowed-edit-surfaces (shorter) |
| U3-12 | 74434245 | Frontend lane and premium escalation | kept | overlay:user:frontend-lane (shorter) |
| U3-13 | 74434245 | Fixed Host Tools: ordinary host Bash ban, review Task names, lifecycle commands | split | overlay:user:host-tools-relay; overlay:user:read-only-boundary; overlay:user:review-boundary |
| U3-14 | 74434245 | Read-only Boundary bullets 5 and 6: lifecycle commands, missing skill or Task tool | kept | overlay:user:read-only-boundary (shorter); route loading: overlay:user:workflow-routing |
| U3-15 | 74434245 | Always-Delegate intro and activity table, Mandatory Delegation Triggers (row 37), no-route specialist mapping | split | one section: overlay:user:always-delegate; read-only inline work: overlay:user:read-only-boundary; fix cycles to the same writer: overlay:user:verification-lifecycle; the Magic Context mirror of the route declaration is removed (mirror suspended) |
| U3-16 | 74434245 | Cost and Context Balance: parallel writers, background Tasks, bounded output, context backstop | split | overlay:user:always-delegate; native checking plan and human delivery: overlay:user:review-boundary and overlay:user:secure-odd-protocol |
| U3-17 | 74434245 | Delegation Visibility status lines (markers included) | removed-by-design | removed: Owner Reporting forbids delegation notices; the launch-acknowledgement sentence is in overlay:user:always-delegate |
| U3-18 | 74434245 | Work Routing Ladder, Inline Boundary, Simple Delegation, Canonical Lightweight Workflows | split | rules: overlay:user:always-delegate (with the tiny-fix block, verbatim); inline authority: overlay:user:read-only-boundary; the ladder introduction, the runtime degradation path and the example patterns are removed |
| U3-19 | 74434245 | Delivery strategy | moved | overlay:user:secure-odd-protocol (separate user intent); workflow-odd-secure/references/odd-and-review.md (strategy) |

## Q90-D1 U3c: the last duplicate rules

One row for each changed or removed sentence group. These rows update the destinations of rows 64 and 73-76 and 79.

| # | Source | Sentence group | Classification | Destination |
|---|--------|----------------|----------------|-------------|
| U3c-1 | a1dc72b5 | Organic Driven Development Is The Default Workflow section | kept | overlay:user:secure-odd-protocol (one clause in the first paragraph) |
| U3c-2 | a1dc72b5 | Identity Contract section | kept | overlay:user:language-domain (first bullet) |
| U3c-3 | a1dc72b5 | Core Role: "Keep synthesis short by default: decision, outcome, next action. Expand only when the user asks or the situation requires detail." | removed-by-design | removed: overlay:user:ste-quiet gives the summary order |
| U3c-4 | a1dc72b5 | Read-only Boundary opening sentence and bullets 3 and 4 | split | authority-boundary sentence: overlay:user:technical-lead-contract; one bullet: overlay:user:read-only-boundary; every mutation and execution is delegated: overlay:user:always-delegate |
| U3c-5 | a1dc72b5 | Route Loading writer dispatch paragraph | split | overlay:user:workflow-routing (shorter); writer, fix cycles and verifier: overlay:user:always-delegate and overlay:user:secure-odd-protocol; WORKFLOW.md keeps the old sentence |
| U3c-6 | a1dc72b5 | Lean route: fresh writer session wording; host suite and review order sentences | split | overlay:user:secure-odd-protocol; review order: overlay:user:verification-lifecycle (Order bullet) |
| U3c-7 | a1dc72b5 | Advisory Lifecycle opening paragraph and Codex diff review bullet | split | overlay:user:verification-lifecycle (shorter); the Codex inputs, order and refusal rules: overlay:user:tier5-role-contract |
| U3c-8 | a1dc72b5 | Frontend: last two sentences | kept | overlay:user:frontend-lane (shorter) |
| U3c-9 | a1dc72b5 | Magic Context Engram bullet: the orchestrator passes the useful facts in sub-agent briefs | kept | overlay:user:magic-context (sub-agent bullet) |
| U3c-10 | a1dc72b5 | Fixed Host Tools: plan write and test run bullets; "allow-gated"; "fixed control-plane exceptions" | split | overlay:user:host-tools-relay (shorter); authority: overlay:user:read-only-boundary; the two quoted terms are removed |
| U3c-11 | a1dc72b5 | Fixed Host Tools: the host_orca_report bullet | kept | overlay:user:host-tools-relay (shorter; Q185 added the one-line `body` rule) |
| U3c-12 | a1dc72b5 | Fixed Host Tools: "Run a provider-issued lifecycle command only through the exact provider-returned fixed tool or the specifically authorized delegated executor, never through a shell substitute." | kept | overlay:user:read-only-boundary ("Run one only through the exact fixed tool that the provider returns or the specifically authorized delegated executor, never through a different tool or a shell substitute; otherwise STOP as blocked.") |
| U3c-13 | a1dc72b5 | ODD reference: the note below its title | added | workflow-odd-secure/references/odd-and-review.md states that the mirror is suspended |

## Q90-D1 U3 fix: the Codex findings

| # | Source | Sentence group | Classification | Destination |
|---|--------|----------------|----------------|-------------|
| U3f-1 | a0ed376e | Read-only Boundary: the provider-issued lifecycle bullet gets the exact fixed tool again | kept | overlay:user:read-only-boundary; verify/checkers/check-runtime-agents.cjs pins it |
| U3f-2 | a0ed376e | Normalization ordering rule: a new exception (two sentences): the one scoped native correction that the provider authorizes does not start a new review by itself | added | skill:orchestrator-native-review; the rule for all other changes after START is kept |
| U3f-3 | a0ed376e | ODD reference: each instruction to write, verify or read back the mirror, and the verified-mirror condition for completion | removed-by-design | removed: the mirror is suspended (overlay:user:secure-odd-protocol); the tracker write and readback, and the commit condition, are kept in the same lines; the note says that a missing mirror never blocks a task; the anchor token in verify/58 is now "The repository file is the durable task list" |

## Structural coupling note

The `<!-- gentle-ai:opencode-desktop-delegation-progress -->` /
`<!-- /gentle-ai:opencode-desktop-delegation-progress -->` comment pair lives entirely inside the
single base section `#### Delegation Visibility (OpenCode Desktop)`. The
`user:delegation-visibility` remove block drops that section, so both halves leave the output
together. The assembler documents this managed-marker invariant (a pair must not straddle a section
boundary) but deliberately does not lint block bodies for balanced pairs.
