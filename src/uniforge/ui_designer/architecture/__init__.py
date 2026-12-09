"""Architecture package for UniUiDesigner 1.0."""

from uniforge.ui_designer.architecture.layers import (
    CANONICAL_LAYERS,
    CanonicalLayerRegistry,
    get_layer_definition,
    list_canonical_layers,
)

__all__ = [
    "CANONICAL_LAYERS",
    "CanonicalLayerRegistry",
    "get_layer_definition",
    "list_canonical_layers",
]
