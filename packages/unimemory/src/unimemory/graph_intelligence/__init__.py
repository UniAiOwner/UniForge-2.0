"""Uni-GIF: read-only graph intelligence contracts and projection primitives."""

from unimemory.graph_intelligence.projection import GraphProjectionBuilder, GraphSnapshotStore
from unimemory.graph_intelligence.projection.aggregate import ApprovedAggregateProjectionBuilder
from unimemory.graph_intelligence.engines import (
    DeterministicGraphEngine,
    EngineCapabilityRegistry,
    IsolatedWorkerManager,
    WorkerExecutionError,
)
from unimemory.graph_intelligence.temporal import (
    GraphitiPatternAdapter,
    TGNTemporalAdapter,
    TemporalRuleReasoner,
    reconstruct_historical_graph,
    run_temporal_comparison,
)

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
    "ApprovedAggregateProjectionBuilder",
    "DeterministicGraphEngine",
    "EngineCapabilityRegistry",
    "GraphSnapshotStore",
    "GraphitiPatternAdapter",
    "IsolatedWorkerManager",
    "TGNTemporalAdapter",
    "TemporalRuleReasoner",
    "WorkerExecutionError",
    "reconstruct_historical_graph",
    "run_temporal_comparison",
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
