"""Q90-D1 U2: two event-only procedures live in skills, and no rule is lost.

The fixtures hold the four old prompt sections and the old `v3Required` list,
generated from commit 660ffaaf.

Run: python3 -m unittest tests.test_q90_d1_u2_skills
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    from tests.orchestrator_prompt import orchestrator_prompt
    from tests.verifier_source import verifier_text
except ImportError:  # run as a script from tests/
    from orchestrator_prompt import orchestrator_prompt
    from verifier_source import verifier_text

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "global-config" / "skills"
SOURCE = ROOT / "global-config" / "prompts" / "gentle-orchestrator"
CHECKERS = ROOT / "verify" / "checkers"
FIXTURES = ROOT / "tests" / "fixtures"
# Q90-D1 U3c rewrote the host-tool clauses: old v3Required fragment to new fragment.
REWORDED_V3 = {
    'may draft plan documents through the ask-gated `host_plan_write` fixed tool':
        'Draft plan documents only through the ask-gated `host_plan_write`',
    'plan documents only, never code or configuration':
        '`host_plan_write`; never code or configuration.',
    'narrowly defined, pre-registered tests through the allow-gated `host_test_run` fixed tool':
        'When it ships, it runs only narrowly defined, pre-registered tests',
    'never arbitrary caller argv, pipes, redirects, or shell':
        'never arbitrary caller argv, pipes, redirects or shell',
    'a failed or unavailable test run is evidence, never permission to widen authority':
        'A failed or unavailable test run is evidence, never permission to widen authority',
}
REFERENCE = SKILLS / "workflow-odd-secure" / "references" / "odd-and-review.md"
V2_SKILLS_CHECK = CHECKERS / "check-orchestrator-skills-v2.py"

DEFECT = "orchestrator-defect-handoff"
REVIEW = "orchestrator-native-review"
DESCRIPTIONS = {
    DEFECT: "Report a Gentle AI defect after the classification test. Trigger: a Gentle AI invocation "
            "itself failed or refused, before the consent envelope.",
    REVIEW: "Assess a candidate and run the native Gentle AI review. Trigger: before `gentle-ai review assess`, "
            "review START, a lens dispatch, or a native correction.",
}

DEFECT_STUB = """Before you present the handoff envelope, load the skill `orchestrator-defect-handoff` and follow it. Load it again after compaction. Without the loaded skill, do the safe default: perform no GitHub operation and no decline invocation, preserve all consumer state, and STOP.

