"""Graph Intelligence Engines (P3 Contracts, Registry & Deterministic Adapter)."""

from unimemory.graph_intelligence.engines.contracts import (
    EngineCapability,
    EngineTaskKind,
    ExecutionPolicy,
    IntelligenceRequest,
    IntelligenceResult,
    PredictionCandidate,
    WorkerHealthStatus,
)
from unimemory.graph_intelligence.engines.deterministic import DeterministicGraphEngine
from unimemory.graph_intelligence.engines.registry import (
    CompatibilityError,
    EngineCapabilityRegistry,
    validate_request_compatibility,
)
from unimemory.graph_intelligence.engines.worker_manager import (
    IsolatedWorkerManager,
    WorkerExecutionError,
)
from unimemory.graph_intelligence.engines.worker_protocol import (
    WorkerMethod,
    WorkerRequest,
    WorkerResponse,
)

__all__ = [
    "CompatibilityError",
    "DeterministicGraphEngine",
    "EngineCapability",
    "EngineCapabilityRegistry",
    "EngineTaskKind",
    "ExecutionPolicy",
    "IntelligenceRequest",
    "IntelligenceResult",
    "IsolatedWorkerManager",
    "PredictionCandidate",
    "WorkerExecutionError",
    "WorkerHealthStatus",
    "WorkerMethod",
    "WorkerRequest",
    "WorkerResponse",
    "validate_request_compatibility",
]
