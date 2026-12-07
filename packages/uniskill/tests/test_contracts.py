"""Canonical manifest, evidence, and lifecycle contract regression tests."""
import unittest
from datetime import datetime, timezone

from uniskill.contracts import ContractValidationError, SkillDependency, SkillManifest, SkillProvenance
from uniskill.evidence import EvidenceOutcome, SkillEvidence, TrustClass, evidence_satisfies
from uniskill.lifecycle import LifecycleTransitionError, SkillLifecycle, SkillLifecycleState as State

SKILL_ID = "urn:uniskill:unicoresystems:example"
DIGEST = "sha256:" + "a" * 64
NOW = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)


class ManifestTests(unittest.TestCase):
    def make_manifest(self):
        return SkillManifest(
            skill_id=SKILL_ID, version="1.2.3", digest=DIGEST,
            provenance=SkillProvenance("git", "https://example.invalid/skill", "UniCore", "abc123"),
            dependencies=(SkillDependency("urn:uniskill:unicoresystems:base", "^1.0.0"),),
            capabilities=("code.review", "python.testing"),
        )

    def test_manifest_digest_is_deterministic(self):
        self.assertEqual(self.make_manifest().canonical_manifest_digest(),
                         self.make_manifest().canonical_manifest_digest())

    def test_invalid_semver_and_digest_rejected(self):
        with self.assertRaises(ContractValidationError):
            SkillManifest(SKILL_ID, "1.2", DIGEST,
                          SkillProvenance("git", "https://example.invalid", "publisher"))
        with self.assertRaises(ContractValidationError):
            SkillManifest(SKILL_ID, "1.2.3", "bad",
                          SkillProvenance("git", "https://example.invalid", "publisher"))

    def test_duplicate_capabilities_rejected(self):
        with self.assertRaises(ContractValidationError):
            SkillManifest(SKILL_ID, "1.2.3", DIGEST,
                          SkillProvenance("git", "https://example.invalid", "publisher"),
                          capabilities=("build", "build"))


class EvidenceTests(unittest.TestCase):
    def make_evidence(self, trust=TrustClass.T4_BEHAVIOR_INDEPENDENTLY_VERIFIED):
        return SkillEvidence(
            evidence_id="ev-1", skill_id=SKILL_ID, skill_version="1.2.3",
            subject_digest=DIGEST, evidence_type="independent-test", trust_class=trust,
            outcome=EvidenceOutcome.PASS, issuer="UniVerify", issued_at=NOW,
            verifier="univerify-ci", verification_ref="verification://run/123",
        )

    def test_evidence_is_bound_to_exact_release(self):
        self.assertTrue(evidence_satisfies(
            self.make_evidence(), expected_skill_id=SKILL_ID, expected_version="1.2.3",
            expected_digest=DIGEST, minimum_trust=TrustClass.T4_BEHAVIOR_INDEPENDENTLY_VERIFIED,
            now=NOW))
        self.assertFalse(evidence_satisfies(
            self.make_evidence(), expected_skill_id=SKILL_ID, expected_version="1.2.4",
            expected_digest=DIGEST, minimum_trust=TrustClass.T4_BEHAVIOR_INDEPENDENTLY_VERIFIED,
            now=NOW))

    def test_t2_requires_verifier_reference(self):
        with self.assertRaises(ContractValidationError):
            SkillEvidence("ev-2", SKILL_ID, "1.2.3", DIGEST, "integrity",
                          TrustClass.T2_INTEGRITY_VERIFIED, EvidenceOutcome.PASS,
                          "untrusted", NOW)


class LifecycleTests(unittest.TestCase):
    def test_cannot_skip_lifecycle_gates(self):
        record = SkillLifecycle(SKILL_ID, "1.2.3", DIGEST)
        with self.assertRaises(LifecycleTransitionError):
            record.advance(State.AVAILABLE, actor="uniskill")

    def test_t3_and_t4_are_distinct_requirements(self):
        record = SkillLifecycle(SKILL_ID, "1.2.3", DIGEST)
        record = record.advance(State.PARSED, actor="parser")
        record = record.advance(State.IDENTIFIED, actor="resolver")
        record = record.advance(State.INTEGRITY_VERIFIED, actor="univerify",
                                reference="verify://digest/1")
        with self.assertRaises(LifecycleTransitionError):
            record.advance(State.TRUST_VERIFIED, actor="univerify",
                           reference="verify://provenance/1",
                           trust_class=TrustClass.T2_INTEGRITY_VERIFIED)
        record = record.advance(State.TRUST_VERIFIED, actor="univerify",
                                reference="verify://provenance/1",
                                trust_class=TrustClass.T3_PROVENANCE_ATTESTED)
        record = record.advance(State.DEPENDENCIES_RESOLVED, actor="resolver",
                                reference="resolve://deps/1")
        with self.assertRaises(LifecycleTransitionError):
            record.advance(State.COMPATIBILITY_TESTED, actor="univerify",
                           reference="verify://compat/1",
                           trust_class=TrustClass.T3_PROVENANCE_ATTESTED)
        record = record.advance(State.COMPATIBILITY_TESTED, actor="univerify",
                                reference="verify://compat/1",
                                trust_class=TrustClass.T4_BEHAVIOR_INDEPENDENTLY_VERIFIED)
        record = record.advance(State.GOVERNANCE_APPROVED, actor="unigov",
                                reference="unigov://approval/1")
        record = record.advance(State.AVAILABLE, actor="publisher")
        self.assertEqual(record.state, State.AVAILABLE)

    def test_revocation_is_terminal(self):
        record = SkillLifecycle(SKILL_ID, "1.2.3", DIGEST)
        record = record.advance(State.REVOKED, actor="unigov", reason="malicious artifact")
        with self.assertRaises(LifecycleTransitionError):
            record.advance(State.AVAILABLE, actor="publisher")


if __name__ == "__main__":
    unittest.main()
