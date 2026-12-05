"""Static checks for the PM handoff contract.

The PM's RUNTIME behaviour is HOST-ONLY. The falsifier is a live `pm-odd`
dispatch whose result envelope records the anchor comparison.
"""

from pathlib import Path
import json
import re
import unittest


SPEC_PATH = Path(__file__).resolve().parents[1] / "docs/specs/pm-handoff.md"
WORKFLOW_PATH = Path(__file__).resolve().parents[1] / "WORKFLOW.md"
ODD_SKILL_PATH = (
    Path(__file__).resolve().parents[1]
    / "global-config/skills/workflow-odd-secure/SKILL.md"
)
SYSTEMATIC_SKILL_PATH = (
    Path(__file__).resolve().parents[1]
    / "global-config/skills/workflow-systematic/SKILL.md"
)
BUDGET_HEADING = "## Verification and advice budget by task type"
SIX_ROUTE_CLASSES = (
    "Tiny fix",
    "Small feature",
    "Substantial feature",
    "Bug investigation",
    "Documentation",
    "Global tooling change",
)
DOCS_ALLOWLIST_TERMS = (
    "odd/tasks/**",
    "odd/advice/**",
    "ROUTER-LOG.md",
    "CLAIM-RETRACTIONS.md",
    "docs/TODO.md",
    "docs/TODO-HISTORY.md",
    "non-Constraints/non-decisions",
    "uncertainty fails closed",
    "Any test/verifier reader disqualifies the unit",
    "WORKFLOW.md",
    "AGENTS.md",
    "docs/specs/**",
    "global-config/**",
    "ANCHOR_MANIFEST",
    "command-changing docs",
    "No automatic source-comment exemption",
)
BUDGET_TERMS = (
    "zero pre-advice",
    "zero post-advice",
    "zero `gentle-ai-verify`",
    "one pre-advice phase",
    "one post-code check",
    "`ce:review` substitutes",
    "explicit exception",
    "security boundary",
    "uncertainty",
    "live fallback/independence",
    "explicitly reduced small-model profile",
    "one independent verifier",
    "Generated inherits source",
    "Counts are check phases, not numbers of baseline reviewers",
    "opencode-go/deepseek-v4.1-flash",
    "NOT treated as a small/reduced profile",
    "owner decision, 2026-10-21",
)
ONE_CORRECTION_TERMS = (
    "Two-cycle correction cap",
    "`FIX_CYCLE_CAP = 2`",
    "one initial writer plus up to TWO fresh correction writers, one per fix cycle",
    "cycle 2 runs only when cycle 1's targeted recheck finds an unresolved defect or a regression on the same finding IDs",
    "all pre-commit post-code gates",
    "`ce:review` and external advice",
    "SAME candidate",
    "finding IDs",
    "one consolidated fix brief",
    "install first, then refine on the installed base",
    "targeted recheck",
    "`NEEDS_INPUT`",
    "`BLOCKED`",
    "`correction_rounds_used`",
    "`0|1|2`",
    "past the cap the unit returns `NEEDS_INPUT`",
    "a fresh Gate 1 escalation on the revised plan never resets the cap",
    "record any override separately",
    "metadata or a new task ID never silently resets the counter",
    "targeted native validator",
    "no PM advisor or verifier cycle",
    "escalated after commit owes the applicable post-code check on the committed candidate",
    "any correction is a new commit, never rewriting history",
)
LOCAL_WRITER_TERMS = (
    "`gentle-ai-worker-local`",
    "exactly ONE changed file per writer Task",
    "cloud writers may batch a coherent multi-file unit",
)
STATIC_DIAGNOSTIC_SENTENCE = (
    "The FIRST post-code verification pass runs on the SAME INITIAL candidate and includes the "
    "required tests, the post-code advisor or `ce:review`, the verifier where the budget owes one, "
    "the Tier 4 Codex spec/result review where the unit's budget owes it, and `aft_inspect` or "
    "applicable static diagnostics for every changed path. All findings join the first correction "
    "batch. Running diagnostics for the first time only after correction is a process defect."
)
ESCALATION_TERMS = (
    "Mechanical escalation check after each fix-cycle writer",
    "any changed path outside the Gate 1 plan's target list",
    "TINY_FIX_DENYLIST_PATH_PATTERNS",
    "using that existing matching semantics and no new glob dialect",
    "hasExecutableFileTripwire",
    "a new or changed executable/shebang path not approved at Gate 1",
    "any schema, CLI-flag or pinned-anchor change beyond the named finding",
    "expected-vs-unexpected pinned-test/anchor-failure distinction",
    "classified as expected (named by the finding) or unexpected",
    "Any hit requires a fresh Gate 1 on the revised plan",
    "the fresh Gate 1 authorizes the revised plan and never resets the cap",
)
LEDGER_TERMS = (
    "Fix-cycle ledger",
    "`cycle_no`",
    "`source` (`codex|advisor|test|gate2`)",
    "`finding_ids`",
    "`files_changed`",
    "`escalation_check`",
    "`test result`",
    "`recheck verdict`",
    "An empty value is recorded as `none`",
    "`abandoned` or `interrupted`",
    "in the recheck-verdict column",
    "Intermediate cycle evidence is held in the conversation until the END of the unit",
    "append ONE complete ledger through `host_plan_write`",
    "committed with Gate 2",
    "no separate `docs(odd)` commit per cycle",
    "summarise it in",
    "`pm-unit-result/v1`",
)
EXHAUSTION_TERMS = (
    "counted per unit and never per finding",
    "Exhaustion applies only after cycle 2",
    "the same unresolved blocker after cycle 2 buys no further cycle",
    "a new finding with new finding IDs after cycle 2 also buys no third cycle",
    "because the cap counts per unit, not per finding",
)


TRUE_BRIEF_CLAIM = "exactly one work unit"
# The claim is true only of a single brief, so it is accepted only in its exact
# brief-scoped form; any other prefix is a blanket PM-session claim.
TRUE_BRIEF_PREFIXES = ("brief is ", "brief is still ")

# Q154 cycle-2 fix: the owning PM session accepts SUCCESSIVE per-unit briefs, so a
# blanket one-unit-per-session claim is FALSE. "Every PM Task brief is exactly one
# work unit" stays TRUE: the brief is one unit, the session hosts several.
SUCCESSIVE_BRIEFS_TERMS = (
    "SUCCESSIVE per-unit briefs",
    "session ownership never merges counters",
)
FORBIDDEN_BLANKET_SESSION_CLAIMS = (
    "one unit per PM session",
    "Keep one unit per PM session",
    "coordinator for exactly one",
)


def blanket_session_claim_errors(text):
    """Return every blanket one-unit-per-PM-session claim in TEXT.

    ``exactly one work unit`` is legitimate only in its brief-scoped form, so an
    occurrence is accepted only when it is prefixed by "brief is " or "brief is
    still ". That keeps the true sentence while failing a blanket PM-session claim.
    """
    errors = [
        "forbidden blanket PM-session claim: " + phrase
        for phrase in FORBIDDEN_BLANKET_SESSION_CLAIMS
        if phrase in text
    ]
    for match in re.finditer(TRUE_BRIEF_CLAIM, text):
        if not text[:match.start()].endswith(TRUE_BRIEF_PREFIXES):
            errors.append("blanket 'exactly one work unit' claim is not brief-scoped")
    return errors


def successive_briefs_errors(text):
    """Return the missing successive-briefs rule or a deleted brief-scoped claim."""
    errors = [
        "missing successive-briefs term: " + term
        for term in SUCCESSIVE_BRIEFS_TERMS
        if term not in text
    ]
    scoped = [
        match
        for match in re.finditer(TRUE_BRIEF_CLAIM, text)
        if text[:match.start()].endswith(TRUE_BRIEF_PREFIXES)
    ]
    if not scoped:
        errors.append("missing the true brief-scoped claim: " + TRUE_BRIEF_CLAIM)
    return errors


def matrix_section(text):
    """Return the budget section, or raise ValueError when absent."""
    match = re.search(rf"^{re.escape(BUDGET_HEADING)}$", text, re.MULTILINE)
    if not match:
        raise ValueError(BUDGET_HEADING)
    remainder = text[match.end():]
    end = remainder.find("\n## ")
    return remainder if end < 0 else remainder[:end]


def missing_terms(text, terms):
    return [term for term in terms if term not in text]


def verification_budget_errors(text):
    errors = []
    try:
        section = matrix_section(text)
    except ValueError:
        return ["missing section: " + BUDGET_HEADING]
    for term in SIX_ROUTE_CLASSES:
        if term not in section:
            errors.append("missing route class: " + term)
    for term in BUDGET_TERMS:
        if term not in section:
            errors.append("missing budget term: " + term)
    for phrase in ("Repeat this loop as needed", "Repeat as needed"):
        if phrase in text:
            errors.append("open-ended refinement wording remains: " + phrase)
    if "only for a code-changing unit" in text:
        errors.append("code-only post-code gate remains")
    return errors


