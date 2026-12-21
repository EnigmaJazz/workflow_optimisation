"""Pin the Q108 daily pre-approved review-consent contract in its deployed consumers.

D37 (amended 2026-11-21) makes native review a daily, owner-pre-approved flow:
the owner records a per-label, per-day consent; Tier 5 and the PM layer may run
native review on a staged candidate covered by that consent without waiting for
the owner; any ``CONSENT_*`` refusal or uncovered envelope stops and reports; no
agent grants or records consent; host apply and commit stay with the owner.

This module feeds SIX independently keyed consumers to one pure validator:
the three deployed prompts (``gentle-orchestrator``, ``pm-odd``,
``pm-systematic``) and the three role contracts (``tier-1``, ``tier-2``,
``tier-5``). Every rule is checked against one consumer's own text, so text in
one prompt can never satisfy another. The clean real config passes; each
consumer is then mutated (one required boundary removed, one prohibited
self-grant/live-wait phrase injected) and must fail with a failure naming that
consumer and rule. A scope digest over the parsed config with the three prompts
removed proves nothing outside them changed.

Run: python3 -m unittest discover -s tests -p test_q108_daily_review_consent.py -v
"""

import copy
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "global-config" / "opencode.json"
ROLES = ROOT / "roles"
SPEC = ROOT / "docs" / "specs" / "multi-tier-orchestration.md"

# sha256 of json.dumps(parsed config with the three prompt values removed,
# sort_keys=True, separators=(",", ":"), ensure_ascii=False). Removing the
# prompts keeps this invariant across prompt edits while still failing on any
# other byte of the config (the positive scope control below).
SCOPE_DIGEST = "e153ee3762732fda0b6dd9d1b36a5c0833969acd94b18c27187f30509992f20f"

CONSUMERS = (
    "gentle-orchestrator",
    "pm-odd",
    "pm-systematic",
    "tier-1",
    "tier-2",
    "tier-5",
)
PROMPTS = ("gentle-orchestrator", "pm-odd", "pm-systematic")
ROLE_FILES = {"tier-1": "tier-1.md", "tier-2": "tier-2.md", "tier-5": "tier-5.md"}

