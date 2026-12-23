"""Contract validator for the Q108 W1 daily-review-consent rules.

Four independent consumers carry the deployed consent contract: the generated
gentle-orchestrator prompt that global-config/opencode.json includes and the three role
contracts tier-1, tier-2 and tier-5. The retired pm-odd and pm-systematic agents
do not exist on this lean base, so no PM prompt is a consumer.

validate(contents) is pure: it raises ValidationError for a missing or empty
consumer and returns Failure(consumer, rule_id, detail) tuples for require and
forbid rules. Mutation controls, a cross-contamination probe, an active-spec
extraction and a config scope digest prove the rules are present, scoped and
non-vacuous. Standard library only; no test creates or modifies a file.

Threat model: an agent that starts a native review or acts without valid owner
consent, and loss of existing main rules in the port, are in scope. Hostile local
users and enterprise multi-tenant threats are out of scope.
"""

import copy
import hashlib
import json
import unittest
from collections import namedtuple
from pathlib import Path
try:
    from tests.orchestrator_prompt import load_resolved_config
except ImportError:  # run as a script from tests/
    from orchestrator_prompt import load_resolved_config

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "global-config" / "opencode.json"
SPEC = ROOT / "docs" / "specs" / "multi-tier-orchestration.md"
ROLE_FILES = {
    "tier-1": ROOT / "roles" / "tier-1.md",
    "tier-2": ROOT / "roles" / "tier-2.md",
    "tier-5": ROOT / "roles" / "tier-5.md",
}
CONSUMERS = ("gentle-orchestrator", "tier-1", "tier-2", "tier-5")

Failure = namedtuple("Failure", "consumer rule_id detail")
Rule = namedtuple("Rule", "rule_id consumer kind needle")