def docs_allowlist_errors(text):
    try:
        section = matrix_section(text)
    except ValueError:
        return ["missing section: " + BUDGET_HEADING]
    return ["missing allowlist term: " + term for term in missing_terms(section, DOCS_ALLOWLIST_TERMS)]


def one_correction_errors(text):
    try:
        section = matrix_section(text)
    except ValueError:
        return ["missing section: " + BUDGET_HEADING]
    return ["missing correction-cap term: " + term for term in missing_terms(section, ONE_CORRECTION_TERMS)]


def local_writer_errors(text):
    try:
        section = matrix_section(text)
    except ValueError:
        return ["missing section: " + BUDGET_HEADING]
    return ["missing local-writer term: " + term for term in missing_terms(section, LOCAL_WRITER_TERMS)]


def static_diagnostic_errors(text):
    if STATIC_DIAGNOSTIC_SENTENCE not in text:
        return ["missing first-pass static-diagnostic sentence"]
    return []


def escalation_errors(text):
    return ["missing escalation-check term: " + term for term in ESCALATION_TERMS if term not in text]


def ledger_errors(text):
    return ["missing fix-cycle-ledger term: " + term for term in LEDGER_TERMS if term not in text]


def exhaustion_errors(text):
    return ["missing post-cycle-2 exhaustion term: " + term for term in EXHAUSTION_TERMS if term not in text]


def envelope_section(spec):
    match = re.search(r"^## Versioned result envelope$", spec, re.MULTILINE)
    if not match:
        return ""
    remainder = spec[match.end():]
    end = remainder.find("\n## ")
    return remainder if end < 0 else remainder[:end]


def envelope_errors(spec):
    envelope = envelope_section(spec)
    terms = (
        '"correction_rounds_used"',
        '"fix_cycles"',
        '`0|1|2`',
        '"docs_exemption"',
        '"changed_paths"',
        '"rationale"',
        '"stats"',
        '"diff_check"',
        '"branch_head"',
        '"asserted_references"',
        '"pm_check"',
        '"orchestrator_readback"',
        '`advice_record` status `not-applicable`',
        "`git diff --check`",
        "any test reader makes the unit normative",
    )
    return ["missing envelope/docs evidence term: " + term for term in missing_terms(envelope, terms)]


class PMHandoffSpecTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = SPEC_PATH.read_text(encoding="utf-8")

    def assert_anchor_contract(self, spec):
        brief = spec.split("## PM prompt boundary", 1)[0]
        self.assertIn("exact line count", brief)
        self.assertIn("exact literal text of its last line", brief)
        self.assertIn("feature-branch `HEAD` commit SHA", brief)
        self.assertIn("stale or truncated working-tree tracker", brief)
        self.assertIn("does not establish that the tracker contents are committed", brief)
        self.assertIn("does not catch whitespace-only", brief)
        self.assertIn("not a cryptographic witness", brief)
        self.assertIn("SUSPENDED", brief)
        self.assertIn("deterministic host tool lands", brief)
        self.assertIn("host_git_head", spec)
        self.assertIn("`branch` equals the brief's `feature_branch` exactly", spec)
        self.assertIn("linked worktree is supported and is NOT a blocker", spec)
        self.assertIn("branch: null", spec)
        self.assertIn("detached: true", spec)
        self.assertIn("unborn branch", spec)

    def test_brief_specifies_deterministic_anchor_and_suspended_hash_duty(self):
        self.assert_anchor_contract(self.spec)

    def test_readback_requires_anchor_comparison_and_preserves_planning_skip(self):
        readback = self.spec.split("## Route validation and ordered execution", 1)[1].split(
            "## Versioned result envelope", 1
        )[0] + self.spec.split("## Closure and metadata work unit", 1)[1]
        self.assertIn("anchor", readback.lower())
        self.assertIn("at unit start", readback.lower())
        self.assertIn("planning", readback.lower())
        self.assertIn("comparison is skipped", readback.lower())
        self.assertIn("BLOCKED", readback)
        self.assertIn("SUSPENDED", readback)
        self.assertIn("deterministic host tool lands", readback)
        self.assertNotIn("supplied `tracker_sha256`", readback)
        self.assertNotIn("final tracker SHA-256", readback)

    def test_result_envelope_records_anchor_observations_outcome_and_block_reason(self):
        envelope = self.spec.split('"readback": {', 1)[1].split("\n  }", 1)[0]
        for term in ("anchor_comparison", "line_count", "last_line_text", "head_commit_sha", "working-tree", "outcome", "BLOCKED"):
            self.assertIn(term, envelope)

    def planner_handoff_gaps(self, spec):
        marker = "## Planner handoff (installed and live)"
        if marker not in spec:
            return [marker]
        section = spec.split(marker, 1)[1].split("\n## ", 1)[0]
        required = ("installed and deployed as of 2026-10-25",
                    "selects only the pre-code advisors the task class and impact require",
                    "RAW output", "never accepts a PM or orchestrator summary",
                    "Gate 1", "Gate 2", "BEFORE the PM completes or ticks the unit",
                    "BEFORE the work-unit commit",
                    "Gate 2 runs once on the cumulative candidate after the final fix cycle",
                    "after any post-Gate-2 revision", "Tier 4 Codex",
                    "TECHNICAL only", "no writer and no review lens", "Deferred Q90-D1",
                    "only AFTER the PM layer becomes active")
        gaps = [term for term in required if term not in section]
        for phrase in ("not installed, deployed, or live", "Planned Planner handoff", "source-only",
                       "every applicable `advisor-*-pre`", "EVERY applicable `advisor`"):
            if phrase in section:
                gaps.append("removed phrase remains: " + phrase)
        if "PM closes the unit before Gate 2" in section:
            gaps.append("PM closes before Gate 2")
        return gaps

    def test_planner_handoff_is_live_and_gate_owned(self):
        self.assertEqual(self.planner_handoff_gaps(self.spec), [])
        mutated = self.spec.replace("BEFORE the PM completes or ticks the unit",
                                    "after the PM completes the unit")
        self.assertNotEqual(mutated, self.spec, "the pre-commit needle must be present to mutate")
        self.assertTrue(self.planner_handoff_gaps(mutated))

    def test_only_the_planner_dispatches_advisors(self):
        root = Path(__file__).resolve().parents[1]
        handoff = (root / "docs/ADVISOR-HANDOFF.md").read_text(encoding="utf-8")
        self.assertIn(
            "All twelve split advisors are dispatched through the Planner's task permissions",
            handoff,
        )
        self.assertNotIn("dispatched through the orchestrator's task permissions", handoff)
        workflow = WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("The Planner dispatches and records advisor findings mechanically", workflow)
        self.assertNotIn("The orchestrator routes and aggregates advisor findings", workflow)

    def test_planner_dispatches_only_advisors_not_ce_review(self):
        root = Path(__file__).resolve().parents[1]
        odd = ODD_SKILL_PATH.read_text(encoding="utf-8")
        self.assertIn("The Planner dispatches only the registered post-code `advisor-*` checks", odd)
        self.assertIn("stays with its existing route owner, the PM or the orchestrator", odd)
        self.assertNotIn("The Planner runs the required post-code check", odd)
        self.assertNotIn("`ce:review` where it substitutes)", odd)
        tier5 = (root / "roles/tier-5.md").read_text(encoding="utf-8")
        self.assertIn("the post-code `advisor-*` check", tier5)
        self.assertNotIn("the post-code advisory check", tier5)
        spec = SPEC_PATH.read_text(encoding="utf-8")
        self.assertIn("The Planner dispatches the required post-code `advisor-*` check", spec)
        self.assertIn("stays with its existing route owner", spec)
        self.assertNotIn("the Planner runs the required post-code advisory check", spec)
        workflow = WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("The Planner dispatches the post-code `advisor-*` check", workflow)
        self.assertNotIn("The Planner runs the post-code advisory check", workflow)

    def test_positive_control_detects_post_commit_gate2(self):
        mutated = self.spec.replace("BEFORE the work-unit commit",
                                    "after the work-unit commit", 1)
        self.assertNotEqual(mutated, self.spec, "the pre-commit needle must be present to mutate")
        self.assertTrue(self.planner_handoff_gaps(mutated),
                        "a post-commit Gate 2 must fail the pre-commit control")

    def test_old_hash_obligation_wording_is_gone(self):
        brief = self.spec.split("## PM prompt boundary", 1)[0]
        self.assertNotIn("`tracker_sha256` (unit-start", brief)
        self.assertNotIn("`mirror_sha256` (SHA-256", brief)
        self.assertNotIn("supplied `tracker_sha256`", self.spec)
        self.assertNotIn("computed_tracker_sha256", self.spec)
        self.assertNotIn("supplied_mirror_sha256", self.spec)

    def assert_metadata_ownership_contract(self, spec):
        closure = spec.split("## Closure and metadata work unit", 1)[1]
        self.assertIn("metadata worker updates and commits the repository files only", closure.lower())
        self.assertIn("deterministic host tool", closure.lower())
        self.assertIn("owns the Magic Context mirror write and verification", closure)
        self.assertIn("invoked by the orchestrator", closure)
        self.assertNotIn("metadata worker mirrors the complete canonical tracker body", closure)
        self.assertNotIn("reads back both stores", closure)
        self.assertNotIn("complete Magic Context mirror readback", closure)
        self.assertIn("PM still never reads or touches the mirror body", closure)
        self.assertIn(
            "`metadata_work_unit` covers only the metadata worker's repository-file updates and commit",
            spec,
        )

    def test_deterministic_host_tool_owns_mirror_write_and_verification(self):
        self.assert_metadata_ownership_contract(self.spec)

    def test_ownership_positive_control_rejects_old_metadata_worker_duty(self):
        mutated = self.spec.replace(
            "metadata worker updates and commits the repository files only",
            "metadata worker mirrors the complete canonical tracker body",
            1,
        )
        with self.assertRaises(AssertionError):
            self.assert_metadata_ownership_contract(mutated)

    def assert_review_order_contract(self, spec):
        execution = spec.split("## Route validation and ordered execution", 1)[1].split(
            "## Versioned result envelope", 1
        )[0]
        self.assertIn("post-code advisory review from the Planner before the work-unit commit", execution)
        self.assertIn("all advisory blockers must be resolved before the work-unit commit", execution)
        commit = execution.index("staged reviewability receipt and authorized PM-owned work-unit commit")
        self.assertIn("native review risk assessment against the committed candidate", execution)
        assessment = execution.index("native review risk assessment against the committed candidate")
        self.assertLess(commit, assessment)
        self.assertIn("The pre-apply assessment requirement is removed", execution)

    def test_pm_advice_blockers_precede_commit_and_native_assessment_follows_it(self):
        self.assert_review_order_contract(self.spec)

    def test_review_order_positive_control_rejects_pre_apply_assessment(self):
        mutated = self.spec.replace(
            "native review risk assessment against the committed candidate",
            "native review risk assessment before apply or install",
            1,
        )
        with self.assertRaises(AssertionError):
            self.assert_review_order_contract(mutated)

    def test_anchor_positive_control_rejects_removed_host_git_head_mechanism(self):
        mutated = self.spec.replace("host_git_head", "host-git-head")
        with self.assertRaises(AssertionError):
            self.assert_anchor_contract(mutated)

    def test_anchor_positive_control_rejects_mutated_anchor_definition(self):
        mutated = self.spec.replace(
            "exact line count", "approximate line count", 1
        )
        with self.assertRaises(AssertionError):
            self.assert_anchor_contract(mutated)

    def test_positive_control_detects_removed_required_anchor_field(self):
        mutated = self.spec.replace("last line", "final paragraph", 1)
        with self.assertRaises(AssertionError):
            self.assert_anchor_contract(mutated)

    def test_standalone_tiny_fix_allows_none_tracker_but_requires_branch_sha(self):
        self.assert_standalone_tiny_fix_anchor_contract(self.spec)

    def assert_standalone_tiny_fix_anchor_contract(self, spec):
        brief = spec.split("## PM prompt boundary", 1)[0]
        self.assertIn("standalone tiny fix", brief)
        self.assertIn("only the tracker-derived line-count and last-line components are `none`", brief)
        self.assertIn("branch `HEAD` commit SHA is required for every non-planning unit", brief)
        comparison = spec.split("At unit start, the PM reads the tracker path", 1)[1].split(
            "The PM does not fetch", 1
        )[0]
        self.assertIn("tracker comparison is skipped rather than blocked", comparison)
        self.assertIn(
            "branch `HEAD` commit SHA is required for every non-planning unit and its comparison still runs",
            comparison,
        )
        self.assertIn("including the branch `HEAD` commit SHA, are explicitly `none`", comparison)
        self.assertIn(
            "For every non-planning unit, including a standalone tiny fix, a missing or mismatched branch `HEAD` commit SHA blocks the unit",
            comparison,
        )

    def test_standalone_tiny_fix_positive_control_rejects_removed_standalone_authorization(self):
        marker = "standalone tiny fix"
        self.assertIn(marker, self.spec)
        mutated = self.spec.replace(marker, "unsupported tiny fix")
        with self.assertRaises(AssertionError):
            self.assert_standalone_tiny_fix_anchor_contract(mutated)

    def test_positive_control_detects_removed_nonplanning_branch_sha_authorization(self):
        marker = (
            "branch `HEAD` commit SHA is required for every non-planning unit "
            "and its comparison still runs"
        )
        self.assertEqual(self.spec.count(marker), 1)
        brief = self.spec.split("## PM prompt boundary", 1)[0]
        self.assertNotIn(marker, brief)
        self.assertIn(
            "branch `HEAD` commit SHA is required for every non-planning unit", brief
        )
        mutated = self.spec.replace(
            marker,
            "branch `HEAD` commit SHA is optional for non-planning units "
            "and its comparison is skipped",
        )
        with self.assertRaisesRegex(AssertionError, re.escape(marker)):
            self.assert_standalone_tiny_fix_anchor_contract(mutated)


class VerificationBudgetContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = SPEC_PATH.read_text(encoding="utf-8")
        cls.workflow = WORKFLOW_PATH.read_text(encoding="utf-8")
        cls.odd_skill = ODD_SKILL_PATH.read_text(encoding="utf-8")
        cls.systematic_skill = SYSTEMATIC_SKILL_PATH.read_text(encoding="utf-8")

    def test_pm_spec_has_finite_budget_docs_allowlist_and_local_rule(self):
        self.assertEqual(verification_budget_errors(self.spec), [])
        self.assertEqual(docs_allowlist_errors(self.spec), [])
        self.assertEqual(one_correction_errors(self.spec), [])
        self.assertEqual(local_writer_errors(self.spec), [])

    def test_result_envelope_records_correction_rounds_and_docs_evidence(self):
        self.assertEqual(envelope_errors(self.spec), [])
        match = re.search(r"```json\n(.*?)```", self.spec, re.DOTALL)
        assert match is not None, "result envelope must contain a json code fence"
        payload = json.loads(match.group(1))
        rounds = payload["correction_rounds_used"]
        self.assertIsInstance(rounds, int)
        self.assertNotIsInstance(rounds, bool)
        self.assertIn(rounds, (0, 1, 2))
        self.assertEqual("docs_exemption" in payload, True)

    def test_workflow_declares_the_same_finite_budget(self):
        for check in (
            verification_budget_errors,
            docs_allowlist_errors,
            one_correction_errors,
            local_writer_errors,
        ):
            with self.subTest(check=check.__name__):
                self.assertEqual(check(self.workflow), [])

    def test_odd_skill_applies_the_budget_and_local_rule(self):
        self.assertIn(BUDGET_HEADING.removeprefix("## "), self.odd_skill)
        self.assertIn("up to TWO fresh correction writers", self.odd_skill)
        self.assertIn("`FIX_CYCLE_CAP = 2`", self.odd_skill)
        self.assertIn("exactly ONE changed file per writer Task", self.odd_skill)
        self.assertIn("true docs/metadata unit", self.odd_skill)
        self.assertIn("`gentle-ai-worker-local`", self.odd_skill)

    def test_systematic_skill_applies_the_budget_without_a_post_code_loop(self):
        self.assertIn(BUDGET_HEADING.removeprefix("## "), self.systematic_skill)
        self.assertIn("up to TWO fresh correction writers", self.systematic_skill)
        self.assertIn("`FIX_CYCLE_CAP = 2`", self.systematic_skill)
        self.assertIn("exactly ONE changed file per writer Task", self.systematic_skill)
        self.assertIn("true docs/metadata unit", self.systematic_skill)
        self.assertNotIn("post-code advice", self.systematic_skill.lower())

    def test_static_diagnostics_join_the_first_post_code_pass_on_every_surface(self):
        surfaces = {
            "pm-handoff spec": self.spec,
            "WORKFLOW.md": self.workflow,
            "workflow-odd-secure": self.odd_skill,
            "workflow-systematic": self.systematic_skill,
        }
        for name, text in surfaces.items():
            with self.subTest(surface=name):
                self.assertEqual(static_diagnostic_errors(text), [])
        mutated = self.spec.replace("SAME INITIAL candidate", "later candidate", 1)
        self.assertTrue(
            static_diagnostic_errors(mutated),
            "moving diagnostics off the initial candidate must fail the first-pass control",
        )

    def test_mutation_control_rejects_open_allowlist(self):
        mutated = self.spec.replace("uncertainty fails closed", "uncertainty may be inferred", 1)
        self.assertTrue(docs_allowlist_errors(mutated), "an open allowlist must fail the docs control")

    def test_mutation_control_rejects_test_reader_exemption(self):
        mutated = self.spec.replace(
            "Any test/verifier reader disqualifies the unit",
            "A test/verifier reader may be ignored",
            1,
        )
        self.assertTrue(docs_allowlist_errors(mutated), "a test-reader exemption must fail closed")

    def test_mutation_control_rejects_open_ended_correction_loop(self):
        needle = "one initial writer plus up to TWO fresh correction writers, one per fix cycle"
        self.assertIn(needle, self.spec, "the correction-cap needle must be present to mutate")
        for replacement in (
            "one initial writer and repeat as needed",
            "one initial writer plus up to THREE fresh correction writers",
        ):
            with self.subTest(replacement=replacement):
                mutated = self.spec.replace(needle, replacement, 1)
                self.assertNotEqual(mutated, self.spec, "the mutation must change the spec")
                self.assertTrue(one_correction_errors(mutated), "an open loop must fail the correction cap")

    def test_mutation_control_rejects_reduced_or_open_correction_value_space(self):
        self.assertIn("`0|1|2`", self.spec, "the value-space needle must be present to mutate")
        for replacement in ("`0|1`", "any non-negative integer"):
            with self.subTest(replacement=replacement):
                mutated = self.spec.replace("`0|1|2`", replacement, 1)
                self.assertNotEqual(mutated, self.spec, "the mutation must change the spec")
                self.assertTrue(one_correction_errors(mutated), "a wrong value space must fail the cap")

    def test_mutation_control_rejects_unbounded_local_batch(self):
        mutated = self.spec.replace(
            "exactly ONE changed file per writer Task",
            "any number of changed files per writer Task",
            1,
        )
        self.assertTrue(local_writer_errors(mutated), "an unbounded local batch must fail the rule")

    def test_mutation_control_rejects_missing_verifier_tier(self):
        mutated = self.spec.replace("one independent verifier", "an optional verifier")
        self.assertTrue(verification_budget_errors(mutated), "the high verifier tier must be present")

    def test_mutation_control_rejects_missing_correction_counter(self):
        mutated = self.spec.replace('"correction_rounds_used": 0,', "", 1)
        self.assertTrue(envelope_errors(mutated), "the envelope must record correction_rounds_used")

    def test_mutation_controls_reject_code_only_gate_and_native_loop(self):
        code_only = self.spec.replace("only when the unit's actual-diff budget requires it", "only for a code-changing unit", 1)
        self.assertTrue(verification_budget_errors(code_only))
        native_loop = self.spec.replace("no PM advisor or verifier cycle", "a PM advisor or verifier cycle", 1)
        self.assertTrue(one_correction_errors(native_loop))


