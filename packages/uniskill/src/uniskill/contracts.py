"""Canonical UniSkill manifest, dependency, and provenance contracts."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from typing import Any

_SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z.-]+))?(?:\+([0-9A-Za-z.-]+))?$")
_SKILL_ID = re.compile(r"^urn:uniskill:[a-z0-9][a-z0-9._:-]{2,127}$")
_SHA256 = re.compile(r"^sha256:[a-f0-9]{64}$")


class ContractValidationError(ValueError):
    """Malformed canonical contract."""


def validate_skill_id(value: str) -> str:
    """Validate a stable, globally namespaced skill identifier."""
    if not isinstance(value, str) or not _SKILL_ID.fullmatch(value):
        raise ContractValidationError("skill_id must use urn:uniskill:<namespace> form")
    return value


def validate_semver(value: str) -> str:
    """Validate a strict SemVer 2.0.0 value."""
    if not isinstance(value, str) or not _SEMVER.fullmatch(value):
        raise ContractValidationError(f"Invalid semantic version: {value!r}")
    return value


def validate_digest(value: str, *, field: str = "digest") -> str:
    """Require a lowercase SHA-256 digest with an explicit algorithm prefix."""
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise ContractValidationError(f"{field} must be sha256 followed by 64 lowercase hex characters")
    return value


def _required(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ContractValidationError(f"{field} must be non-empty")
    return value.strip()


@dataclass(frozen=True, slots=True)
class SkillDependency:
    """Dependency on a stable skill identity and a version constraint."""
    skill_id: str
    version_constraint: str

    def __post_init__(self) -> None:
        validate_skill_id(self.skill_id)
        _required(self.version_constraint, "version_constraint")


@dataclass(frozen=True, slots=True)
class SkillProvenance:
    """Origin metadata whose authenticity must be checked by an authority."""
    source_type: str
    source_uri: str
    publisher: str
    revision: str | None = None
    signature_ref: str | None = None

    def __post_init__(self) -> None:
        for field in ("source_type", "source_uri", "publisher"):
            _required(getattr(self, field), field)
        if self.revision is not None:
            _required(self.revision, "revision")
        if self.signature_ref is not None:
            _required(self.signature_ref, "signature_ref")


@dataclass(frozen=True, slots=True)
class SkillManifest:
    """Immutable description of one exact skill artifact release.

    digest identifies the complete artifact directory, not only SKILL.md.
    The artifact builder must define deterministic file ordering, path
    normalization, and byte encoding before calculating it.
    """
    skill_id: str
    version: str
    digest: str
    provenance: SkillProvenance
    dependencies: tuple[SkillDependency, ...] = ()
    capabilities: tuple[str, ...] = ()
    manifest_schema: str = "1.0.0"

    def __post_init__(self) -> None:
        validate_skill_id(self.skill_id)
        validate_semver(self.version)
        validate_semver(self.manifest_schema)
        validate_digest(self.digest)
        if not isinstance(self.provenance, SkillProvenance):
            raise ContractValidationError("provenance must be SkillProvenance")
        if len(set(self.dependencies)) != len(self.dependencies):
            raise ContractValidationError("Duplicate dependencies are forbidden")
        if len(set(self.capabilities)) != len(self.capabilities):
            raise ContractValidationError("Duplicate capabilities are forbidden")
        for capability in self.capabilities:
            _required(capability, "capability")

    def canonical_payload(self) -> dict[str, Any]:
        """Return deterministic JSON-compatible manifest data."""
        return asdict(self)

    def canonical_manifest_digest(self) -> str:
        """Return the manifest digest, distinct from the artifact digest."""
        payload = json.dumps(self.canonical_payload(), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()