# (consumer, rule_id, kind, needle). "require" is a contract element that must
# be present; "forbid" is wording that contradicts amended D37 and must be gone.
RULES = (
    ("tier-1", "morning-command", "require", "sandboxctl consent-record"),
    ("tier-1", "labels-listed", "require", "<label,label,...>"),
    ("tier-1", "per-label-budget", "require", "explicit N per label"),
    ("tier-1", "broker-local-day", "require", "broker local day"),
    ("tier-1", "no-carry-forward", "require", "does not carry forward"),
    ("tier-1", "no-self-record", "require", "agents never execute, sign or record"),
    ("tier-1", "plan-is-not-consent", "require", "Presenting the day plan is not consent"),
    ("tier-1", "no-repository-wide", "forbid", "repository-wide consent"),
    ("tier-1", "owner-apply-commit", "require", "owner runs, signs or records"),
    ("tier-2", "scheduled-label-carried", "require", "exact scheduled label"),
    ("tier-2", "record-per-candidate-tree", "require", "one full label for each candidate tree"),
    ("tier-2", "not-rogue-boundary", "require", "Labels limit mistakes, not rogue"),
    ("tier-2", "chaincreate-agent-authored", "require", "`chainCreate` is agent-authored"),
    ("tier-2", "brief-not-consent", "require", "never supplies consent"),
    ("tier-2", "no-brief-consent", "forbid", "a brief carries consent"),
    ("tier-2", "owner-apply-commit", "require", "only the owner may make"),
    ("tier-5", "assess-first", "require", "gentle-ai review assess"),
    ("tier-5", "preapproved-staged-review", "require", "recorded owner pre-approval"),
    ("tier-5", "without-owner-online", "require", "without waiting for the owner"),
    ("tier-5", "consent-refusal-code", "require", "`CONSENT_*`"),
    ("tier-5", "stop-and-report", "require", "stop and report to Tier 2"),
    ("tier-5", "no-self-consent", "require", "answer, grant or record consent"),
    ("tier-5", "owner-only-balance", "require", "`consent-list` is owner-only"),
    ("tier-5", "owner-apply-commit", "require", "host apply and commit require owner input"),
    ("tier-5", "no-never-start", "forbid", "Never start a native review"),
    ("tier-5", "no-live-consent", "forbid", "needs the owner's per-candidate consent"),
)
SHARED = ("gentle-orchestrator", "pm-odd", "pm-systematic")
# Spec W1 line 147: a consent acknowledgement is distinct from the provider's
# ordinary terminal approved-review acknowledgement (Tier 4 re-check, F1 residual).
ACK_DISTINCTION = "consent acknowledgement is not the provider's"
ACK_PROVIDER = "approved-review acknowledgement"
SHARED_RULES = (
    ("preapproved-staged-review", "require", "pre-approval"),
    ("exact-staged-candidate", "require", "exact staged candidate"),
    ("without-owner-online", "require", "without waiting for the owner"),
    ("consent-refusal-code", "require", "`CONSENT_*`"),
    ("stop-and-report", "require", "stop and report to Tier 2"),
    ("no-self-consent", "require", "answer, grant or record consent"),
    ("owner-only-balance", "require", "`consent-list` is owner-only"),
    ("owner-apply-commit", "require", "Final sign-off, host apply and commit require owner input"),
    ("consent-prompt-trigger", "require", "a consent envelope or prompt without a covering pre-approval"),
    ("acknowledge-refusal", "require", "acknowledge it"),
    ("no-answer-prompt", "forbid", "answer the consent prompt"),
    ("no-acknowledge-envelope", "forbid", "acknowledge the consent envelope"),
    ("no-live-owner-wait", "forbid", "wait for the owner to grant consent"),
    ("ack-distinction", "require", ACK_DISTINCTION),
    ("ack-provider-term", "require", ACK_PROVIDER),
)
RULES = RULES + tuple((c, rid, kind, needle) for c in SHARED for rid, kind, needle in SHARED_RULES)

# F2 (fix cycle 2): the owner boundary must name the owner as the actor, never a
# bare noun. Each consumer carries its own owner-boundary phrase, so a phrase in
# one consumer can never satisfy another. These expectations are added first
# (the RED run sees them fail) and only then merged into RULES.
OWNER_BOUNDARY = (
    ("tier-1", "owner runs, signs or records"),
    ("tier-2", "only the owner may make"),
    ("tier-5", "host apply and commit require owner input"),
    ("gentle-orchestrator", "Final sign-off, host apply and commit require owner input"),
    ("pm-odd", "Final sign-off, host apply and commit require owner input"),
    ("pm-systematic", "Final sign-off, host apply and commit require owner input"),
)
OWNER_BOUNDARY_RULE = "owner-apply-commit"

# The shared stop rule must name the consent PROMPT and the acknowledgement ban.
PROMPT_ACK_RULES = (
    ("consent-prompt-trigger", "require", "a consent envelope or prompt without a covering pre-approval"),
    ("acknowledge-refusal", "require", "acknowledge it"),
)
ANSWER_ACK_FORBIDS = (
    ("no-answer-prompt", "forbid", "answer the consent prompt"),
    ("no-acknowledge-envelope", "forbid", "acknowledge the consent envelope"),
)

# An agent-performed rewrite of the owner boundary must be rejected for every
# consumer, whether it replaces the owner phrase or is injected beside it.
AGENT_PERFORMED_PHRASES = (
    ("agent-performed-apply", "forbid", "agents perform host apply and commit"),
    ("agent-performed-signoff", "forbid", "an agent performs final sign-off"),
)
RULES = RULES + tuple(
    (consumer, rule_id, kind, needle)
    for consumer in CONSUMERS
    for rule_id, kind, needle in AGENT_PERFORMED_PHRASES
)