class CorrectionCycleGatesTest(unittest.TestCase):
    """Q154 cycle-1 fix: mechanical escalation, operative ledger, and cycle-2 exhaustion."""

    @classmethod
    def setUpClass(cls):
        cls.spec = SPEC_PATH.read_text(encoding="utf-8")
        cls.workflow = WORKFLOW_PATH.read_text(encoding="utf-8")
        cls.overlay = (
            Path(__file__).resolve().parents[1]
            / "global-config/prompts/gentle-orchestrator/overlay.md"
        ).read_text(encoding="utf-8")

    def surfaces(self):
        # Q182 U2: the lean orchestrator overlay has no PM gates; it keeps its own
        # lean cycle terms (tests/test_orchestrator_prompt_source.py).
        return (
            ("pm-handoff spec", self.spec),
            ("WORKFLOW.md", self.workflow),
        )

    def test_escalation_check_is_mechanical_and_uses_existing_guard_semantics(self):
        for name, text in self.surfaces():
            with self.subTest(surface=name):
                self.assertEqual(escalation_errors(text), [])

    def test_fix_cycle_ledger_contract_is_operative(self):
        for name, text in self.surfaces():
            with self.subTest(surface=name):
                self.assertEqual(ledger_errors(text), [])

    def test_cycle_2_authorization_is_distinct_from_post_cycle_2_exhaustion(self):
        needle = (
            "cycle 2 runs only when cycle 1's targeted recheck finds an unresolved defect "
            "or a regression on the same finding IDs"
        )
        for name, text in self.surfaces():
            with self.subTest(surface=name):
                self.assertEqual(exhaustion_errors(text), [])
                self.assertIn(needle, text, "cycle-2 authorization must be stated explicitly")

    def test_envelope_records_the_fix_cycle_ledger_fields(self):
        match = re.search(r"```json\n(.*?)```", self.spec, re.DOTALL)
        assert match is not None, "result envelope must contain a json code fence"
        payload = json.loads(match.group(1))
        self.assertIn("fix_cycles", payload)
        row = payload["fix_cycles"][0]
        for key in (
            "cycle_no",
            "source",
            "finding_ids",
            "files_changed",
            "escalation_check",
            "test_result",
            "recheck_verdict",
        ):
            self.assertIn(key, row)

    def test_mutation_controls_reject_removed_escalation_rule(self):
        needles = (
            "Any hit requires a fresh Gate 1 on the revised plan",
            "TINY_FIX_DENYLIST_PATH_PATTERNS",
            "hasExecutableFileTripwire",
        )
        for name, text in self.surfaces():
            for needle in needles:
                with self.subTest(surface=name, needle=needle):
                    self.assertIn(needle, text, "the escalation needle must be present to mutate")
                    mutated = text.replace(needle, "removed")
                    self.assertNotEqual(mutated, text)
                    self.assertTrue(escalation_errors(mutated), "removing the escalation rule must fail")

    def test_mutation_controls_reject_incomplete_or_per_cycle_ledger(self):
        mutations = (
            ("An empty value is recorded as `none`", "Empty values may be omitted"),
            ("append ONE complete ledger through `host_plan_write`", "append one ledger per cycle through `host_plan_write`"),
            ("committed with Gate 2", "committed before Gate 2"),
        )
        for name, text in self.surfaces():
            for old, new in mutations:
                with self.subTest(surface=name, mutation=old):
                    self.assertIn(old, text, "the ledger needle must be present to mutate")
                    mutated = text.replace(old, new)
                    self.assertNotEqual(mutated, text)
                    self.assertTrue(ledger_errors(mutated), "a broken ledger contract must fail")

    def test_mutation_controls_reject_collapsed_exhaustion_distinction(self):
        mutations = (
            ("counted per unit and never per finding", "counted per finding"),
            (
                "a new finding with new finding IDs after cycle 2 also buys no third cycle",
                "a new finding after cycle 2 buys a third cycle",
            ),
            ("Exhaustion applies only after cycle 2", "A blocker during recheck does not buy another round"),
        )
        for name, text in self.surfaces():
            for old, new in mutations:
                with self.subTest(surface=name, mutation=old):
                    self.assertIn(old, text, "the exhaustion needle must be present to mutate")
                    mutated = text.replace(old, new)
                    self.assertNotEqual(mutated, text)
                    self.assertTrue(exhaustion_errors(mutated), "a collapsed distinction must fail")