# Require needles are verbatim from the current deployed prompt and role files.
# Forbid needles are prohibited rewrites that must be absent from their consumer.
RULES = (
    Rule("orca-preapproval", "gentle-orchestrator", "require", "pre-approval"),
    Rule("orca-exact-candidate", "gentle-orchestrator", "require", "exact staged candidate"),
    Rule("orca-no-wait", "gentle-orchestrator", "require", "without waiting for the owner"),
    Rule("orca-consent-code", "gentle-orchestrator", "require", "`CONSENT_*`"),
    Rule("orca-stop-tier2", "gentle-orchestrator", "require", "stop and report to Tier 2"),
    Rule("orca-answer-grant-record", "gentle-orchestrator", "require", "answer, grant or record consent"),
    Rule("orca-consent-list", "gentle-orchestrator", "require", "`consent-list` is owner-only"),
    Rule("orca-owner-signoff", "gentle-orchestrator", "require", "Final sign-off, host apply and commit require owner input"),
    Rule("orca-no-cover", "gentle-orchestrator", "require", "a consent envelope or prompt without a covering pre-approval"),
    Rule("orca-acknowledge-it", "gentle-orchestrator", "require", "acknowledge it"),
    Rule("orca-ack-not-provider", "gentle-orchestrator", "require", "consent acknowledgement is not the provider's"),
    Rule("orca-approved-review-ack", "gentle-orchestrator", "require", "approved-review acknowledgement"),
    Rule("orca-tree-binding", "gentle-orchestrator", "require", "For an exact-tree consent only, compare the staged candidate tree object ID"),
    Rule("orca-path-consent", "gentle-orchestrator", "require", "--paths '<globs>' --max-reviews N"),
    Rule("orca-consent-first", "gentle-orchestrator", "require", "owner's consent before the chain is made"),
    Rule("orca-staged-start", "gentle-orchestrator", "require", "`host_review_start` with `chainID` and `stage`"),
    Rule("orca-input-json", "gentle-orchestrator", "require", "`inputJson`"),
    Rule("orca-order", "gentle-orchestrator", "require", "Codex review, acknowledgement, owner approval, owner apply"),
    Rule("orca-rework", "gentle-orchestrator", "require", "call `host_stage_rework` with a note"),
    Rule("orca-codex-evidence", "gentle-orchestrator", "require", "`codex_review_test_evidence_missing`"),
    Rule("orca-no-approved-stage", "gentle-orchestrator", "forbid", "an approved stage that waits for apply"),
    Rule("orca-no-answer-prompt", "gentle-orchestrator", "forbid", "answer the consent prompt"),
    Rule("orca-no-ack-envelope", "gentle-orchestrator", "forbid", "acknowledge the consent envelope"),
    Rule("orca-no-wait-grant", "gentle-orchestrator", "forbid", "wait for the owner to grant consent"),
    Rule("orca-rewrite-agent-grants", "gentle-orchestrator", "forbid", "the orchestrator grants review consent"),
    Rule("t1-consent-record", "tier-1", "require", "sandboxctl consent-record"),
    Rule("t1-label-list", "tier-1", "require", "<label,label,...>"),
    Rule("t1-explicit-n", "tier-1", "require", "explicit N per label"),
    Rule("t1-local-day", "tier-1", "require", "broker local day"),
    Rule("t1-no-carry", "tier-1", "require", "does not carry forward"),
    Rule("t1-agents-never", "tier-1", "require", "agents never execute, sign or record"),
    Rule("t1-present-not-consent", "tier-1", "require", "Presenting the day plan is not consent"),
    Rule("t1-owner-only", "tier-1", "require", "owner runs, signs or records"),
    Rule("t1-tree-binding", "tier-1", "require", "Each label binds one exact candidate tree"),
    Rule("t1-tree-id", "tier-1", "require", "<queue-label>:<candidate-tree-object-id>"),
    Rule("t1-correction-new-tree", "tier-1", "require", "A correction changes the tree"),
    Rule("t1-path-consent", "tier-1", "require", "--paths '<globs>' --max-reviews N"),
    Rule("t1-consent-first", "tier-1", "require", "before the chain is made"),
    Rule("t1-no-repo-wide", "tier-1", "forbid", "repository-wide consent"),
    Rule("t1-rewrite-agent-signs", "tier-1", "forbid", "the agent may run, sign or record consent"),
    Rule("t2-exact-label", "tier-2", "require", "exact scheduled label"),
    Rule("t2-broker-tree-check", "tier-2", "require", "`CONSENT_CANDIDATE_TREE_MISMATCH`"),
    Rule("t2-bare-chain-label", "tier-2", "require", "give `chainCreate` only the part before the colon"),
    Rule("t2-record-per-tree", "tier-2", "require", "one full label for each candidate tree"),
    Rule("t2-path-consent", "tier-2", "require", "--paths '<globs>' --max-reviews N"),
    Rule("t2-consent-first", "tier-2", "require", "before the chain is made"),
    Rule("t2-codex-evidence", "tier-2", "require", "`codex_review_test_evidence_missing`"),
    Rule("t2-no-shared-budget", "tier-2", "forbid", "shares its budget"),
    Rule("t2-labels-mistakes", "tier-2", "require", "Labels limit mistakes, not rogue"),
    Rule("t2-chaincreate", "tier-2", "require", "`chainCreate` is agent-authored"),
    Rule("t2-no-consent", "tier-2", "require", "never supplies consent"),
    Rule("t2-owner-may", "tier-2", "require", "only the owner may make"),
    Rule("t2-label-not-proof", "tier-2", "require", "A label match does not prove the candidate"),
    Rule("t2-tree-binding", "tier-2", "require", "For an exact-tree consent only, Tier 5 compares"),
    Rule("t2-no-brief", "tier-2", "forbid", "a brief carries consent"),
    Rule("t2-rewrite-tier2-grants", "tier-2", "forbid", "Tier 2 grants consent"),
    Rule("t5-assess", "tier-5", "require", "gentle-ai review assess"),
    Rule("t5-preapproval", "tier-5", "require", "recorded owner pre-approval"),
    Rule("t5-no-wait", "tier-5", "require", "without waiting for the owner"),
    Rule("t5-consent-code", "tier-5", "require", "`CONSENT_*`"),
    Rule("t5-stop-tier2", "tier-5", "require", "stop and report to Tier 2"),
    Rule("t5-answer-grant-record", "tier-5", "require", "answer, grant or record consent"),
    Rule("t5-consent-list", "tier-5", "require", "`consent-list` is owner-only"),
    Rule("t5-owner-input", "tier-5", "require", "host apply and commit require owner input"),
    Rule("t5-tree-binding", "tier-5", "require", "For an exact-tree consent only, compare the staged candidate tree object ID"),
    Rule("t5-consent-first", "tier-5", "require", "before the chain is made"),
    Rule("t5-path-check", "tier-5", "require", "the broker checks the paths"),
    Rule("t5-order", "tier-5", "require", "Codex review, acknowledgement, owner approval, owner apply"),
    Rule("t5-rework", "tier-5", "require", "`host_stage_rework`"),
    Rule("t5-codex-evidence", "tier-5", "require", "`codex_review_test_evidence_missing`"),
    Rule("t5-no-approved-stage", "tier-5", "forbid", "an approved stage that waits for apply"),
    Rule("t5-no-never-start", "tier-5", "forbid", "Never start a native review"),
    Rule("t5-rewrite-tier5-grants", "tier-5", "forbid", "Tier 5 may grant or acknowledge consent"),
)

