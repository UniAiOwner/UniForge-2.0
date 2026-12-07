"""Evidence records and T0-T4 trust semantics for UniSkill."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum, IntEnum

from .contracts import ContractValidationError, validate_digest, validate_semver, validate_skill_id


class TrustClass(IntEnum):
    """Evidence strength; deliberately independent from lifecycle state."""
    T0_UNASSESSED = 0
    T1_SOURCE_IDENTIFIED = 1
    T2_INTEGRITY_VERIFIED = 2
    T3_PROVENANCE_ATTESTED = 3
    T4_BEHAVIOR_INDEPENDENTLY_VERIFIED = 4


class EvidenceOutcome(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    INFORMATIONAL = "INFORMATIONAL"


@dataclass(frozen=True, slots=True)
class SkillEvidence:
    """Evidence bound to one exact skill ID, version, and artifact digest."""
    evidence_id: str
    skill_id: str
    skill_version: str
    subject_digest: str
    evidence_type: str
    trust_class: TrustClass
    outcome: EvidenceOutcome
    issuer: str
    issued_at: datetime
    verifier: str | None = None
    verification_ref: str | None = None
    artifact_digest: str | None = None
    expires_at: datetime | None = None

    def __post_init__(self) -> None:
        for field in ("evidence_id", "evidence_type", "issuer"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ContractValidationError(f"{field} must be non-empty")
        validate_skill_id(self.skill_id)
        validate_semver(self.skill_version)
        validate_digest(self.subject_digest, field="subject_digest")
        if self.artifact_digest is not None:
            validate_digest(self.artifact_digest, field="artifact_digest")
        if not isinstance(self.trust_class, TrustClass):
            raise ContractValidationError("trust_class must be TrustClass")
        if not isinstance(self.outcome, EvidenceOutcome):
            raise ContractValidationError("outcome must be EvidenceOutcome")
        if self.issued_at.tzinfo is None or self.issued_at.utcoffset() is None:
            raise ContractValidationError("issued_at must be timezone-aware")
        if self.expires_at is not None:
            if self.expires_at.tzinfo is None or self.expires_at.utcoffset() is None:
                raise ContractValidationError("expires_at must be timezone-aware")
            if self.expires_at <= self.issued_at:
                raise ContractValidationError("expires_at must follow issued_at")
        if self.trust_class >= TrustClass.T2_INTEGRITY_VERIFIED:
            if not self.verifier or not self.verification_ref:
                raise ContractValidationError("T2+ requires verifier and verification_ref")


def evidence_satisfies(
    evidence: SkillEvidence,
    *,
    expected_skill_id: str,
    expected_version: str,
    expected_digest: str,
    minimum_trust: TrustClass,
    now: datetime | None = None,
) -> bool:
    """Check binding, outcome, freshness, and trust threshold.

    This structural check does not authenticate issuer/verifier identities.
    The integration must resolve verification_ref through UniVerify.
    """
    validate_skill_id(expected_skill_id)
    validate_semver(expected_version)
    validate_digest(expected_digest, field="expected_digest")
    if not isinstance(minimum_trust, TrustClass):
        raise ContractValidationError("minimum_trust must be TrustClass")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ContractValidationError("now must be timezone-aware")
    if evidence.skill_id != expected_skill_id or evidence.skill_version != expected_version:
        return False
    if evidence.subject_digest != expected_digest or evidence.trust_class < minimum_trust:
        return False
    if evidence.outcome is not EvidenceOutcome.PASS or evidence.issued_at > current:
        return False
    return evidence.expires_at is None or evidence.expires_at > current


def evidence_max_age(
    evidence: SkillEvidence, *, max_age: timedelta, now: datetime | None = None
) -> bool:
    """Check evidence age against an explicit freshness policy."""
    if max_age <= timedelta(0):
        raise ContractValidationError("max_age must be positive")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ContractValidationError("now must be timezone-aware")
    return timedelta(0) <= current - evidence.issued_at <= max_age
