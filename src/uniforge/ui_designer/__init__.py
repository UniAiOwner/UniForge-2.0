"""Backward-compatibility shim forwarding `uniforge.ui_designer` to standalone `ui_designer`."""

from __future__ import annotations

import sys
from pathlib import Path

_PKG_SRC = Path(__file__).resolve().parents[3] / "packages" / "ui_designer" / "src"
if _PKG_SRC.is_dir() and str(_PKG_SRC) not in sys.path:
    sys.path.insert(0, str(_PKG_SRC))

import ui_designer as _ui_designer  # noqa: E402
from ui_designer import UniDesignContract, UniUiDesigner  # noqa: E402

__path__ = list(_ui_designer.__path__)
__all__ = ["UniDesignContract", "UniUiDesigner"]