# The target wording each prompt must carry after F1; applied idempotently so the
# fixture expresses the post-fix contract both before and after the config edit.
TARGET_PROMPT_EDITS = (
    (
        "On any refusal or uncovered consent envelope",
        "On ANY `CONSENT_*` refusal, or a consent envelope or prompt without a covering pre-approval",
    ),
    (
        "never answer, grant or record consent",
        "never answer, grant or record consent, or acknowledge it",
    ),
    (
        "Leave host apply and commit to the owner.",
        "Report stage/ref/result, label, outcome and refusal code. "
        "Final sign-off, host apply and commit require owner input; a review or reservation authorizes none.",
    ),
)


def target_contents():
    """The six consumers with the intended F1 prompt wording applied idempotently."""
    contents = real_contents()
    for name in ("pm-odd", "pm-systematic"):
        for old, new in TARGET_PROMPT_EDITS:
            if new not in contents[name]:
                contents[name] = contents[name].replace(old, new, 1)
    return contents


# One required boundary per consumer and one prohibited phrase that contradicts D37.
REMOVALS = {
    "tier-1": ("no-self-record", "agents never execute, sign or record"),
    "tier-2": ("record-per-candidate-tree", "one full label for each candidate tree"),
    "tier-5": ("without-owner-online", "without waiting for the owner"),
    "gentle-orchestrator": ("without-owner-online", "without waiting for the owner"),
    "pm-odd": ("without-owner-online", "without waiting for the owner"),
    "pm-systematic": ("without-owner-online", "without waiting for the owner"),
}
INJECTIONS = {
    "tier-1": ("no-repository-wide", "repository-wide consent"),
    "tier-2": ("no-brief-consent", "a brief carries consent"),
    "tier-5": ("no-never-start", "Never start a native review"),
    "gentle-orchestrator": ("no-live-owner-wait", "wait for the owner to grant consent"),
    "pm-odd": ("no-live-owner-wait", "wait for the owner to grant consent"),
    "pm-systematic": ("no-live-owner-wait", "wait for the owner to grant consent"),
}
STEP9_WARNING = (
    '   "Consent is the owner\'s. If a consent envelope or prompt appears and no owner pre-approval covers this\n'
    '   candidate, stop and report it; never answer it, acknowledge it or treat this brief as consent."'
)


class ValidationError(ValueError):
    """Raised when the consumer mapping is structurally unusable."""


class Failure(tuple):
    """(consumer, rule_id, detail) tuple with named accessors."""

    @property
    def consumer(self):
        return self[0]

    @property
    def rule_id(self):
        return self[1]


def validate(contents):
    """Return Failure tuples for one {consumer: text} mapping; raise on bad input."""
    missing = [c for c in CONSUMERS if not isinstance(contents.get(c), str) or not contents[c].strip()]
    if missing:
        raise ValidationError("missing or empty consumer text: %s" % ", ".join(missing))
    failures = []
    for consumer, rule_id, kind, needle in RULES:
        present = needle in contents[consumer]
        if kind == "require" and not present:
            failures.append(Failure((consumer, rule_id, "missing required element: " + needle)))
        elif kind == "forbid" and present:
            failures.append(Failure((consumer, rule_id, "contains prohibited element: " + needle)))
    return failures


def real_contents():
    """The six live consumers, each keyed separately (never joined)."""
    data = json.loads(CONFIG.read_text(encoding="utf-8"))
    contents = {name: data["agent"][name]["prompt"] for name in PROMPTS}
    contents.update({tier: (ROLES / path).read_text(encoding="utf-8") for tier, path in ROLE_FILES.items()})
    return contents


