"""Design system package for UniUiDesigner 1.0."""

from ui_designer.design_system.color_engine import (
    contrast_ratio,
    ensure_contrast,
    relative_luminance,
)
from ui_designer.design_system.dtcg_codec import (
    DTCGDocument,
    DTCGToken,
    compile_dtcg_to_compose_kotlin,
    export_dtcg_json,
    parse_dtcg_json,
)
from ui_designer.design_system.smoothness_budget import (
    FramePacingResult,
    SmoothnessBudgetSpec,
    SmoothnessGateViolation,
    decide_loading_indicator,
    evaluate_frame_pacing,
    evaluate_pagination,
    evaluate_touch_feedback,
)

__all__ = [
    "DTCGDocument",
    "DTCGToken",
    "FramePacingResult",
    "SmoothnessBudgetSpec",
    "SmoothnessGateViolation",
    "compile_dtcg_to_compose_kotlin",
    "contrast_ratio",
    "decide_loading_indicator",
    "ensure_contrast",
    "evaluate_frame_pacing",
    "evaluate_pagination",
    "evaluate_touch_feedback",
    "export_dtcg_json",
    "parse_dtcg_json",
    "relative_luminance",
]