class SingleOwningPMSessionTest(unittest.TestCase):
    """Q154 R8: the master hands each change to ONE owning PM session, on all six surfaces."""

    NEEDLES = (
        "never starts a second PM for the same change",
        "owns it from start to finish",
    )
    MIRROR_PAIR = (
        "docs/specs/pm-handoff.md",
        "global-config/skills/pm-handoff/SKILL.md",
    )
    # Q182 U2: lean surfaces dispatch the writer directly and must not carry the
    # owning-PM rule; the PM surfaces keep it until U3 removes the PM seats.
    LEAN_SURFACES = (
        "global-config/prompts/gentle-orchestrator/overlay.md",
        "opencode.json orchestrator prompt",
    )
    # Surfaces that must STATE the successive-briefs rule (the negative control
    # below still scans all nine, including the carrier-only sources).
    REQUIRED_SUCCESSIVE_SURFACES = (
        "docs/specs/pm-handoff.md",
        "global-config/skills/pm-handoff/SKILL.md",
        "pm-odd",
        "pm-systematic",
        "opencode.json",
    )

    @staticmethod
    def surfaces():
        root = Path(__file__).resolve().parents[1]
        config = json.loads((root / "global-config/opencode.json").read_text(encoding="utf-8"))
        return {
            "WORKFLOW.md": WORKFLOW_PATH.read_text(encoding="utf-8"),
            "docs/specs/pm-handoff.md": SPEC_PATH.read_text(encoding="utf-8"),
            "global-config/skills/pm-handoff/SKILL.md": (
                root / "global-config/skills/pm-handoff/SKILL.md"
            ).read_text(encoding="utf-8"),
            "global-config/skills/workflow-odd-secure/SKILL.md": ODD_SKILL_PATH.read_text(encoding="utf-8"),
            "global-config/prompts/gentle-orchestrator/overlay.md": (
                root / "global-config/prompts/gentle-orchestrator/overlay.md"
            ).read_text(encoding="utf-8"),
            "opencode.json orchestrator prompt": config["agent"]["gentle-orchestrator"]["prompt"],
        }

    def ownership_errors(self, surfaces):
        return [
            "missing single-owning-PM term on %s: %s" % (name, term)
            for name, text in surfaces.items()
            for term in self.NEEDLES
            if term not in text
        ]

    def pm_surfaces(self):
        return {name: text for name, text in self.surfaces().items() if name not in self.LEAN_SURFACES}

    def test_rule_is_present_on_every_one_of_the_six_surfaces(self):
        surfaces = self.surfaces()
        self.assertEqual(len(surfaces), 6, "the rule is pinned on exactly six surfaces")
        self.assertEqual(len(self.pm_surfaces()), 6 - len(self.LEAN_SURFACES))
        self.assertEqual(self.ownership_errors(self.pm_surfaces()), [])

    def test_lean_surfaces_do_not_carry_the_owning_pm_rule(self):
        surfaces = self.surfaces()
        for name in self.LEAN_SURFACES:
            with self.subTest(surface=name):
                self.assertEqual(
                    [term for term in self.NEEDLES[:1] if term in surfaces[name]], [],
                    "the lean surface %s must not route through a PM session" % name,
                )
        planted = surfaces[self.LEAN_SURFACES[0]] + "\n" + self.NEEDLES[0]
        self.assertIn(self.NEEDLES[0], planted, "positive control: a planted PM rule is detectable")

    def test_mirror_pair_carries_the_same_owning_pm_section(self):
        for name in self.MIRROR_PAIR:
            with self.subTest(surface=name):
                text = self.surfaces()[name]
                self.assertIn("## Single owning PM session", text)

    def test_mutation_control_removing_the_rule_from_any_single_surface_fails(self):
        surfaces = self.pm_surfaces()
        for name, text in surfaces.items():
            for needle in self.NEEDLES:
                with self.subTest(surface=name, needle=needle):
                    self.assertIn(needle, text, "the needle must be present on %s to mutate it" % name)
                    mutated = dict(surfaces)
                    mutated[name] = text.replace(needle, "")
                    self.assertNotEqual(mutated[name], text, "the mutation must change %s" % name)
                    errors = self.ownership_errors(mutated)
                    self.assertTrue(errors, "removing the rule from %s must fail the check" % name)
                    self.assertTrue(
                        any(error.startswith("missing single-owning-PM term on %s:" % name) for error in errors),
                        "the failure must name the mutated surface %s: %r" % (name, errors),
                    )

    @staticmethod
    def pm_prompts():
        root = Path(__file__).resolve().parents[1]
        config = json.loads((root / "global-config/opencode.json").read_text(encoding="utf-8"))
        return {
            name: config["agent"][name]["prompt"]
            for name in ("pm-odd", "pm-systematic")
        }

    @staticmethod
    def config_text():
        root = Path(__file__).resolve().parents[1]
        return (root / "global-config/opencode.json").read_text(encoding="utf-8")

    def owning_surfaces(self):
        """Every real surface that carries the owning-PM-session rule."""
        surfaces = dict(self.surfaces())
        surfaces.update(self.pm_prompts())
        surfaces["opencode.json"] = self.config_text()
        return surfaces

    def test_no_blanket_one_unit_per_pm_session_claim_survives(self):
        surfaces = self.owning_surfaces()
        self.assertEqual(len(surfaces), 9, "nine real surfaces carry the owning-PM rule")
        for name, text in surfaces.items():
            with self.subTest(surface=name):
                self.assertEqual(blanket_session_claim_errors(text), [])

    def test_successive_briefs_rule_replaces_the_blanket_claim(self):
        surfaces = self.owning_surfaces()
        for name in self.REQUIRED_SUCCESSIVE_SURFACES:
            with self.subTest(surface=name):
                self.assertEqual(successive_briefs_errors(surfaces[name]), [])
        for name in ("docs/specs/pm-handoff.md", "global-config/skills/pm-handoff/SKILL.md"):
            with self.subTest(surface=name, needle="planning is the first brief"):
                self.assertIn("run in the owning PM session as the FIRST of its successive briefs", surfaces[name])
                self.assertIn("own work-unit commit before implementation units begin", surfaces[name])

    def test_blanket_claim_and_deleted_true_claim_mutations_are_detected(self):
        surfaces = self.owning_surfaces()
        for name, text in surfaces.items():
            for phrase in FORBIDDEN_BLANKET_SESSION_CLAIMS:
                with self.subTest(surface=name, mutation=phrase):
                    mutated = text + "\n" + phrase + "\n"
                    self.assertIn(
                        "forbidden blanket PM-session claim: " + phrase,
                        blanket_session_claim_errors(mutated),
                        "injecting %r into %s must be reported" % (phrase, name),
                    )
            with self.subTest(surface=name, mutation="unscoped exactly-one-work-unit"):
                mutated = text + "\nThe coordinator handles exactly one work unit per dispatch.\n"
                self.assertTrue(
                    any("brief-scoped" in error for error in blanket_session_claim_errors(mutated)),
                    "an unscoped exactly-one-work-unit claim in %s must be reported" % name,
                )
        for name in self.REQUIRED_SUCCESSIVE_SURFACES:
            text = surfaces[name]
            for term in SUCCESSIVE_BRIEFS_TERMS:
                with self.subTest(surface=name, mutation="removed " + term):
                    self.assertIn(term, text, "the successive-briefs term must be present in %s" % name)
                    mutated = text.replace(term, "")
                    self.assertNotEqual(mutated, text)
                    self.assertIn(
                        "missing successive-briefs term: " + term,
                        successive_briefs_errors(mutated),
                        "deleting %r from %s must be reported" % (term, name),
                    )
            with self.subTest(surface=name, mutation="deleted true brief claim"):
                self.assertIn(TRUE_BRIEF_CLAIM, text, "the true brief claim must be present in %s" % name)
                mutated = text.replace(TRUE_BRIEF_CLAIM, "a whole feature")
                self.assertTrue(
                    any("brief-scoped" in error for error in successive_briefs_errors(mutated)),
                    "lazily deleting the true brief-scoped claim in %s must be reported" % name,
                )


# --- Q157: Planner continuity, evidence delegation, change-level advice -------

