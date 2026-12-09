"""UniUiDesigner P11: Visual Intelligence & Design Refinement Engine."""

from uniforge.ui_designer.visual_intelligence.accessibility import VisualAccessibilityAnalyzer
from uniforge.ui_designer.visual_intelligence.design_mapping import VisualDesignMapper
from uniforge.ui_designer.visual_intelligence.evaluation import VisualQualityEvaluator
from uniforge.ui_designer.visual_intelligence.ingestion import VisualIngestionEngine, VisualIngestionError
from uniforge.ui_designer.visual_intelligence.models import (
    BoundingBox,
    DesignTokenMapping,
    RefinementExecutionResult,
    RefinementProposal,
    VerificationScope,
    VisualAnalysisRequest,
    VisualAssetMetadata,
    VisualCertificationRecord,
    VisualComparisonReport,
    VisualComparisonRequest,
    VisualDocument,
    VisualElement,
    VisualElementRole,
    VisualFinding,
    VisualFindingCategory,
    VisualInput,
    VisualQualityReport,
    VisualRegion,
    VisualSourceKind,
)
from uniforge.ui_designer.visual_intelligence.refinement import RefinementEngine
from uniforge.ui_designer.visual_intelligence.regression import VisualRegressionEngine
from uniforge.ui_designer.visual_intelligence.structure import VisualStructureExtractor

__all__ = [
    "BoundingBox",
    "DesignTokenMapping",
    "RefinementEngine",
    "RefinementExecutionResult",
    "RefinementProposal",
    "VerificationScope",
    "VisualAccessibilityAnalyzer",
    "VisualAnalysisRequest",
    "VisualAssetMetadata",
    "VisualCertificationRecord",
    "VisualComparisonReport",
    "VisualComparisonRequest",
    "VisualDesignMapper",
    "VisualDocument",
    "VisualElement",
    "VisualElementRole",
    "VisualFinding",
    "VisualFindingCategory",
    "VisualIngestionEngine",
    "VisualIngestionError",
    "VisualInput",
    "VisualQualityEvaluator",
    "VisualQualityReport",
    "VisualRegion",
    "VisualRegressionEngine",
    "VisualSourceKind",
    "VisualStructureExtractor",
]