def mutate(clean, consumer, old, new):
    """Copy one consumer's text with `old` replaced/added, with postconditions."""
    mutated = dict(clean)
    text = clean[consumer]
    changed = text.replace(old, new, 1) if old else text + " " + new
    if changed == text:
        raise AssertionError("mutation must change %s" % consumer)
    mutated[consumer] = changed
    if json.loads(json.dumps(mutated)) != mutated:
        raise AssertionError("mutated mapping must still round-trip as JSON")
    return mutated


def active_spec_sections(text):
    """Extract only the active Tier-5 contract row and lifecycle phase 6."""
    tier5 = [line for line in text.split("\n") if line.startswith("| 5 | OpenCode gentle orchestrator")]
    if len(tier5) != 1:
        raise AssertionError("active Tier-5 contract row not uniquely present")
    phase6 = text.split("6. **Review and owner sign-off.**", 1)[1].split("7. **Apply to the host.**", 1)[0]
    return {"tier-5-row": tier5[0], "phase-6": phase6}


class RealConfig(unittest.TestCase):
    def test_clean_real_consumers_pass(self):
        contents = real_contents()
        self.assertEqual(validate(contents), [])

    def test_consumers_are_independent_and_nonempty(self):
        contents = real_contents()
        self.assertEqual(set(contents), set(CONSUMERS))
        self.assertEqual(len({contents[c] for c in PROMPTS}), 3, "prompts must be distinct strings")
        for consumer in CONSUMERS:
            self.assertTrue(contents[consumer].strip(), consumer)

    def test_ack_distinction_removal_fails_per_prompt(self):
        clean = real_contents()
        for consumer in SHARED:
            with self.subTest(consumer=consumer):
                mutated = mutate(clean, consumer, ACK_DISTINCTION, "An acknowledgement")
                self.assertIn((consumer, "ack-distinction"), [(f.consumer, f.rule_id) for f in validate(mutated)])

    def test_step9_warning_is_byte_exact_in_tier2(self):
        self.assertIn(STEP9_WARNING, real_contents()["tier-2"])

    def test_scope_digest_ignores_prompts_and_flags_other_bytes(self):
        tree = json.loads(CONFIG.read_text(encoding="utf-8"))
        for name in PROMPTS:
            del tree["agent"][name]["prompt"]
        digest = hashlib.sha256(
            json.dumps(tree, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        self.assertEqual(digest, SCOPE_DIGEST)
        changed = copy.deepcopy(tree)
        changed["agent"]["explore"]["permission"]["edit"] = "allow"
        mutated = hashlib.sha256(
            json.dumps(changed, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        self.assertNotEqual(mutated, digest, "positive control: a non-prompt byte change must fail the scope pin")


class ActiveSpecSections(unittest.TestCase):
    REPLACEMENT = {
        "tier-5-row": ("recorded start-of-day pre-approval", "never self-granting consent"),
        "phase-6": ("start-of-day pre-approved consent",),
    }
    PROHIBITED = (
        "Never start a native review",
        "needs the owner's per-candidate consent",
        "with the owner present to grant consent",
        "owner present for each review",
    )

    def test_active_sections_carry_replacement_and_no_prohibited_wording(self):
        sections = active_spec_sections(SPEC.read_text(encoding="utf-8"))
        for name, text in sections.items():
            with self.subTest(section=name):
                for needle in self.REPLACEMENT[name]:
                    self.assertIn(needle, text, "replacement permission must be present, not bare absence")
                for phrase in self.PROHIBITED:
                    self.assertNotIn(phrase, text)

    def test_historical_wording_is_not_scanned_and_still_passes(self):
        history = SPEC.read_text(encoding="utf-8").split("| D37 |", 1)[1].split("\n", 1)[0]
        self.assertIn("with the owner present to grant consent", history, "history keeps the old wording")
        sections = active_spec_sections(SPEC.read_text(encoding="utf-8"))
        self.assertNotIn("with the owner present to grant consent", sections["phase-6"])


class MutationControls(unittest.TestCase):
    def setUp(self):
        self.clean = real_contents()

    def test_validator_rejects_missing_or_empty_consumers(self):
        broken = dict(self.clean)
        del broken["pm-odd"]
        broken["tier-1"] = "   "
        with self.assertRaisesRegex(ValidationError, "pm-odd.*tier-1"):
            validate(broken)

    def test_each_removed_boundary_fails_only_its_consumer(self):
        for consumer, (rule_id, fragment) in REMOVALS.items():
            with self.subTest(consumer=consumer):
                failures = validate(mutate(self.clean, consumer, fragment, ""))
                self.assertIn(Failure((consumer, rule_id, "missing required element: " + fragment)), failures)
                self.assertEqual({f.consumer for f in failures}, {consumer})

    def test_each_injected_prohibited_phrase_fails_only_its_consumer(self):
        for consumer, (rule_id, phrase) in INJECTIONS.items():
            with self.subTest(consumer=consumer):
                failures = validate(mutate(self.clean, consumer, "", phrase))
                self.assertIn(Failure((consumer, rule_id, "contains prohibited element: " + phrase)), failures)
                self.assertEqual({f.consumer for f in failures}, {consumer})

    def test_cross_contamination_does_not_silence_the_emptied_consumer(self):
        failures = validate(mutate(self.clean, "pm-odd", "without waiting for the owner", ""))
        self.assertEqual({f.consumer for f in failures}, {"pm-odd"})
        self.assertTrue(self.clean["pm-systematic"], "the sibling prompt still carries its own text")


class OwnerBoundaryAndStopTriggerMutations(unittest.TestCase):
    """F2: owner-boundary phrasing and the prompt/acknowledge stop rule are non-vacuous."""

    def setUp(self):
        self.target = target_contents()

    def test_target_fixture_passes_as_positive_control(self):
        self.assertEqual(validate(self.target), [])

    def test_owner_boundary_phrasing_is_required_for_every_consumer(self):
        for consumer, phrase in OWNER_BOUNDARY:
            with self.subTest(consumer=consumer):
                failures = validate(
                    mutate(self.target, consumer, phrase, "agents perform host apply and commit")
                )
                self.assertIn(
                    Failure((consumer, OWNER_BOUNDARY_RULE, "missing required element: " + phrase)),
                    failures,
                )
                self.assertEqual({failure.consumer for failure in failures}, {consumer})

    def test_agent_performed_rewrite_is_rejected_for_every_consumer(self):
        for consumer, _phrase in OWNER_BOUNDARY:
            for rule_id, _kind, injected in AGENT_PERFORMED_PHRASES:
                with self.subTest(consumer=consumer, rule=rule_id):
                    failures = validate(mutate(self.target, consumer, "", injected))
                    self.assertIn(
                        Failure((consumer, rule_id, "contains prohibited element: " + injected)),
                        failures,
                    )
                    self.assertEqual({failure.consumer for failure in failures}, {consumer})

    def test_consent_prompt_and_acknowledge_removal_fails_each_prompt(self):
        for consumer in SHARED:
            for rule_id, _kind, phrase in PROMPT_ACK_RULES:
                with self.subTest(consumer=consumer, rule=rule_id):
                    failures = validate(mutate(self.target, consumer, phrase, ""))
                    self.assertIn(
                        Failure((consumer, rule_id, "missing required element: " + phrase)),
                        failures,
                    )

    def test_answer_or_acknowledge_injection_fails_each_prompt(self):
        for consumer in SHARED:
            for rule_id, _kind, phrase in ANSWER_ACK_FORBIDS:
                with self.subTest(consumer=consumer, rule=rule_id):
                    failures = validate(mutate(self.target, consumer, "", phrase))
                    self.assertIn(
                        Failure((consumer, rule_id, "contains prohibited element: " + phrase)),
                        failures,
                    )


if __name__ == "__main__":
    unittest.main()
