# Diff review brief: workflow prompts and grants for the staged review (Q201)

Review the diff `git diff HEAD^ HEAD` in this worktree (the change has tree 0f032928f18ccedfac8db9b4c283d0659e48cafa; HEAD also holds review-input/). Review only; do not change code and do not run tests.
Specs (copies in this worktree): `review-input/q201-staged-review-spec.md` (S12 to S20, section 9) and `review-input/q201-u5-stage-rework-spec.md` (sections 8 and 9).
Test evidence: 1340 tests in the affected modules, 1339 pass, 1 skipped, 0 fail. The prompt assembly check exits 0.

Look first at:
1. A text that lets an agent grant, record or acknowledge consent, or that treats a brief as consent.
2. A text that disagrees with the specs: tool name, argument, order of the steps, or refusal rule.
3. Two texts (overlay, tier-5, tier-2, tier-1, the two skills) that give different rules for the same step.
4. The grant `host_stage_rework`: allow only for `gentle-orchestrator`, deny in the global block.
5. A test pin that was made weaker. The prompt size limit went from 47997 to 49365 characters; Tier 2 accepted this.

Risk: medium (prompts and one permission).
Threat model: in scope: a confused agent that starts a review without consent, or returns a stage for a wrong reason. Out of scope: hostile local users.

Give each finding with the file, the line and the wrong result. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.

The files of the diff (your hook refuses `--stat`; read each file directly in the worktree):

 global-config/opencode.json                        |  2 ++
 .../prompts/gentle-orchestrator/assembled.md       | 23 ++++++++++++------
 .../gentle-orchestrator/normative-ledger.md        |  8 ++++---
 .../prompts/gentle-orchestrator/overlay.md         | 23 ++++++++++++------
 .../skills/orchestrator-native-review/SKILL.md     |  2 +-
 .../references/odd-and-review.md                   |  4 +++-
 roles/tier-1.md                                    | 15 +++++++++---
 roles/tier-2.md                                    | 19 ++++++++++-----
 roles/tier-5.md                                    | 17 ++++++++++----
 tests/test_orchestrator_only_grants.py             |  4 +++-
 tests/test_orchestrator_prompt_source.py           |  8 ++++---
 tests/test_q108_daily_review_consent.py            | 27 ++++++++++++++++++----
 tests/test_q90_d1_u2_skills.py                     |  8 +++++++
 tests/test_q90_d1_u3_prompt.py                     |  2 +-
 14 files changed, 120 insertions(+), 42 deletions(-)