SCOPE_DIGEST = "493119551aa7fc579d62a84067db52e58aef391a57ac98e368d00466dd21d935"
ACTIVE_OLD_PHRASES = (
    "with the owner present to grant consent",
    "Never start a native review",
    "needs the owner's per-candidate consent",
)
STEP9_WARNING = (
    '   "Consent is the owner\'s. If a consent envelope or prompt appears and no owner pre-approval covers this\n'
    '   candidate, stop and report it; never answer it, acknowledge it or treat this brief as consent."'
)


class ValidationError(ValueError):
    """Raised when the consumer mapping is structurally invalid."""


def _load_config():
    return load_resolved_config(CONFIG)


def _real_contents():
    return {
        "gentle-orchestrator": _load_config()["agent"]["gentle-orchestrator"]["prompt"],
        "tier-1": ROLE_FILES["tier-1"].read_text(encoding="utf-8"),
        "tier-2": ROLE_FILES["tier-2"].read_text(encoding="utf-8"),
        "tier-5": ROLE_FILES["tier-5"].read_text(encoding="utf-8"),
    }


def validate(contents):
    """Return Failure tuples; raise ValidationError for a missing/empty consumer."""
    if set(contents) != set(CONSUMERS):
        raise ValidationError("consumers must be exactly %s" % (CONSUMERS,))
    for name in CONSUMERS:
        text = contents[name]
        if not isinstance(text, str) or not text.strip():
            raise ValidationError("empty or non-text consumer: %s" % name)
    failures = []
    for rule in RULES:
        present = rule.needle in contents[rule.consumer]
        if rule.kind == "require" and not present:
            failures.append(Failure(rule.consumer, rule.rule_id, "missing: " + rule.needle))
        elif rule.kind == "forbid" and present:
            failures.append(Failure(rule.consumer, rule.rule_id, "present: " + rule.needle))
    return failures


def _rule(rule_id):
    return next(rule for rule in RULES if rule.rule_id == rule_id)


