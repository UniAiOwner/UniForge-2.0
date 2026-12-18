from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from unimemory.graph_intelligence.contracts import ScopeKind
from unimemory.graph_intelligence.projection.builder import GraphProjectionBuilder
from unimemory.project_intelligence.global_intelligence import GlobalGovernanceError
from unimemory.project_intelligence.registry import ProjectRegistry


def _approved_registry(tmp_path: Path, contributor_count: int = 3) -> ProjectRegistry:
    registry = ProjectRegistry(tmp_path / "storage")
    layer = registry.get_global_intelligence(min_contributors=3)
    for index in range(contributor_count):
        project_id = f"project-{index}"
        registry.register_project(project_id, tmp_path / f"root-{index}")
        layer.authorize_project_sharing(
            project_id=project_id,
            actor_id="founder-1",
            actor_type="founder",
        )
        contribution = layer.submit_candidate(
            project_id=project_id,
            category="ARCHITECTURAL_PATTERN",
            title="Layered service boundary",
            description=(
                "A layered service boundary separates responsibilities and "
                "keeps cross-component dependencies explicit."
            ),
            pattern_key="safe-pattern-001",
        )
        layer.approve_and_aggregate(
            contribution_id=contribution.contribution_id,
            actor_id="founder-1",
            actor_type="founder",
        )
    return registry


def test_approved_aggregate_projection_requires_verified_upis_approval(tmp_path: Path) -> None:
    writer = _approved_registry(tmp_path)
    reader = ProjectRegistry(writer.storage_root, read_only=True)
    layer = reader.get_global_intelligence(min_contributors=3)

    with pytest.raises(GlobalGovernanceError, match="trusted UPIS approval verifier"):
        GraphProjectionBuilder.build_approved_aggregate(
            layer,
            reader,
            aggregate_id="architecture-patterns",
            approval_reference="upis-approval-123",
            approval_verifier=None,
        )

    with pytest.raises(GlobalGovernanceError, match="invalid, inactive, or revoked"):
        GraphProjectionBuilder.build_approved_aggregate(
            layer,
            reader,
            aggregate_id="architecture-patterns",
            approval_reference="upis-approval-123",
            approval_verifier=lambda aggregate_id, reference: False,
        )


def test_approved_aggregate_projection_is_scoped_deterministic_and_private(tmp_path: Path) -> None:
    writer = _approved_registry(tmp_path)
    reader = ProjectRegistry(writer.storage_root, read_only=True)
    layer = reader.get_global_intelligence(min_contributors=3)
    approval_verifier = lambda aggregate_id, reference: (
        aggregate_id == "architecture-patterns" and reference == "upis-approval-123"
    )

    before = sqlite3.connect(f"{reader.global_db_path.as_uri()}?mode=ro", uri=True)
    before_count = before.execute("SELECT count(*) FROM global_intelligence_contributions").fetchone()[0]
    before.close()

    first = GraphProjectionBuilder.build_approved_aggregate(
        layer,
        reader,
        aggregate_id="architecture-patterns",
        approval_reference="upis-approval-123",
        approval_verifier=approval_verifier,
    )
    second = GraphProjectionBuilder.build_approved_aggregate(
        layer,
        reader,
        aggregate_id="architecture-patterns",
        approval_reference="upis-approval-123",
        approval_verifier=approval_verifier,
    )

    after = sqlite3.connect(f"{reader.global_db_path.as_uri()}?mode=ro", uri=True)
    after_count = after.execute("SELECT count(*) FROM global_intelligence_contributions").fetchone()[0]
    after.close()

    assert first.manifest.scope.kind == ScopeKind.APPROVED_AGGREGATE
    assert first.manifest.scope.aggregate_id == "architecture-patterns"
    assert first.manifest.scope.approval_reference == "upis-approval-123"
    assert len(first.nodes) == 1
    assert first.nodes[0].attributes["contributor_count"] == 3
    assert first.manifest.snapshot_id == second.manifest.snapshot_id
    assert first.manifest.content_digest == second.manifest.content_digest
    assert before_count == after_count == 3
    serialized = first.model_dump_json()
    assert "project-0" not in serialized
    assert "project-1" not in serialized
    assert "project-2" not in serialized


def test_aggregate_projection_rejects_revoked_consent_even_if_pattern_row_is_stale(tmp_path: Path) -> None:
    writer = _approved_registry(tmp_path)
    # Simulate a policy revocation whose aggregate row has not yet been reconciled.
    with sqlite3.connect(writer.global_db_path) as conn:
        conn.execute(
            "UPDATE global_sharing_policies SET authorized = 0, withdrawn_at = ? WHERE project_id = ?",
            ("2026-12-19T00:00:00Z", "project-0"),
        )
        conn.commit()

    reader = ProjectRegistry(writer.storage_root, read_only=True)
    layer = reader.get_global_intelligence(min_contributors=3)
    with pytest.raises(GlobalGovernanceError, match="live consent/contributor threshold"):
        GraphProjectionBuilder.build_approved_aggregate(
            layer,
            reader,
            aggregate_id="architecture-patterns",
            approval_reference="upis-approval-123",
            approval_verifier=lambda aggregate_id, reference: True,
        )


def test_aggregate_projection_rejects_writable_sources_and_scope_mismatch(tmp_path: Path) -> None:
    writer = _approved_registry(tmp_path)
    writable_layer = writer.get_global_intelligence(min_contributors=3)
    readonly_registry = ProjectRegistry(writer.storage_root, read_only=True)

    with pytest.raises(ValueError, match="read-only GlobalIntelligenceLayer"):
        GraphProjectionBuilder.build_approved_aggregate(
            writable_layer,
            readonly_registry,
            aggregate_id="architecture-patterns",
            approval_reference="upis-approval-123",
            approval_verifier=lambda aggregate_id, reference: True,
        )

    readonly_layer = readonly_registry.get_global_intelligence(min_contributors=3)
    with pytest.raises(ValueError, match="must share the same global database"):
        GraphProjectionBuilder.build_approved_aggregate(
            readonly_layer,
            ProjectRegistry(tmp_path / "other-storage", read_only=True),
            aggregate_id="architecture-patterns",
            approval_reference="upis-approval-123",
            approval_verifier=lambda aggregate_id, reference: True,
        )