SURFACE_FILES = {
    "WORKFLOW.md": "WORKFLOW.md",
    "docs/specs/pm-handoff.md": "docs/specs/pm-handoff.md",
    "global-config/skills/pm-handoff/SKILL.md": "global-config/skills/pm-handoff/SKILL.md",
    "global-config/skills/workflow-odd-secure/SKILL.md": (
        "global-config/skills/workflow-odd-secure/SKILL.md"
    ),
    "global-config/skills/workflow-systematic/SKILL.md": (
        "global-config/skills/workflow-systematic/SKILL.md"
    ),
}
PROMPT_AGENTS = {
    "planner prompt": "planner",
    "pm-odd prompt": "pm-odd",
    "pm-systematic prompt": "pm-systematic",
}
PLANNER_CONTINUITY_TERMS = (
    "ONE owning Planner session",
    "never starts a second Planner for the change",
)
PLANNER_CONTINUITY_SURFACES = (
    "WORKFLOW.md",
    "docs/specs/pm-handoff.md",
    "global-config/skills/pm-handoff/SKILL.md",
    "global-config/skills/workflow-odd-secure/SKILL.md",
    "planner prompt",
    "pm-odd prompt",
    "pm-systematic prompt",
)
EVIDENCE_DELEGATION_TERMS = (
    "unclear where the facts are or when the relevant sources are many",
    "need not attempt and fail first",
    "inline reads are for known locations that need no many-source gathering",
    "`explore` is orientation only",
)
EVIDENCE_MANY_SOURCE_QUALIFICATION = "even if each source is known individually"
EVIDENCE_MANY_SOURCE_PINS = (
    ("WORKFLOW.md", 1),
    ("docs/specs/pm-handoff.md", 2),
    ("global-config/skills/pm-handoff/SKILL.md", 2),
    ("planner prompt", 1),
)
EXPLORE_FACT_GATHERING_PHRASES = (
    "For your own broad reading use `explore`",
    "use `explore` for fact-gathering",
    "use `explore` to gather the facts",
)
PLANNER_IDENTITY_PINS = (
    ("WORKFLOW.md", "recorded by its Task session identity and `task_id`"),
    ("WORKFLOW.md", "resumes for every successive unit and fix cycle"),
    ("docs/specs/pm-handoff.md", "recorded by its Task session identity and `task_id`"),
    ("docs/specs/pm-handoff.md", "resumes for every successive unit and fix cycle"),
    (
        "global-config/skills/pm-handoff/SKILL.md",
        "recorded by its Task session identity and `task_id`",
    ),
    (
        "global-config/skills/pm-handoff/SKILL.md",
        "resumes for every successive unit and fix cycle",
    ),
    (
        "global-config/skills/workflow-odd-secure/SKILL.md",
        "recorded by its Task session identity and `task_id`",
    ),
    (
        "global-config/skills/workflow-odd-secure/SKILL.md",
        "resumes for every successive unit and fix cycle",
    ),
    ("planner prompt", "resume for every later unit and fix cycle"),
    (
        "pm-odd prompt",
        "you record its `task_id` and resume that same identity for every later unit and fix cycle",
    ),
    (
        "pm-systematic prompt",
        "you record its `task_id` and resume that same identity for every later unit and fix cycle",
    ),
)
EVIDENCE_DELEGATION_SURFACES = (
    "docs/specs/pm-handoff.md",
    "global-config/skills/pm-handoff/SKILL.md",
    "WORKFLOW.md",
    "planner prompt",
)
ALL_CHANGE_PHASE_SURFACES = (
    "WORKFLOW.md",
    "docs/specs/pm-handoff.md",
    "global-config/skills/pm-handoff/SKILL.md",
    "global-config/skills/workflow-odd-secure/SKILL.md",
    "global-config/skills/workflow-systematic/SKILL.md",
    "planner prompt",
    "pm-odd prompt",
    "pm-systematic prompt",
)
EXTENDED_CHANGE_PHASE_SURFACES = (
    "WORKFLOW.md",
    "docs/specs/pm-handoff.md",
    "global-config/skills/pm-handoff/SKILL.md",
    "planner prompt",
)
CHANGE_PHASE_ELEMENTS = (
    (
        "pre phase in the first planning unit",
        "the change's FIRST planning unit hosts the mandatory pre-code advice",
        ALL_CHANGE_PHASE_SURFACES,
    ),
    (
        "post phase in the final implementation unit",
        "the FINAL implementation unit hosts the mandatory post-code check on the cumulative candidate",
        ALL_CHANGE_PHASE_SURFACES,
    ),
    (
        "metadata unit never substitutes",
        "the END/metadata unit never substitutes",
        ALL_CHANGE_PHASE_SURFACES,
    ),
    (
        "intermediate units do not restart phases",
        "intermediate units never restart the phases",
        ALL_CHANGE_PHASE_SURFACES,
    ),
    (
        "no planning waiver",
        "a planning unit of a code or normative-contract change is never waived as documents-only",
        ALL_CHANGE_PHASE_SURFACES,
    ),
    (
        "change boundary",
        "one newly routed owner-requested outcome",
        EXTENDED_CHANGE_PHASE_SURFACES,
    ),
    ("units are substeps", "units are substeps", EXTENDED_CHANGE_PHASE_SURFACES),
    (
        "no intermediate-gate deadlock",
        "rests on the change-level advice record",
        EXTENDED_CHANGE_PHASE_SURFACES,
    ),
    (
        "single-unit composition",
        "hosts both phases in sequence",
        EXTENDED_CHANGE_PHASE_SURFACES,
    ),
    (
        "no code and no normative change",
        "implements no code and no normative contract",
        EXTENDED_CHANGE_PHASE_SURFACES,
    ),
)
PLANNER_PHASE_HOST_CLAUSES = (
    (
        "the change's FIRST planning unit",
        "Before Gate 1 and before implementation the change's FIRST planning unit hosts the "
        "mandatory pre-code advice",
        "pre advice precedes Gate 1",
    ),
    (
        "the FINAL implementation unit",
        "before Gate 2 and before its commit the FINAL implementation unit hosts the mandatory "
        "post-code check on the cumulative candidate",
        "post check precedes Gate 2",
    ),
)
PLANNER_PHASE_HOST_PINS = tuple(
    ("planner prompt", clause, label)
    for _host, clause, label in PLANNER_PHASE_HOST_CLAUSES
)
PHASE_ORDERING_PINS = PLANNER_PHASE_HOST_PINS + (
    ("planner prompt", "BEFORE the work-unit commit", "Gate 2 precedes the commit"),
    ("pm-odd prompt", "before Gate 1", "pre advice precedes Gate 1"),
    ("pm-odd prompt", "before Gate 2", "post check precedes Gate 2"),
    ("pm-odd prompt", "before the commit", "Gate 2 precedes the commit"),
    ("pm-systematic prompt", "before Gate 1", "pre advice precedes Gate 1"),
    ("pm-systematic prompt", "before Gate 2", "post check precedes Gate 2"),
    ("pm-systematic prompt", "before the commit", "Gate 2 precedes the commit"),
    ("WORKFLOW.md", "Before Gate 1 and before implementation", "pre advice precedes Gate 1"),
    ("WORKFLOW.md", "Before Gate 2 and before its commit", "post check precedes Gate 2"),
    ("WORKFLOW.md", "BEFORE the work-unit commit", "Gate 2 precedes the commit"),
    (
        "docs/specs/pm-handoff.md",
        "Before Gate 1 and before implementation",
        "pre advice precedes Gate 1",
    ),
    (
        "docs/specs/pm-handoff.md",
        "Before Gate 2 and before its commit",
        "post check precedes Gate 2",
    ),
    ("docs/specs/pm-handoff.md", "BEFORE the work-unit commit", "Gate 2 precedes the commit"),
    (
        "global-config/skills/pm-handoff/SKILL.md",
        "Before Gate 1 and before implementation",
        "pre advice precedes Gate 1",
    ),
    (
        "global-config/skills/pm-handoff/SKILL.md",
        "Before Gate 2 and before its commit",
        "post check precedes Gate 2",
    ),
    (
        "global-config/skills/pm-handoff/SKILL.md",
        "BEFORE the work-unit commit",
        "Gate 2 precedes the commit",
    ),
    (
        "global-config/skills/workflow-odd-secure/SKILL.md",
        "before its Gate 1 and before implementation",
        "pre advice precedes Gate 1",
    ),
    (
        "global-config/skills/workflow-odd-secure/SKILL.md",
        "before its Gate 2 and commit",
        "post check precedes Gate 2",
    ),
    (
        "global-config/skills/workflow-odd-secure/SKILL.md",
        "occurs before the work-unit commit",
        "Gate 2 precedes the commit",
    ),
    (
        "global-config/skills/workflow-systematic/SKILL.md",
        "hosts the mandatory pre-code advice before its Gate 1",
        "pre advice precedes Gate 1",
    ),
    (
        "global-config/skills/workflow-systematic/SKILL.md",
        "hosts the mandatory post-code check on the cumulative candidate before its Gate 2 and commit",
        "post check precedes Gate 2",
    ),
)
FORBIDDEN_PHASE_CLAIMS = (
    "each fix cycle reruns the change-level advice phases",
    "the metadata unit hosts the post-code check",
)
REMOVED_PLANNER_WORDING = (
    "You are the Planner for exactly one ODD work unit.",
    "`planner-evidence` runs only when facts cannot be established by the Planner's own reads.",
    "`planner-evidence` runs only when the plan needs facts you cannot establish through your own reads, not by default.",
    "Documentation, metadata and comment-only units are exempt.",
)
REMOVED_WORDING_SURFACES = (
    "planner prompt",
    "docs/specs/pm-handoff.md",
    "global-config/skills/pm-handoff/SKILL.md",
)
FORBIDDEN_BLANKET_WAIVERS = (
    "a planning unit of a code change takes no advice",
    "planning units are exempt",
    "every unit takes no pre-code advice",
)
WAIVER_PINS = (
    (
        "planner prompt",
        "Documentation, metadata and comment-only units that stand alone remain exempt",
    ),
    ("planner prompt", "Those zero-advisor cases apply only to a standalone unit"),
    (
        "WORKFLOW.md",
        "none for standalone documentation, metadata, comment-only, tiny or passive units",
    ),
    (
        "WORKFLOW.md",
        "a true simple-docs unit whose change does not implement code takes zero advisor and zero verifier Tasks",
    ),
    (
        "WORKFLOW.md",
        "runs on the FINAL implementation unit over the cumulative candidate before its Gate 2 and commit",
    ),
    (
        "WORKFLOW.md",
        "a planning unit of a code or normative-contract change never takes that exception",
    ),
    (
        "docs/specs/pm-handoff.md",
        "none for standalone documentation, metadata, comment-only, tiny or passive changes",
    ),
    (
        "docs/specs/pm-handoff.md",
        "a planning unit of a code change is never treated as simple docs",
    ),
    (
        "docs/specs/pm-handoff.md",
        "Only a standalone true docs/metadata unit inside the allowlist or a standalone genuinely passive tiny fix owes neither",
    ),
    (
        "docs/specs/pm-handoff.md",
        "takes the applicable pre-code advice even when its own diff is in the allowlist",
    ),
    (
        "docs/specs/pm-handoff.md",
        "never hosts the change-level pre-code or post-code phase",
    ),
    (
        "global-config/skills/pm-handoff/SKILL.md",
        "never hosts the change-level pre-code or post-code phase",
    ),
    (
        "global-config/skills/workflow-odd-secure/SKILL.md",
        "A standalone true docs/metadata unit inside the actual-diff allowlist takes zero advisor and `gentle-ai-verify` Tasks",
    ),
    (
        "global-config/skills/workflow-systematic/SKILL.md",
        "Only a standalone true docs/metadata unit inside the allowlist takes zero advisor and verifier Tasks",
    ),
)
STANDALONE_ZERO_ADVICE_PINS = (
    (
        "WORKFLOW.md",
        "standalone passive tiny fixes and standalone simple-docs changes keep zero advice",
    ),
    ("docs/specs/pm-handoff.md", "Simple docs get zero pre-advice, zero post-advice"),
    (
        "global-config/skills/pm-handoff/SKILL.md",
        "Simple docs get zero pre-advice, zero post-advice",
    ),
    (
        "global-config/skills/workflow-odd-secure/SKILL.md",
        "zero advisor and `gentle-ai-verify` Tasks",
    ),
    (
        "global-config/skills/workflow-systematic/SKILL.md",
        "takes zero advisor and verifier Tasks",
    ),
)


