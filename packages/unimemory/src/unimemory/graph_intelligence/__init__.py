"""Uni-GIF: read-only graph intelligence contracts and projection primitives."""

from unimemory.graph_intelligence.projection.builder import GraphProjectionBuilder

from unimemory.graph_intelligence.contracts import (
    GRAPH_SCHEMA_VERSION,
    EvidenceReference,
    GraphEdge,
    GraphNode,
    GraphProjection,
    GraphProjectionSpec,
    GraphSnapshotManifest,
    ProjectionScope,
    ScopeKind,
    SnapshotStatus,
    TemporalSelector,
    projection_content_digest,
    stable_edge_id,
    stable_node_id,
    stable_snapshot_id,
)

__all__ = [
    "GRAPH_SCHEMA_VERSION",
    "GraphProjectionBuilder",
    "EvidenceReference",
    "GraphEdge",
    "GraphNode",
    "GraphProjection",
    "GraphProjectionSpec",
    "GraphSnapshotManifest",
    "ProjectionScope",
    "ScopeKind",
    "SnapshotStatus",
    "TemporalSelector",
    "projection_content_digest",
    "stable_edge_id",
    "stable_node_id",
    "stable_snapshot_id",
]
