"""Fail-closed UniSkill skill lifecycle contract."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from enum import Enum

from .contracts import ContractValidationError, validate_digest, validate_semver, validate_skill_id
from .evidence import TrustClass


class SkillLifecycleState(str, Enum):
    DISCOVERED = "DISCOVERED"
    PARSED = "PARSED"
    IDENTIFIED = "IDENTIFIED"
    INTEGRITY_VERIFIED = "INTEGRITY_VERIFIED"
    TRUST_VERIFIED = "TRUST_VERIFIED"
    DEPENDENCIES_RESOLVED = "DEPENDENCIES_RESOLVED"
    COMPATIBILITY_TESTED = "COMPATIBILITY_TESTED"
    GOVERNANCE_APPROVED = "GOVERNANCE_APPROVED"
    AVAILABLE = "AVAILABLE"
    DEPRECATED = "DEPRECATED"
    REVOKED = "REVOKED"


_FORWARD = (
    SkillLifecycleState.DISCOVERED, SkillLifecycleState.PARSED,
    SkillLifecycleState.IDENTIFIED, SkillLifecycleState.INTEGRITY_VERIFIED,
    SkillLifecycleState.TRUST_VERIFIED, SkillLifecycleState.DEPENDENCIES_RESOLVED,
    SkillLifecycleState.COMPATIBILITY_TESTED, SkillLifecycleState.GOVERNANCE_APPROVED,
    SkillLifecycleState.AVAILABLE,
)
_ALLOWED = {
    state: frozenset(
        {(_FORWARD[index + 1] if index < len(_FORWARD) - 1 else None),
         SkillLifecycleState.DEPRECATED, SkillLifecycleState.REVOKED} - {None}
    )
    for index, state in enumerate(_FORWARD)
}
_ALLOWED[SkillLifecycleState.DEPRECATED] = frozenset()
_ALLOWED[SkillLifecycleState.REVOKED] = frozenset()


class LifecycleTransitionError(ValueError):
    """Illegal lifecycle transition or missing gate evidence."""


@dataclass(frozen=True, slots=True)
class LifecycleEvent:
    state: SkillLifecycleState
    actor: str
    occurred_at: datetime
    reference: str | None = None
    trust_class: TrustClass | None = None
    reason: str = ""


@dataclass(frozen=True, slots=True)
class SkillLifecycle:
    """Append-only state snapshot for one immutable skill release."""
    skill_id: str
    version: str
    digest: str
    state: SkillLifecycleState = SkillLifecycleState.DISCOVERED
    events: tuple[LifecycleEvent, ...] = ()

    def __post_init__(self) -> None:
        validate_skill_id(self.skill_id)
        validate_semver(self.version)
        validate_digest(self.digest)
        if not isinstance(self.state, SkillLifecycleState):
            raise ContractValidationError("state must be SkillLifecycleState")
        if self.events and self.events[-1].state is not self.state:
            raise ContractValidationError("last lifecycle event must match current state")

    def advance(
        self,
        target: SkillLifecycleState,
        *,
        actor: str,
        reference: str | None = None,
        trust_class: TrustClass | None = None,
        reason: str = "",
        occurred_at: datetime | None = None,
    ) -> "SkillLifecycle":
        if not actor or not actor.strip():
            raise LifecycleTransitionError("actor is required")
        if not isinstance(target, SkillLifecycleState):
            raise LifecycleTransitionError("target must be SkillLifecycleState")
        if target not in _ALLOWED.get(self.state, frozenset()):
            raise LifecycleTransitionError(
                f"Illegal lifecycle transition: {self.state.value} -> {target.value}"
            )
        needs_reference = {
            SkillLifecycleState.INTEGRITY_VERIFIED,
            SkillLifecycleState.TRUST_VERIFIED,
            SkillLifecycleState.DEPENDENCIES_RESOLVED,
            SkillLifecycleState.COMPATIBILITY_TESTED,
            SkillLifecycleState.GOVERNANCE_APPROVED,
        }
        if target in needs_reference and not reference:
            raise LifecycleTransitionError(f"{target.value} requires an external reference")
        if target is SkillLifecycleState.TRUST_VERIFIED:
            if trust_class is None or trust_class < TrustClass.T3_PROVENANCE_ATTESTED:
                raise LifecycleTransitionError("TRUST_VERIFIED requires T3 or stronger evidence")
        if target is SkillLifecycleState.COMPATIBILITY_TESTED:
            if trust_class is None or trust_class < TrustClass.T4_BEHAVIOR_INDEPENDENTLY_VERIFIED:
                raise LifecycleTransitionError("COMPATIBILITY_TESTED requires T4 independent evidence")
        if target is SkillLifecycleState.AVAILABLE:
            required = {
                SkillLifecycleState.INTEGRITY_VERIFIED, SkillLifecycleState.TRUST_VERIFIED,
                SkillLifecycleState.DEPENDENCIES_RESOLVED, SkillLifecycleState.COMPATIBILITY_TESTED,
                SkillLifecycleState.GOVERNANCE_APPROVED,
            }
            recorded = {event.state for event in self.events}
            missing = required - recorded
            if missing:
                raise LifecycleTransitionError(
                    "AVAILABLE requires all gate attestations; missing: "
                    + ", ".join(sorted(item.value for item in missing))
                )
        if target in {SkillLifecycleState.DEPRECATED, SkillLifecycleState.REVOKED} and not reason.strip():
            raise LifecycleTransitionError(f"{target.value} requires a reason")
        timestamp = occurred_at or datetime.now(timezone.utc)
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ContractValidationError("occurred_at must be timezone-aware")
        if self.events and timestamp < self.events[-1].occurred_at:
            raise LifecycleTransitionError("event timestamps must be monotonic")
        event = LifecycleEvent(
            state=target, actor=actor.strip(), occurred_at=timestamp,
            reference=reference, trust_class=trust_class, reason=reason.strip()
        )
        return replace(self, state=target, events=(*self.events, event))