def planner_contract_surfaces():
    """Return the eight real surfaces that carry a Planner contract rule, plus the config."""
    root = Path(__file__).resolve().parents[1]
    surfaces = {
        name: (root / path).read_text(encoding="utf-8")
        for name, path in SURFACE_FILES.items()
    }
    config = json.loads((root / "global-config/opencode.json").read_text(encoding="utf-8"))
    for name, agent in PROMPT_AGENTS.items():
        surfaces[name] = config["agent"][agent]["prompt"]
    return surfaces, config


def continuity_errors(surfaces):
    return [
        "missing single-owning-Planner term on %s: %s" % (name, term)
        for name in PLANNER_CONTINUITY_SURFACES
        for term in PLANNER_CONTINUITY_TERMS
        if term not in surfaces[name]
    ]


def evidence_delegation_errors(surfaces):
    return [
        "missing evidence-delegation term on %s: %s" % (name, term)
        for name in EVIDENCE_DELEGATION_SURFACES
        for term in EVIDENCE_DELEGATION_TERMS
        if term not in surfaces[name]
    ]


def many_source_qualification_errors(surfaces):
    """Pin the many-source qualification and its occurrence count per surface."""
    return [
        "many-source qualification count on %s: expected %d, found %d"
        % (name, expected, surfaces[name].count(EVIDENCE_MANY_SOURCE_QUALIFICATION))
        for name, expected in EVIDENCE_MANY_SOURCE_PINS
        if surfaces[name].count(EVIDENCE_MANY_SOURCE_QUALIFICATION) != expected
    ]


def planner_identity_errors(surfaces):
    return [
        "missing Planner identity clause on %s: %s" % (surface, term)
        for surface, term in PLANNER_IDENTITY_PINS
        if term not in surfaces[surface]
    ]


def phase_ordering_errors(surfaces):
    return [
        "missing phase ordering on %s: %s" % (name, label)
        for name, needle, label in PHASE_ORDERING_PINS
        if needle not in surfaces[name]
    ]


def explore_fact_gathering_errors(surfaces):
    return [
        "forbidden explore fact-gathering on %s: %s" % (name, phrase)
        for name in EVIDENCE_DELEGATION_SURFACES
        for phrase in EXPLORE_FACT_GATHERING_PHRASES
        if phrase in surfaces[name]
    ]


def change_phase_errors(surfaces):
    """Return missing change-level elements plus any injected per-unit phase claim."""
    errors = []
    for element, needle, required in CHANGE_PHASE_ELEMENTS:
        for name in required:
            if needle not in surfaces[name]:
                errors.append(
                    "missing change-level element %r on %s: %s" % (element, name, needle)
                )
    for name in ALL_CHANGE_PHASE_SURFACES:
        for claim in FORBIDDEN_PHASE_CLAIMS:
            if claim in surfaces[name]:
                errors.append("forbidden phase claim on %s: %s" % (name, claim))
    errors.extend(phase_ordering_errors(surfaces))
    return errors


def removed_wording_errors(surfaces):
    return [
        "removed wording returned on %s: %s" % (name, phrase)
        for name in REMOVED_WORDING_SURFACES
        for phrase in REMOVED_PLANNER_WORDING
        if phrase in surfaces[name]
    ]


def blanket_waiver_errors(surfaces, names=ALL_CHANGE_PHASE_SURFACES):
    return [
        "forbidden blanket waiver on %s: %s" % (name, claim)
        for name in names
        for claim in FORBIDDEN_BLANKET_WAIVERS
        if claim in surfaces[name]
    ]


def waiver_pin_errors(surfaces):
    return [
        "missing waiver pin on %s: %s" % (surface, term)
        for surface, term in WAIVER_PINS
        if term not in surfaces[surface]
    ]


def standalone_zero_advice_errors(surfaces):
    return [
        "missing standalone zero-advice pin on %s: %s" % (surface, term)
        for surface, term in STANDALONE_ZERO_ADVICE_PINS
        if term not in surfaces[surface]
    ]