- Never search, create, comment or label on GitHub without explicit consent and a final privacy scan.
- Never synthesize the decline command, target, token, or consumer continuation from prose.
- Do not turn RDD off or on within this handoff."""

GATE_POINTER = ("Two inputs decide the verification of a delegated writer's work: the RDD state "
                "(`gentle-ai review mode status`) and the native risk tier from `gentle-ai review assess`. "
                "A failed read is `unknown`; a failed assessment is `high`. Neither lowers a tier. Before you "
                "apply them, load the skill `orchestrator-native-review` and follow it. Load it again after "
                "compaction. If it does not load, treat the risk as `high`, do not start the review, stop and "
                "report to Tier 2.")
GATE_CONSENT = ("- On any `CONSENT_*` refusal, stop and report to Tier 2; do not follow the RDD off path. The RDD "
                "off path applies when START or STATUS refuses with a non-`CONSENT_*` reason, when the human "
                "declines this candidate, or when RDD is off for the clone. An unknown outcome is treated as not "
                "closed, never as terminal.")
GATE_KEPT = ("- The parent spot check", "- The writer receives `## Verification`",
             "- Exploration stays a separate delegation")
GATE_TAIL = """- Every writer runs the `## Verification` commands in the foreground and reports `<command>: <observed result>`.
- Run every source-mutating normalizer before functional verification, before the commit and before review START. After START, run only check-only commands and the operations that the provider returns or authorizes, such as the one scoped native correction and the acknowledgement."""

REVIEW_POINTER = ("Before `gentle-ai review assess`, review START, a lens dispatch, or a native correction, load "
                  "the skill `orchestrator-native-review` and follow it. Load it again after compaction. If it "
                  "does not load, do not start or continue the review: treat the candidate as due, preserve its "
                  "state, stop and report to Tier 2.")
REVIEW_TAIL = """- Invoke one foreground Task for each lens input, on the mapped `asi-review-*` lane only, and copy `provider_task.prompt` unchanged. Never set a background flag. Never grant review lanes to implementation workers or isolated reviewers.
- Never bypass a budget guard, and never use a transport substitute or `externalLenses: true`.
- The native provider owns risk, lens selection and the receipt. Never select lenses or author PASS.
- Systematic `ce:review` is advisory when selected. Its helper contract is in `workflow-odd-secure/references/odd-and-review.md`; read it before a helper runs. Launch the three baseline reviewers and the screened reviewers in one independent wave, and validate raw results before you persist them."""

BUDGET_PARAGRAPH = ("The task-type budget decides the `gentle-ai-verify-lean` pass, and the risk tier never removes "
                    "it. \"Structural readback only\" below means that no verifier is necessary in addition to that "
                    "budget.")
ADDITIONAL_VERIFIER = ("An additional "
                       "verifier is on-demand only — the writer reported `partial` or `blocked`, an expensive or "
                       "external check the parent wants run on a cheaper profile, or a parent spot check.")
CE_LAUNCH = ("When selected, launch the three baseline reviewers (correctness, testing, project standards) and any "
             "candidate-specific reviewers selected by screening in the same independent wave; validate raw results "
             "before persisting.")
WORKFLOW_SENTENCE = "The `gentle-ai-verify-lean` pass that the task-type budget owes still applies."

# Old sentences that the spec changes, by their first words. Each has a ledger row.
CHANGED = {
    "#### Native Checking Contract": "S4 removes the heading",
    "A separate verifier stays on-demand only": "S3 rewords the on-demand verifier clause",
    "Native review is separate from the PM post-code budget": "S5 removes the PM bullet",
    "Systematic `ce:review` remains advisory when selected.": "S6 helper contract lives in the reference",
    '**Staged work route**: for an approved stage that waits for apply':
        'Q201: the staged route covers a READY stage, before the owner approval',
    'For committed work it runs at work-unit boundaries;':
        'Q201: the staged review runs on a READY stage, not on an approved one',
    'Use the staged candidate tree and the scheduled-label':
        'Q201: a path consent has no tree comparison; the skill gives the staged calls',
}
CE_BULLET = "- Systematic `ce:review` remains advisory when selected."


def read(path):
    return path.read_text(encoding="utf-8")


def skill_text(name):
    return read(SKILLS / name / "SKILL.md")


def old_sections():
    return read(FIXTURES / "q90-d1-u2-old-sections.md")


def flat(text):
    return " ".join(text.split())


def sentences(text):
    """Sentences of every non-empty line, without list markers."""
    found = []
    for line in text.split("\n"):
        line = re.sub(r"^\s*(-|\d+\.)\s+", "", line.strip())
        found.extend(part for part in re.split(r"(?<=[.!?])\s+", line) if part)
    return found


def kept_sentences():
    """Old sentences that must survive: all but the spec's listed changes."""
    lines = [line for line in old_sections().split("\n") if not line.startswith(CE_BULLET)]
    return [s for s in sentences("\n".join(lines))
            if not any(reason and s.startswith(start) for start, reason in CHANGED.items())]


def destinations():
    return [flat(orchestrator_prompt()), flat(skill_text(DEFECT)), flat(skill_text(REVIEW))]


def lost(required, texts):
    return [s for s in required if not any(flat(s) in text for text in texts)]


def section(text, heading):
    lines = text.split("\n")
    start = lines.index(heading)
    end = start + 1
    while end < len(lines) and not re.match(r"^#{1,6} ", lines[end]):
        end += 1
    return "\n".join(lines[start:end]).rstrip("\n")


