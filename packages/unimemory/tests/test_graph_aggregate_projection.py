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


def _issue_approval(registry: ProjectRegistry, aggregate_id: str = "architecture-patterns") -> str:
    layer = registry.get_global_intelligence(min_contributors=3)
    return layer.approve_aggregate_projection(
        aggregate_id=aggregate_id,
        expected_source_revision=layer.get_aggregate_source_revision(),
        actor_id="founder-1",
        actor_type="founder",
        rationale="Approve exact sanitized aggregate revision",
    )


def test_aggregate_approval_requires_human_actor_and_current_revision(tmp_path: Path) -> None:
    writer = _approved_registry(tmp_path)
    layer = writer.get_global_intelligence(min_contributors=3)
    revision = layer.get_aggregate_source_revision()

    with pytest.raises(PermissionError, match="cannot authorize"):
        layer.approve_aggregate_projection(
            aggregate_id="architecture-patterns",
            expected_source_revision=revision,
            actor_id="agent:autobot",
            actor_type="founder",
        )

    with pytest.raises(GlobalGovernanceError, match="revision changed"):
        layer.approve_aggregate_projection(
            aggregate_id="architecture-patterns",
            expected_source_revision="stale-revision",
            actor_id="founder-1",
            actor_type="founder",
        )


def test_aggregate_projection_requires_authoritative_approval_and_honors_revocation(tmp_path: Path) -> None:
    writer = _approved_registry(tmp_path)
    reader = ProjectRegistry(writer.storage_root, read_only=True)
    layer = reader.get_global_intelligence(min_contributors=3)

    with pytest.raises(GlobalGovernanceError, match="missing, revoked, stale"):
        GraphProjectionBuilder.build_approved_aggregate(
            layer,
            reader,
            aggregate_id="architecture-patterns",
            approval_reference="gapp-not-issued",
        )

    approval_reference = _issue_approval(writer)
    writer.get_global_intelligence(min_contributors=3).revoke_aggregate_projection_approval(
        approval_reference=approval_reference,
        actor_id="governor-1",
        actor_type="governor",
        rationale="Revoke test approval",
    )
    with pytest.raises(GlobalGovernanceError, match="missing, revoked, stale"):
        GraphProjectionBuilder.build_approved_aggregate(
            layer,
            reader,
            aggregate_id="architecture-patterns",
            approval_reference=approval_reference,
        )


def test_approved_aggregate_projection_is_scoped_deterministic_and_private(tmp_path: Path) -> None:
    writer = _approved_registry(tmp_path)
    approval_reference = _issue_approval(writer)
    reader = ProjectRegistry(writer.storage_root, read_only=True)
    layer = reader.get_global_intelligence(min_contributors=3)

    before = sqlite3.connect(f"{reader.global_db_path.as_uri()}?mode=ro", uri=True)
    before_count = before.execute("SELECT count(*) FROM global_intelligence_contributions").fetchone()[0]
    before.close()

    first = GraphProjectionBuilder.build_approved_aggregate(
        layer,
        reader,
        aggregate_id="architecture-patterns",
        approval_reference=approval_reference,
    )
    second = GraphProjectionBuilder.build_approved_aggregate(
        layer,
        reader,
        aggregate_id="architecture-patterns",
        approval_reference=approval_reference,
    )

    after = sqlite3.connect(f"{reader.global_db_path.as_uri()}?mode=ro", uri=True)
    after_count = after.execute("SELECT count(*) FROM global_intelligence_contributions").fetchone()[0]
    after.close()

    assert first.manifest.scope.kind == ScopeKind.APPROVED_AGGREGATE
    assert first.manifest.scope.aggregate_id == "architecture-patterns"
    assert first.manifest.scope.approval_reference == approval_reference
    assert len(first.nodes) == 1
    assert first.nodes[0].attributes["contributor_count"] == 3
    assert first.manifest.snapshot_id == second.manifest.snapshot_id
    assert first.manifest.content_digest == second.manifest.content_digest
    assert before_count == after_count == 3
    serialized = first.model_dump_json()
    assert "project-0" not in serialized
    assert "project-1" not in serialized
    assert "project-2" not in serialized


def test_aggregate_approval_is_invalidated_by_consent_or_source_revision_change(tmp_path: Path) -> None:
    writer = _approved_registry(tmp_path)
    approval_reference = _issue_approval(writer)
    writer.get_global_intelligence(min_contributors=3).authorize_project_sharing(
        project_id="project-extra",
        actor_id="founder-1",
        actor_type="founder",
    )
    writer.register_project("project-extra", tmp_path / "root-extra")

    reader = ProjectRegistry(writer.storage_root, read_only=True)
    layer = reader.get_global_intelligence(min_contributors=3)
    with pytest.raises(GlobalGovernanceError, match="missing, revoked, stale"):
        GraphProjectionBuilder.build_approved_aggregate(
            layer,
            reader,
            aggregate_id="architecture-patterns",
            approval_reference=approval_reference,
        )


def test_aggregate_projection_rejects_revoked_consent_even_if_pattern_row_is_stale(tmp_path: Path) -> None:
    writer = _approved_registry(tmp_path)
    approval_reference = _issue_approval(writer)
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
            approval_reference=approval_reference,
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
            approval_reference="gapp-not-issued",
        )

    readonly_layer = readonly_registry.get_global_intelligence(min_contributors=3)
    with pytest.raises(ValueError, match="must share the same global database"):
        GraphProjectionBuilder.build_approved_aggregate(
            readonly_layer,
            ProjectRegistry(tmp_path / "other-storage", read_only=True),
            aggregate_id="architecture-patterns",
            approval_reference="gapp-not-issued",
        )


def test_aggregate_approval_event_history_is_append_only(tmp_path: Path) -> None:
    writer = _approved_registry(tmp_path)
    approval_reference = _issue_approval(writer)
    writer.get_global_intelligence(min_contributors=3).revoke_aggregate_projection_approval(
        approval_reference=approval_reference,
        actor_id="governor-1",
        actor_type="governor",
        rationale="Lifecycle audit test",
    )

    with sqlite3.connect(writer.global_db_path) as conn:
        events = conn.execute(
            "SELECT event_type FROM global_aggregate_approval_events WHERE approval_reference = ? ORDER BY created_at",
            (approval_reference,),
        ).fetchall()
        assert [row[0] for row in events] == ["APPROVED", "REVOKED"]
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            conn.execute(
                "DELETE FROM global_aggregate_approval_events WHERE approval_reference = ?",
                (approval_reference,),
            )
