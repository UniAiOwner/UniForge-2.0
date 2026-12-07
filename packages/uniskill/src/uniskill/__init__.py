"""UniSkill: governed skill intelligence contracts and services."""

from .contracts import (
    ContractValidationError,
    SkillDependency,
    SkillManifest,
    SkillProvenance,
    validate_digest,
    validate_semver,
    validate_skill_id,
)
from .evidence import EvidenceOutcome, SkillEvidence, TrustClass, evidence_satisfies
from .lifecycle import (
    LifecycleTransitionError,
    SkillLifecycle,
    SkillLifecycleState,
)

__version__ = "2026.1.0"

__all__ = [
    "ContractValidationError",
    "EvidenceOutcome",
    "LifecycleTransitionError",
    "SkillDependency",
    "SkillEvidence",
    "SkillLifecycle",
    "SkillLifecycleState",
    "SkillManifest",
    "SkillProvenance",
    "TrustClass",
    "evidence_satisfies",
    "validate_digest",
    "validate_semver",
    "validate_skill_id",
]