def _scope_digest(tree):
    """sha256 of the parsed config with only the orchestrator prompt removed."""
    copied = copy.deepcopy(tree)
    copied["agent"]["gentle-orchestrator"].pop("prompt", None)
    payload = json.dumps(copied, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _active_sections(text):
    """Extract the active Tier-5 row, lifecycle phase 6 and the historical D37 row."""
    row_start = text.index("| 5 | OpenCode gentle orchestrator")
    phase_start = text.index("6. **Review and owner sign-off.**")
    d37_start = text.index("| D37 |")
    return {
        "tier5_row": text[row_start:text.index("\n", row_start)],
        "phase6": text[phase_start:text.index("7. **Apply to the host.**", phase_start)],
        "d37": text[d37_start:text.index("\n", d37_start)],
    }


class ContractValidationTests(unittest.TestCase):
    def test_real_consumers_pass_cleanly(self):
        self.assertEqual(validate(_real_contents()), [])

    def test_missing_and_empty_consumers_raise(self):
        clean = _real_contents()
        with self.assertRaises(ValidationError):
            validate({})
        with self.assertRaises(ValidationError):
            validate({key: value for key, value in clean.items() if key != "tier-2"})
        for bad in ("   \n", None, 42):
            empty = dict(clean)
            empty["tier-1"] = bad
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                validate(empty)

    def test_every_rule_is_non_vacuous_and_scoped(self):
        for rule in RULES:
            with self.subTest(rule=rule.rule_id):
                contents = _real_contents()
                if rule.kind == "require":
                    self.assertIn(rule.needle, contents[rule.consumer])
                    contents[rule.consumer] = contents[rule.consumer].replace(rule.needle, "")
                    expected = Failure(rule.consumer, rule.rule_id, "missing: " + rule.needle)
                else:
                    self.assertNotIn(rule.needle, contents[rule.consumer])
                    contents[rule.consumer] += "\n" + rule.needle
                    expected = Failure(rule.consumer, rule.rule_id, "present: " + rule.needle)
                failures = validate(contents)
                self.assertIn(expected, failures)
                self.assertEqual({item.consumer for item in failures}, {rule.consumer})

    def test_per_consumer_mutation_controls_are_scoped(self):
        mutations = {
            "gentle-orchestrator": ("orca-exact-candidate", "orca-no-answer-prompt"),
            "tier-1": ("t1-consent-record", "t1-no-repo-wide"),
            "tier-2": ("t2-exact-label", "t2-no-brief"),
            "tier-5": ("t5-assess", "t5-no-never-start"),
        }
        for consumer, (require_id, forbid_id) in mutations.items():
            with self.subTest(consumer=consumer):
                contents = _real_contents()
                req, forb = _rule(require_id), _rule(forbid_id)
                contents[consumer] = contents[consumer].replace(req.needle, "")
                contents[consumer] += "\n" + forb.needle
                expected = {
                    Failure(consumer, req.rule_id, "missing: " + req.needle),
                    Failure(consumer, forb.rule_id, "present: " + forb.needle),
                }
                failures = validate(contents)
                self.assertEqual(set(failures), expected)
                self.assertEqual({item.consumer for item in failures}, {consumer})

    def test_agent_performed_owner_boundary_rewrites_are_rejected(self):
        rewrites = {
            "gentle-orchestrator": "orca-rewrite-agent-grants",
            "tier-1": "t1-rewrite-agent-signs",
            "tier-2": "t2-rewrite-tier2-grants",
            "tier-5": "t5-rewrite-tier5-grants",
        }
        for consumer, rule_id in rewrites.items():
            with self.subTest(consumer=consumer):
                rule = _rule(rule_id)
                self.assertNotIn(rule.needle, _real_contents()[consumer])
                contents = _real_contents()
                contents[consumer] += "\n" + rule.needle
                self.assertEqual(
                    validate(contents),
                    [Failure(consumer, rule_id, "present: " + rule.needle)],
                )

    def test_cross_contamination_does_not_satisfy_another_consumer(self):
        rule = _rule("t1-consent-record")
        contents = _real_contents()
        contents["tier-1"] = contents["tier-1"].replace(rule.needle, "")
        contents["tier-5"] += "\n" + rule.needle
        failures = validate(contents)
        self.assertIn(Failure("tier-1", rule.rule_id, "missing: " + rule.needle), failures)
        self.assertNotIn("tier-5", {item.consumer for item in failures})

    def test_consumers_are_independent_and_non_empty(self):
        contents = _real_contents()
        self.assertEqual(set(contents), set(CONSUMERS))
        for name, text in contents.items():
            with self.subTest(consumer=name):
                self.assertTrue(text.strip())
        self.assertNotEqual(contents["tier-1"], contents["tier-2"])
        self.assertNotIn("sandboxctl consent-record", contents["tier-5"])
        self.assertNotIn("gentle-ai review assess", contents["tier-1"])

    def test_json_round_trip_mutation_postconditions(self):
        original = _load_config()
        mutated = copy.deepcopy(original)
        self.assertTrue(mutated["agent"]["gentle-orchestrator"].pop("prompt"))
        round_trip = json.loads(json.dumps(mutated, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
        self.assertNotIn("prompt", round_trip["agent"]["gentle-orchestrator"])
        self.assertIn("prompt", original["agent"]["gentle-orchestrator"])
        self.assertEqual(round_trip["agent"]["explore"], original["agent"]["explore"])
        self.assertEqual(_scope_digest(original), _scope_digest(round_trip))

    def test_tier2_step9_warning_is_byte_exact(self):
        text = ROLE_FILES["tier-2"].read_text(encoding="utf-8")
        self.assertEqual(text.count(STEP9_WARNING), 1)
        changed = text.replace(STEP9_WARNING, STEP9_WARNING.replace("never answer it", "answer it"), 1)
        self.assertEqual(changed.count(STEP9_WARNING), 0)


class ActiveSpecTests(unittest.TestCase):
    def test_active_sections_use_the_new_owner_boundary_wording(self):
        sections = _active_sections(SPEC.read_text(encoding="utf-8"))
        for needle in ("recorded start-of-day pre-approval", "never self-granting consent"):
            self.assertIn(needle, sections["tier5_row"])
        self.assertIn("start-of-day pre-approved consent", sections["phase6"])
        for old in ACTIVE_OLD_PHRASES:
            with self.subTest(old=old):
                self.assertNotIn(old, sections["tier5_row"])
                self.assertNotIn(old, sections["phase6"])

    def test_historical_d37_keeps_old_wording_absent_from_phase6(self):
        sections = _active_sections(SPEC.read_text(encoding="utf-8"))
        self.assertIn("with the owner present to grant consent", sections["d37"])
        self.assertNotIn("with the owner present to grant consent", sections["phase6"])


class ScopeDigestTests(unittest.TestCase):
    def test_scope_digest_pins_non_prompt_config_tree(self):
        self.assertEqual(_scope_digest(_load_config()), SCOPE_DIGEST)

    def test_scope_digest_changes_on_non_prompt_field(self):
        original = _load_config()
        mutated = copy.deepcopy(original)
        # agent.explore.permission.edit is a known present non-prompt field;
        # flipping it changes the digest even when its current value is allow.
        perm = mutated["agent"]["explore"]["permission"]
        before = perm.get("edit")
        perm["edit"] = "deny" if before != "deny" else "allow"
        self.assertNotEqual(perm["edit"], before)
        self.assertNotEqual(_scope_digest(mutated), _scope_digest(original))


# Q108 R-codex-1 conflict detectors. The committed-only route and the staged
# route are exclusive; a blanket pre-apply denial must not erase the staged
# route, and a bare RDD-off fallback must not override the CONSENT_* gate.
BLANKET_PRE_APPLY_DENIAL = "A pre-apply assessment is not required"
STAGED_REVIEW_MARKERS = (
    "exact staged candidate",
    "review the exact staged tree before apply",
)
COMMITTED_ONLY_SELECTOR = "--committed-only"
ROUTE_LABELS = ("Committed work route", "Staged work route")


def staged_route_conflicts(text):
    """Return conflicts where a blanket denial or a missing route pair mixes both routes."""
    conflicts = []
    markers = [marker for marker in STAGED_REVIEW_MARKERS if marker in text]
    if BLANKET_PRE_APPLY_DENIAL in text and markers:
        conflicts.append("blanket pre-apply denial with staged marker: " + ", ".join(markers))
    if COMMITTED_ONLY_SELECTOR in text and markers:
        missing = [label for label in ROUTE_LABELS if label not in text]
        if missing:
            conflicts.append("committed-only selector with staged marker lacks: " + ", ".join(missing))
    for line in text.splitlines():
        if COMMITTED_ONLY_SELECTOR in line and not line.startswith("- **Committed work route**"):
            conflicts.append("committed-only selector outside the committed route: " + line.strip())
    return conflicts


OLD_RDD_OFF_FALLBACK = (
    "or when START or STATUS refuses, the parent follows the RDD off path instead"
)
CONSENT_RDD_EXCLUSION = "START or STATUS refuses with a non-`CONSENT_*` reason"
CONSENT_GATE_STOP = (
    "On any `CONSENT_*` refusal, stop and report to Tier 2; do not follow the RDD off path."
)
RDD_OFF_FALLBACK = "follows the RDD off path instead"


def consent_rdd_conflicts(text):
    """Return conflicts where an unqualified RDD-off fallback overrides the CONSENT_* gate."""
    conflicts = []
    if OLD_RDD_OFF_FALLBACK in text and "`CONSENT_*`" in text:
        conflicts.append("unqualified START/STATUS refusal fallback with CONSENT_* rule")
    if RDD_OFF_FALLBACK in text:
        if CONSENT_RDD_EXCLUSION not in text:
            conflicts.append("RDD-off fallback lacks the CONSENT_* exclusion")
        if CONSENT_GATE_STOP not in text:
            conflicts.append("RDD-off fallback lacks the CONSENT_* gate stop rule")
    return conflicts


# Q90-D1 U2: the route details and the RDD-off paragraph live in the native
# review skill, so the route detectors read the prompt and that skill together.
NATIVE_REVIEW_SKILL = ROOT / "global-config" / "skills" / "orchestrator-native-review" / "SKILL.md"


def _review_surface():
    return _real_contents()["gentle-orchestrator"] + "\n" + NATIVE_REVIEW_SKILL.read_text(encoding="utf-8")


class RouteSeparationConflictTests(unittest.TestCase):
    def test_real_prompt_separates_committed_and_staged_routes(self):
        self.assertEqual(staged_route_conflicts(_review_surface()), [])

    def test_positive_control_blanket_denial_is_detected(self):
        original = _review_surface()
        text = original + "\n" + BLANKET_PRE_APPLY_DENIAL + "\n"
        self.assertTrue(staged_route_conflicts(text))

    def test_positive_control_missing_route_labels_is_detected(self):
        original = _review_surface()
        text = original
        for label in ROUTE_LABELS:
            text = text.replace(label, "")
        self.assertTrue(ROUTE_LABELS[0] in original)
        self.assertTrue(ROUTE_LABELS[1] in original)
        conflicts = staged_route_conflicts(text)
        self.assertTrue(any(c.startswith("committed-only selector with staged marker lacks: ") for c in conflicts))

    def test_positive_control_selector_moved_to_staged_route_is_detected(self):
        lines = _review_surface().splitlines(keepends=True)
        committed_idx = next(i for i, line in enumerate(lines) if line.startswith("- **Committed work route**"))
        staged_idx = next(i for i, line in enumerate(lines) if line.startswith("- **Staged work route**"))
        self.assertIn(COMMITTED_ONLY_SELECTOR, lines[committed_idx])
        lines[committed_idx] = lines[committed_idx].replace(COMMITTED_ONLY_SELECTOR, "", 1)
        staged_label = "- **" + ROUTE_LABELS[1] + "**:"
        self.assertIn(staged_label, lines[staged_idx])
        lines[staged_idx] = lines[staged_idx].replace(
            staged_label, staged_label + " " + COMMITTED_ONLY_SELECTOR, 1
        )
        text = "".join(lines)
        for label in ROUTE_LABELS:
            self.assertIn(label, text)
        self.assertIn(COMMITTED_ONLY_SELECTOR, text)
        self.assertTrue(staged_route_conflicts(text))

    def test_real_prompt_excludes_consent_rdd_fallback_conflict(self):
        self.assertEqual(consent_rdd_conflicts(_review_surface()), [])

    def test_positive_control_unqualified_refusal_clause_is_detected(self):
        original = _review_surface()
        text = original.replace(CONSENT_RDD_EXCLUSION, "START or STATUS refuses")
        self.assertTrue(CONSENT_RDD_EXCLUSION in original)
        self.assertTrue(consent_rdd_conflicts(text))


if __name__ == "__main__":
    unittest.main()