class SkillFiles(unittest.TestCase):
    def test_frontmatter(self):
        for name, description in DESCRIPTIONS.items():
            with self.subTest(name):
                lines = skill_text(name).split("\n")
                self.assertEqual(lines[0], "---")
                frontmatter = lines[1:lines.index("---", 1)]
                self.assertEqual(frontmatter[0], "name: %s" % name)
                self.assertEqual(frontmatter[1], 'description: "%s"' % description)
                for field in ("license: Apache-2.0", "metadata:", '  version: "1.0"'):
                    self.assertIn(field, frontmatter)

    def test_defect_skill_holds_the_complete_bullet_list_verbatim(self):
        old = section(old_sections().replace("\n\n####", "\n####"),
                      "#### Gentle AI Provider Defect Handoff (MANDATORY)")
        bullets = old[old.index("- Ask the user first"):].rstrip()
        self.assertIn("Resume after an installed published fix", bullets)
        self.assertIn(bullets, skill_text(DEFECT))

    def test_review_skill_sections_and_the_additional_verifier_wording(self):
        text = skill_text(REVIEW)
        order = [text.index(h) for h in ("## Verification gate detail", "## Checking contract", "## Routes and transport")]
        self.assertEqual(order, sorted(order))
        self.assertIn(ADDITIONAL_VERIFIER, text)
        self.assertIn("\n\n%s\n\n- **RDD on**" % BUDGET_PARAGRAPH, text)
        self.assertNotIn("pass of the Advisory Lifecycle still applies", text)
        self.assertNotIn("A separate verifier stays on-demand only", text)
        self.assertIn("A separate verifier stays on-demand only", old_sections())  # positive control

    def test_review_skill_gives_each_staged_start_argument(self):
        # Q201: the broker refuses a staged START without `agent`.
        text = (SKILLS / REVIEW / "SKILL.md").read_text(encoding="utf-8")
        route = next(line for line in text.splitlines() if line.startswith("- **Staged work route**"))
        for argument in ("`chainID`", "`stage`", "`baseRef`", "`committedOnly: true`", '`agent: "opencode"`',
                         "`lenses`", "`lensesReason`", "Omit `target`"):
            self.assertIn(argument, route)

    def test_the_helper_contract_is_not_copied_a_third_time(self):
        needle = "ce-review-validator: internal error in"
        self.assertIn(needle, old_sections())  # positive control
        self.assertIn(needle, read(REFERENCE))
        for text in destinations():
            self.assertNotIn(needle, text)

    def test_the_reference_carries_the_launch_clause(self):
        self.assertIn(CE_LAUNCH, old_sections())  # positive control
        self.assertIn(CE_LAUNCH, read(REFERENCE))


class PromptStubs(unittest.TestCase):
    def test_defect_section_keeps_three_paragraphs_then_the_stub(self):
        heading = "#### Gentle AI Provider Defect Handoff (MANDATORY)"
        old = section(old_sections().replace("\n\n####", "\n####"), heading)
        intro = old[:old.index("- Ask the user first")]
        self.assertEqual(len([p for p in intro.split("\n\n") if p.strip()]), 4)  # heading and three paragraphs
        self.assertEqual(section(orchestrator_prompt(), heading), intro + DEFECT_STUB)

    def test_gate_is_the_complete_spec_text(self):
        heading = "#### Delegated Verification Gate (MANDATORY)"
        old = old_sections().split("\n")
        kept = [next(line for line in old if line.startswith(start)) for start in GATE_KEPT]
        expected = "\n".join([heading, "", GATE_POINTER, "", GATE_CONSENT, *kept, GATE_TAIL])
        self.assertEqual(section(orchestrator_prompt(), heading), expected)

    def test_review_boundary_is_the_complete_spec_text(self):
        heading = "#### Secure Native Review Boundary (MANDATORY)"
        old = old_sections().split("\n")
        opening = next(line for line in old if line.startswith("Native gentle-ai review is a separate"))
        failed = next(line for line in old if line.startswith("- A failed or unavailable assessment never lowers risk"))
        opening = opening.replace("for an approved stage that waits for apply it runs on the exact staged tree before apply",
                                  "for a READY stage it runs on the exact staged tree before apply and owner approval")
        expected = "\n".join([heading, "", opening, "", REVIEW_POINTER, "", failed, REVIEW_TAIL])
        self.assertEqual(section(orchestrator_prompt(), heading), expected)

    def test_all_three_stubs_have_a_reload_sentence_and_a_safe_default(self):
        stubs = {
            "#### Gentle AI Provider Defect Handoff (MANDATORY)":
                "Without the loaded skill, do the safe default: perform no GitHub operation and no decline "
                "invocation, preserve all consumer state, and STOP.",
            "#### Delegated Verification Gate (MANDATORY)":
                "If it does not load, treat the risk as `high`, do not start the review, stop and report to Tier 2.",
            "#### Secure Native Review Boundary (MANDATORY)":
                "If it does not load, do not start or continue the review: treat the candidate as due, preserve "
                "its state, stop and report to Tier 2.",
        }
        for heading, safe_default in stubs.items():
            with self.subTest(heading):
                body = section(orchestrator_prompt(), heading)
                self.assertIn("load the skill `orchestrator-", body)
                self.assertIn("Load it again after compaction.", body)
                self.assertIn(safe_default, body)

    def test_each_consent_rule_stays_in_the_prompt(self):
        rules = [s for s in sentences(old_sections()) if "CONSENT_" in s]
        self.assertTrue(rules)  # positive control
        prompt = flat(orchestrator_prompt())
        for rule in rules:
            if rule.startswith("When the human declines"):
                continue  # the spec rewrites this sentence as GATE_CONSENT
            with self.subTest(rule=rule):
                self.assertIn(flat(rule), prompt)
        self.assertIn(flat(GATE_CONSENT[2:]), prompt)

    def test_removed_heading_and_pm_bullet_are_absent(self):
        for needle in ("#### Native Checking Contract", "PM post-code budget"):
            with self.subTest(needle):
                self.assertIn(needle, old_sections())  # positive control
                for text in destinations():
                    self.assertNotIn(needle, text)
        self.assertIn("Native review is a separate authority: one scoped native correction plus a targeted native "
                      "validator, then closure", orchestrator_prompt())


