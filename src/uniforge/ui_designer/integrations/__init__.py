"""P6 UniForge Ecosystem Integration Package."""

from uniforge.ui_designer.integrations.adapters import (
    DeliberationAdapter,
    ScreenStudioAdapter,
    SovereignTriadAdapter,
    UniBusAdapter,
    UniExecAdapter,
    UniGovAdapter,
    UniMemoryAdapter,
    UniReviewAdapter,
    UniSkillAdapter,
    UniVerifyAdapter,
    UniWatchAdapter,
)
from uniforge.ui_designer.integrations.contracts import (
    IntegrationCapability,
    IntegrationRequest,
    IntegrationResponse,
    PillarAdapter,
    PillarOperationalState,
    WorkflowExecutionReport,
    WorkflowStageRecord,
    WorkflowStageStatus,
)
from uniforge.ui_designer.integrations.errors import IntegrationErrorCode, is_retryable_error
from uniforge.ui_designer.integrations.orchestrator import (
    EcosystemWorkflowOrchestrator,
    IntegrationOrchestrator,
)
from uniforge.ui_designer.integrations.registry import IntegrationRegistry


def build_default_integration_registry() -> IntegrationRegistry:
    """Register all 11 UniForge ecosystem adapters with honest capability probing."""
    reg = IntegrationRegistry()
    for adapter in (
        UniGovAdapter(),
        UniSkillAdapter(),
        UniMemoryAdapter(),
        UniVerifyAdapter(),
        UniExecAdapter(),
        UniBusAdapter(),
        UniWatchAdapter(),
        SovereignTriadAdapter(),
        DeliberationAdapter(),
        UniReviewAdapter(),
        ScreenStudioAdapter(),
    ):
        reg.register(adapter)
    return reg


__all__ = [
    "DeliberationAdapter",
    "EcosystemWorkflowOrchestrator",
    "IntegrationCapability",
    "IntegrationErrorCode",
    "IntegrationOrchestrator",
    "IntegrationRegistry",
    "IntegrationRequest",
    "IntegrationResponse",
    "PillarAdapter",
    "PillarOperationalState",
    "ScreenStudioAdapter",
    "SovereignTriadAdapter",
    "UniBusAdapter",
    "UniExecAdapter",
    "UniGovAdapter",
    "UniMemoryAdapter",
    "UniReviewAdapter",
    "UniSkillAdapter",
    "UniVerifyAdapter",
    "UniWatchAdapter",
    "WorkflowExecutionReport",
    "WorkflowStageRecord",
    "WorkflowStageStatus",
    "build_default_integration_registry",
    "is_retryable_error",
]