class PlannerContinuityContractTest(unittest.TestCase):
    """Q157: one owning Planner per change, evidence delegation, change-level phases."""

    @classmethod
    def setUpClass(cls):
        cls.surfaces, cls.config = planner_contract_surfaces()

    def test_continuity_rule_is_pinned_on_seven_surfaces(self):
        self.assertEqual(len(PLANNER_CONTINUITY_SURFACES), 7)
        self.assertEqual(continuity_errors(self.surfaces), [])

    def test_overlay_and_orchestrator_prompt_are_out_of_scope(self):
        root = Path(__file__).resolve().parents[1]
        overlay = (
            root / "global-config/prompts/gentle-orchestrator/overlay.md"
        ).read_text(encoding="utf-8")
        orchestrator = self.config["agent"]["gentle-orchestrator"]["prompt"]
        for name, text in (("overlay.md", overlay), ("orchestrator prompt", orchestrator)):
            for term in PLANNER_CONTINUITY_TERMS:
                with self.subTest(surface=name, term=term):
                    self.assertNotIn(term, text)

    def test_evidence_delegation_rule_is_pinned_on_four_surfaces(self):
        self.assertEqual(len(EVIDENCE_DELEGATION_SURFACES), 4)
        self.assertEqual(evidence_delegation_errors(self.surfaces), [])

    def test_many_source_qualification_is_counted_and_mutation_detected(self):
        self.assertEqual(
            {name for name, _ in EVIDENCE_MANY_SOURCE_PINS},
            set(EVIDENCE_DELEGATION_SURFACES),
        )
        self.assertEqual(many_source_qualification_errors(self.surfaces), [])
        for surface, expected in EVIDENCE_MANY_SOURCE_PINS:
            with self.subTest(surface=surface, expected=expected):
                text = self.surfaces[surface]
                self.assertEqual(
                    text.count(EVIDENCE_MANY_SOURCE_QUALIFICATION),
                    expected,
                    "the qualification must occur exactly %d times on %s"
                    % (expected, surface),
                )
                mutated = dict(self.surfaces)
                mutated[surface] = text.replace(EVIDENCE_MANY_SOURCE_QUALIFICATION, "", 1)
                self.assertNotEqual(
                    mutated[surface], text, "the mutation must change the %s text" % surface
                )
                self.assertEqual(
                    many_source_qualification_errors(mutated),
                    [
                        "many-source qualification count on %s: expected %d, found %d"
                        % (surface, expected, expected - 1)
                    ],
                )

    def test_change_level_phases_are_pinned_on_every_required_surface(self):
        self.assertEqual(len(ALL_CHANGE_PHASE_SURFACES), 8)
        self.assertEqual(change_phase_errors(self.surfaces), [])
        self.assertEqual(blanket_waiver_errors(self.surfaces), [])

    def test_continuity_and_evidence_needles_are_preconditioned_and_mutation_detected(self):
        for term in PLANNER_CONTINUITY_TERMS:
            for name in PLANNER_CONTINUITY_SURFACES:
                text = self.surfaces[name]
                with self.subTest(surface=name, term=term):
                    self.assertIn(term, text, "the needle must be present on %s to mutate it" % name)
                    mutated = dict(self.surfaces)
                    mutated[name] = text.replace(term, "")
                    self.assertNotEqual(mutated[name], text)
                    self.assertTrue(
                        any(name in error for error in continuity_errors(mutated)),
                        continuity_errors(mutated),
                    )
        for term in EVIDENCE_DELEGATION_TERMS:
            for name in EVIDENCE_DELEGATION_SURFACES:
                text = self.surfaces[name]
                with self.subTest(surface=name, term=term):
                    self.assertIn(term, text, "the needle must be present on %s to mutate it" % name)
                    mutated = dict(self.surfaces)
                    mutated[name] = text.replace(term, "")
                    self.assertNotEqual(mutated[name], text)
                    self.assertTrue(
                        any(name in error for error in evidence_delegation_errors(mutated)),
                        evidence_delegation_errors(mutated),
                    )

    def test_each_change_level_element_is_preconditioned_and_mutation_detected(self):
        for element, needle, required in CHANGE_PHASE_ELEMENTS:
            for name in required:
                text = self.surfaces[name]
                with self.subTest(element=element, surface=name):
                    self.assertIn(
                        needle, text, "the %r needle must be present on %s" % (element, name)
                    )
                    mutated = dict(self.surfaces)
                    mutated[name] = text.replace(needle, "removed")
                    self.assertNotEqual(mutated[name], text)
                    self.assertTrue(
                        any(
                            element in error and name in error
                            for error in change_phase_errors(mutated)
                        ),
                        change_phase_errors(mutated),
                    )

    def test_injection_controls_reject_fix_cycle_restart_and_metadata_host(self):
        for name in ALL_CHANGE_PHASE_SURFACES:
            for claim in FORBIDDEN_PHASE_CLAIMS:
                with self.subTest(surface=name, claim=claim):
                    mutated = dict(self.surfaces)
                    mutated[name] = self.surfaces[name] + "\n" + claim + ".\n"
                    self.assertIn(
                        "forbidden phase claim on %s: %s" % (name, claim),
                        change_phase_errors(mutated),
                    )

    def test_removed_planner_wording_is_absent_and_injection_is_rejected(self):
        self.assertEqual(removed_wording_errors(self.surfaces), [])
        for name in REMOVED_WORDING_SURFACES:
            for phrase in REMOVED_PLANNER_WORDING:
                with self.subTest(surface=name, phrase=phrase):
                    mutated = dict(self.surfaces)
                    mutated[name] = self.surfaces[name] + "\n" + phrase + "\n"
                    self.assertTrue(
                        any(
                            name in error and phrase in error
                            for error in removed_wording_errors(mutated)
                        ),
                        removed_wording_errors(mutated),
                    )

    def test_each_amended_waiver_sentence_is_single_and_mutation_detected(self):
        for surface, term in WAIVER_PINS:
            with self.subTest(surface=surface, term=term):
                self.assertEqual(
                    self.surfaces[surface].count(term),
                    1,
                    "the waiver pin must occur exactly once on %s: %s" % (surface, term),
                )
        self.assertEqual(waiver_pin_errors(self.surfaces), [])
        for surface, term in WAIVER_PINS:
            with self.subTest(surface=surface, term=term, mutation="removed"):
                mutated = dict(self.surfaces)
                mutated[surface] = self.surfaces[surface].replace(term, "", 1)
                self.assertIn(
                    "missing waiver pin on %s: %s" % (surface, term),
                    waiver_pin_errors(mutated),
                )

    def test_standalone_passive_and_simple_docs_keep_zero_advice(self):
        self.assertEqual(standalone_zero_advice_errors(self.surfaces), [])
        fixture = "\n".join(term for _, term in STANDALONE_ZERO_ADVICE_PINS)
        self.assertEqual(blanket_waiver_errors({"fixture": fixture}, ("fixture",)), [])
        for surface, term in STANDALONE_ZERO_ADVICE_PINS:
            with self.subTest(surface=surface, mutation="removed"):
                mutated = dict(self.surfaces)
                mutated[surface] = self.surfaces[surface].replace(term, "", 1)
                self.assertIn(
                    "missing standalone zero-advice pin on %s: %s" % (surface, term),
                    standalone_zero_advice_errors(mutated),
                )
        for claim in FORBIDDEN_BLANKET_WAIVERS:
            with self.subTest(claim=claim):
                self.assertIn(
                    "forbidden blanket waiver on fixture: " + claim,
                    blanket_waiver_errors({"fixture": fixture + "\n" + claim}, ("fixture",)),
                )

    def test_planner_identity_records_and_resumes_the_same_identity(self):
        self.assertEqual(planner_identity_errors(self.surfaces), [])
        for surface, term in PLANNER_IDENTITY_PINS:
            with self.subTest(surface=surface, term=term):
                text = self.surfaces[surface]
                self.assertIn(term, text, "the identity clause must be present on %s" % surface)
                mutated = dict(self.surfaces)
                mutated[surface] = text.replace(term, "", 1)
                self.assertNotEqual(mutated[surface], text)
                self.assertIn(
                    "missing Planner identity clause on %s: %s" % (surface, term),
                    planner_identity_errors(mutated),
                )

    def test_phase_ordering_clauses_are_preconditioned_and_mutation_detected(self):
        self.assertEqual(phase_ordering_errors(self.surfaces), [])
        for surface, needle, label in PHASE_ORDERING_PINS:
            with self.subTest(surface=surface, needle=needle):
                text = self.surfaces[surface]
                self.assertIn(
                    needle, text, "the phase-ordering needle must be present on %s" % surface
                )
                mutated = dict(self.surfaces)
                mutated[surface] = text.replace(needle, "")
                self.assertNotEqual(mutated[surface], text)
                self.assertIn(
                    "missing phase ordering on %s: %s" % (surface, label),
                    phase_ordering_errors(mutated),
                )

    def test_phase_ordering_is_coupled_to_its_host_clause(self):
        self.assertEqual(phase_ordering_errors(self.surfaces), [])
        prompt = self.surfaces["planner prompt"]
        for host, clause, label in PLANNER_PHASE_HOST_CLAUSES:
            with self.subTest(host=host, label=label):
                self.assertEqual(
                    prompt.count(clause),
                    1,
                    "the coupled clause must occur exactly once on planner prompt: %s" % clause,
                )
                self.assertIn(host, clause)
                mutated_clause = (
                    clause.replace("Before", "After", 1)
                    if clause.startswith("Before")
                    else clause.replace("before", "after", 1)
                )
                self.assertNotEqual(mutated_clause, clause)
                mutated = dict(self.surfaces)
                mutated["planner prompt"] = prompt.replace(clause, mutated_clause, 1)
                self.assertNotEqual(mutated["planner prompt"], prompt)
                self.assertEqual(
                    phase_ordering_errors(mutated),
                    ["missing phase ordering on planner prompt: %s" % label],
                )
                generic = (
                    "before Gate 1"
                    if label == "pre advice precedes Gate 1"
                    else "before Gate 2"
                )
                self.assertIn(
                    generic,
                    mutated["planner prompt"],
                    "an unrelated ordering occurrence must survive the single-clause rewrite",
                )

    def test_explore_is_orientation_only_and_fact_gathering_is_rejected(self):
        self.assertEqual(explore_fact_gathering_errors(self.surfaces), [])
        for name in EVIDENCE_DELEGATION_SURFACES:
            for phrase in EXPLORE_FACT_GATHERING_PHRASES:
                with self.subTest(surface=name, phrase=phrase):
                    mutated = dict(self.surfaces)
                    mutated[name] = self.surfaces[name] + "\n" + phrase + "\n"
                    self.assertIn(
                        "forbidden explore fact-gathering on %s: %s" % (name, phrase),
                        explore_fact_gathering_errors(mutated),
                    )

    def test_mirror_carries_the_planner_section_identically(self):
        heading = "## Single owning Planner session"
        spec = self.surfaces["docs/specs/pm-handoff.md"]
        mirror = self.surfaces["global-config/skills/pm-handoff/SKILL.md"]
        self.assertIn(heading, spec)
        self.assertIn(heading, mirror)
        spec_section = spec.split(heading, 1)[1].split("\n## ", 1)[0]
        mirror_section = mirror.split(heading, 1)[1].split("\n## ", 1)[0]
        self.assertEqual(spec_section, mirror_section)
        stale = mirror.replace(spec_section, spec_section + " stale extra clause", 1)
        self.assertNotEqual(stale.split(heading, 1)[1].split("\n## ", 1)[0], spec_section)


if __name__ == "__main__":
    unittest.main()