class NoSentenceLost(unittest.TestCase):
    def test_every_old_sentence_is_in_the_prompt_or_a_skill(self):
        required = kept_sentences()
        # The spec rewrites the CONSENT sentence in the prompt; the old one moves to the skill.
        required = [s for s in required if not s.startswith("When the human declines")]
        self.assertGreater(len(required), 60)
        self.assertEqual(lost(required, destinations()), [])
        self.assertIn("When the human declines the consent envelope", skill_text(REVIEW))

    def test_positive_control_a_planted_loss_is_detected(self):
        planted = "This sentence is in no destination."
        self.assertEqual(lost(kept_sentences()[:3] + [planted], destinations()), [planted])


class WorkflowText(unittest.TestCase):
    def test_passive_bullet_keeps_the_lean_pass(self):
        line = next(line for line in read(ROOT / "WORKFLOW.md").split("\n")
                    if "`passive` may finish with writer evidence plus structural readback" in line)
        self.assertTrue(line.endswith("appropriate to the route. " + WORKFLOW_SENTENCE), line)


class Ledger(unittest.TestCase):
    def test_u2_rows_are_classified_and_name_a_destination(self):
        rows = [[c.strip() for c in line.strip("|").split("|")]
                for line in read(SOURCE / "normative-ledger.md").split("\n") if line.startswith("| U2-")]
        self.assertGreaterEqual(len(rows), 10)
        for cells in rows:
            self.assertEqual(len(cells), 5, cells)
            self.assertIn(cells[3], ("kept", "moved", "split", "removed-by-design"), cells)
            self.assertTrue(cells[4], cells)


