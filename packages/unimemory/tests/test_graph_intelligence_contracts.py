from __future__ import annotations

import pytest
from pydantic import ValidationError

from unimemory.graph_intelligence.contracts import (
    EvidenceReference,
    GraphEdge,
    GraphNode,
    GraphProjection,
    GraphSnapshotManifest,
    ProjectionScope,
    ScopeKind,
    SnapshotStatus,
    TemporalSelector,
    projection_content_digest,
    stable_edge_id,
    stable_node_id,
)


def _scope() -> ProjectionScope:
    return ProjectionScope(kind=ScopeKind.PROJECT, project_id="unimemory")


def _evidence() -> EvidenceReference:
    return EvidenceReference(
        source_kind="SEMANTIC_FACT",
        source_id="fact-1",
        provenance="unit-test",
        authority="system",
    )


def test_scope_contract_rejects_implicit_cross_project_union() -> None:
    with pytest.raises(ValidationError):
        ProjectionScope(kind=ScopeKind.PROJECT, project_id="alpha", project_ids=("beta",))
    with pytest.raises(ValidationError):
        ProjectionScope(
            kind=ScopeKind.APPROVED_AGGREGATE,
            aggregate_id="agg-1",
            project_ids=("alpha", "beta"),
        )


def test_scope_contract_requires_explicit_aggregate_approval() -> None:
    scope = ProjectionScope(
        kind=ScopeKind.APPROVED_AGGREGATE,
        aggregate_id="agg-1",
        project_ids=("alpha", "beta"),
        approval_reference="upis-approval-17",
    )
    assert scope.kind == ScopeKind.APPROVED_AGGREGATE


def test_stable_ids_are_scoped_and_display_name_independent() -> None:
    scope = _scope()
    other_scope = ProjectionScope(kind=ScopeKind.PROJECT, project_id="other")
    first = stable_node_id(scope, "module", "UniMemory")
    assert first == stable_node_id(scope, "MODULE", "unimemory")
    assert first != stable_node_id(other_scope, "MODULE", "unimemory")
    assert stable_edge_id(scope, "fact-1") == stable_edge_id(scope, "fact-1")
    assert stable_edge_id(scope, "fact-1") != stable_edge_id(scope, "fact-2")


def test_projection_integrity_checks_scope_and_edge_endpoints() -> None:
    scope = _scope()
    node_a = GraphNode(
        node_id=stable_node_id(scope, "MODULE", "A"),
        scope=scope,
        node_type="MODULE",
        canonical_key="A",
        display_name="Module A",
        evidence=(_evidence(),),
    )
    node_b = GraphNode(
        node_id=stable_node_id(scope, "MODULE", "B"),
        scope=scope,
        node_type="MODULE",
        canonical_key="B",
        display_name="Module B",
        evidence=(_evidence(),),
    )
    edge = GraphEdge(
        edge_id=stable_edge_id(scope, "fact-1"),
        scope=scope,
        source_node_id=node_a.node_id,
        target_node_id=node_b.node_id,
        predicate="DEPENDS_ON",
        fact_id="fact-1",
        valid_from="2026-01-01T00:00:00Z",
        provenance="unit-test",
        authority="system",
        evidence=(_evidence(),),
    )
    nodes = (node_a, node_b)
    edges = (edge,)
    digest = projection_content_digest(nodes, edges)
    manifest = GraphSnapshotManifest(
        snapshot_id="snap-test",
        source_revision="db-rev-1",
        scope=scope,
        temporal=TemporalSelector(),
        node_count=2,
        edge_count=1,
        content_digest=digest,
        status=SnapshotStatus.COMPLETE,
    )
    projection = GraphProjection(manifest=manifest, nodes=nodes, edges=edges)
    assert projection.manifest.content_digest == digest

    with pytest.raises(ValidationError):
        GraphProjection(manifest=manifest, nodes=(node_a,), edges=edges)


def test_projection_digest_is_order_independent() -> None:
    scope = _scope()
    nodes = tuple(
        GraphNode(
            node_id=stable_node_id(scope, "ENTITY", key),
            scope=scope,
            canonical_key=key,
            display_name=key,
        )
        for key in ("A", "B")
    )
    assert projection_content_digest(nodes, ()) == projection_content_digest(tuple(reversed(nodes)), ())
