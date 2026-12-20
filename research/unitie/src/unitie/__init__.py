"""UniTIE (Temporal Intelligence & Evolution) — ADR-authorized incubation package."""

from unitie.contracts import (
    ArtifactKind,
    ArtifactRef,
    CausalHypothesis,
    CurrentSystemModel,
    EngineeringRecommendation,
    EvidenceRef,
    EvolutionSignal,
    Forecast,
    ForecastOutcome,
    GovernanceReadPort,
    MemoryReadPort,
    SandboxExecPort,
    ScenarioResult,
    ScenarioSpec,
    TemporalEdge,
    TemporalSystemSnapshot,
)
from unitie.history import HistoryIngestReport, ingest_git_history
from unitie.ledger import TemporalEvidenceLedger
from unitie.redaction import hash_author_identity, scrub_sensitive_text

__all__ = [
    "ArtifactKind",
    "ArtifactRef",
    "CausalHypothesis",
    "CurrentSystemModel",
    "EngineeringRecommendation",
    "EvidenceRef",
    "EvolutionSignal",
    "Forecast",
    "ForecastOutcome",
    "GovernanceReadPort",
    "HistoryIngestReport",
    "MemoryReadPort",
    "SandboxExecPort",
    "ScenarioResult",
    "ScenarioSpec",
    "TemporalEdge",
    "TemporalEvidenceLedger",
    "TemporalSystemSnapshot",
    "hash_author_identity",
    "ingest_git_history",
    "scrub_sensitive_text",
]