class RuntimeAgentsSkillCheck(unittest.TestCase):
    """orchestratorSkillFailures from check-runtime-agents.cjs."""

    @classmethod
    def setUpClass(cls):
        cls.runtime = shutil.which("node") or shutil.which("bun")
        if cls.runtime is None:
            raise unittest.SkipTest("no JavaScript runtime found (node or bun)")
        cls.source = read(CHECKERS / "check-runtime-agents.cjs")

    def run_js(self, script):
        result = subprocess.run([self.runtime, "-e", script], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def block(self):
        start = self.source.index("const ORCHESTRATOR_SKILL_REQUIRED=")
        end = self.source.index("\n}\n", self.source.index("function orchestratorSkillFailures")) + 3
        return 'const fs=require("fs"),path=require("path")\n' + self.source[start:end]

    def required(self):
        return self.run_js(self.block() + "console.log(JSON.stringify(ORCHESTRATOR_SKILL_REQUIRED))")

    def failures(self, root):
        return self.run_js(self.block() + "console.log(JSON.stringify(orchestratorSkillFailures(%s)))" % json.dumps(str(root)))

    def v3_required(self):
        start = self.source.index("[", self.source.index("const v3Required=["))
        literal = self.source[start:self.source.index("\n  ]\n", start) + 4]
        return self.run_js("console.log(JSON.stringify(%s))" % literal)

    def test_source_skills_pass(self):
        self.assertEqual(self.failures(SKILLS), [])

    def test_missing_empty_and_fragment_loss_fail(self):
        cases = (
            (REVIEW, None, "ORCHESTRATOR_SKILL_MISSING"),
            (DEFECT, None, "ORCHESTRATOR_SKILL_MISSING"),
            (REVIEW, "\n", "ORCHESTRATOR_SKILL_EMPTY"),
            (DEFECT, "", "ORCHESTRATOR_SKILL_EMPTY"),
            (REVIEW, skill_text(REVIEW).replace("candidate.consumed", "gone"), "ORCHESTRATOR_SKILL_CONTRACT_MISSING"),
        )
        for name, content, code in cases:
            with self.subTest(name=name, code=code), tempfile.TemporaryDirectory() as tmp:
                shutil.copytree(SKILLS, Path(tmp), dirs_exist_ok=True)
                target = Path(tmp) / name / "SKILL.md"
                target.unlink() if content is None else target.write_text(content, encoding="utf-8")
                got = self.failures(tmp)
                self.assertEqual([f.split(":")[0] for f in got], [code], got)

    def test_no_fragment_is_dropped_and_each_is_where_the_list_says(self):
        old = json.loads(read(FIXTURES / "q90-d1-u2-old-v3-required.json"))
        self.assertLessEqual(set(REWORDED_V3), set(old))
        old = [REWORDED_V3.get(fragment, fragment) for fragment in old]
        kept, moved = self.v3_required(), self.required()
        self.assertEqual(sorted(kept + [f for fragments in moved.values() for f in fragments]), sorted(old))
        prompt = orchestrator_prompt()
        self.assertEqual([f for f in kept if f not in prompt], [])
        self.assertEqual([f for f in moved[REVIEW] if f in prompt], [])
        self.assertTrue(moved[REVIEW])

    def test_the_checker_calls_the_function_on_the_source_skills(self):
        self.assertIn('orchestratorSkillFailures(path.join(workspaceRoot,"global-config/skills"))) fail(failure)',
                      self.source)


class V2SkillsCheck(unittest.TestCase):
    def run_check(self, mutate=None, prompt=None):
        with tempfile.TemporaryDirectory() as tmp:
            live = Path(tmp) / "live"
            for name in (DEFECT, REVIEW):
                shutil.copytree(SKILLS / name, live / name)
            if mutate:
                mutate(live / REVIEW / "SKILL.md")
            prompt_path = SOURCE / "assembled.md"
            if prompt is not None:
                prompt_path = Path(tmp) / "prompt.md"
                prompt_path.write_text(prompt, encoding="utf-8")
            return subprocess.run([sys.executable, str(V2_SKILLS_CHECK), str(prompt_path), str(SKILLS), str(live)],
                                  capture_output=True, text=True, timeout=30)

    def test_equal_live_skills_pass_and_both_are_named(self):
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for name in (DEFECT, REVIEW):
            self.assertIn(name, result.stdout)

    def test_missing_empty_and_different_live_skill_fail(self):
        for label, mutate, code in (
            ("missing", lambda p: p.unlink(), "ORCHESTRATOR_SKILL_V2_MISSING"),
            ("empty", lambda p: p.write_text("\n"), "ORCHESTRATOR_SKILL_V2_EMPTY"),
            ("different", lambda p: p.write_text(p.read_text() + "x\n"), "ORCHESTRATOR_SKILL_V2_DRIFT"),
        ):
            with self.subTest(label):
                result = self.run_check(mutate)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(code, result.stderr)

    def test_a_named_skill_without_source_fails(self):
        result = self.run_check(prompt="load the skill `no-such-skill` now\n")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("ORCHESTRATOR_SKILL_V2_MISSING", result.stderr)

    def test_a_prompt_that_names_no_skill_is_not_a_vacuous_pass(self):
        result = self.run_check(prompt="nothing to load\n")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("ORCHESTRATOR_SKILL_V2_NONE_NAMED", result.stderr)

    def test_section_9_calls_the_check_in_the_v2_branch(self):
        text = read(ROOT / "verify" / "59-section-8-9-config-runtime.sh")
        branch = text[text.index('RUNTIME_CHECK_CONFIG="$RUNTIME_CONFIG_FILE"'):text.index("SECTION_9_RUNTIME_AGENT_CHECKER_NOT_RUN")]
        self.assertIn('check-orchestrator-skills-v2.py" "$WORKSPACE/global-config/prompts/gentle-orchestrator/assembled.md"', branch)
        self.assertIn('"$ROUTER_SKILLS_SOURCE" "$SKILLS_DIR"', branch)
        self.assertIn('fail "ORCHESTRATOR_SKILLS_V2_CHECK_FAILED"', branch)


class RecipeAnchors(unittest.TestCase):
    def test_each_skill_has_an_anchor_row_and_tokens(self):
        verifier = verifier_text()
        for name in (DEFECT, REVIEW):
            with self.subTest(name):
                anchor = "workflow.%s" % name
                path = "$ROUTER_SKILLS_SOURCE/%s/SKILL.md" % name
                self.assertIn('  "%s"\n' % path, verifier)
                self.assertGreaterEqual(verifier.count('"%s~%s~' % (anchor, path)), 3)
                text = skill_text(name)
                for marker in ("begin", "end"):
                    self.assertEqual(text.split("\n").count("<!-- workflow:anchor %s:%s -->" % (anchor, marker)), 1)


if __name__ == "__main__":
    unittest.main()
