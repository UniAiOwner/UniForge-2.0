"""Deterministic WCAG 2.2 color luminance, contrast ratio, and auto-heal engine."""

from __future__ import annotations

import math
import re
from typing import Tuple

_HEX6_RE = re.compile(r"[0-9a-fA-F]{6}")


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    if not isinstance(hex_color, str):
        raise ValueError(f"Invalid hex color type: {type(hex_color).__name__}")
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(ch * 2 for ch in cleaned)
    if len(cleaned) != 6 or not _HEX6_RE.fullmatch(cleaned):
        raise ValueError(f"Invalid hex color: {hex_color}")
    return int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16)


def _rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, r)):02X}{max(0, min(255, g)):02X}{max(0, min(255, b)):02X}"


def relative_luminance(hex_color: str) -> float:
    """Compute WCAG 2.2 relative luminance in [0.0, 1.0]."""
    r, g, b = _hex_to_rgb(hex_color)
    channels = []
    for c in (r / 255.0, g / 255.0, b / 255.0):
        channels.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    """Compute WCAG 2.2 contrast ratio between foreground and background hex colors."""
    l1 = relative_luminance(fg_hex)
    l2 = relative_luminance(bg_hex)
    lighter, darker = max(l1, l2), min(l1, l2)
    return round((lighter + 0.05) / (darker + 0.05), 2)


def ensure_contrast(fg_hex: str, bg_hex: str, min_ratio: float = 4.5) -> str:
    """Adjust foreground brightness deterministically until contrast_ratio >= min_ratio."""
    if isinstance(min_ratio, bool) or not isinstance(min_ratio, (int, float)) or not math.isfinite(float(min_ratio)):
        raise ValueError("min_ratio must be a finite number")
    if float(min_ratio) < 1.0 or float(min_ratio) > 21.0:
        raise ValueError("min_ratio must be between 1.0 and 21.0")
    if contrast_ratio(fg_hex, bg_hex) >= min_ratio:
        return fg_hex.upper()
    bg_lum = relative_luminance(bg_hex)
    r, g, b = _hex_to_rgb(fg_hex)
    # Darken on light backgrounds, lighten on dark backgrounds
    step_toward = (0, 0, 0) if bg_lum > 0.4 else (255, 255, 255)
    for step in range(1, 26):
        t = step / 25.0
        nr = int(round(r + (step_toward[0] - r) * t))
        ng = int(round(g + (step_toward[1] - g) * t))
        nb = int(round(b + (step_toward[2] - b) * t))
        candidate = _rgb_to_hex(nr, ng, nb)
        if contrast_ratio(candidate, bg_hex) >= min_ratio:
            return candidate
    return "#0F172A" if bg_lum > 0.4 else "#F8FAFC"
