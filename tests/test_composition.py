"""Unit tests for UniForge Composition Layer."""

from __future__ import annotations

import pytest

from uniforge.composition import (
    build_composed_host_actions,
    verify_code_gate_with_univerify,
    wire_execution_verification_bridge,
)


def test_wire_and_build_composed_host_actions() -> None:
    handler = wire_execution_verification_bridge()
    assert callable(handler)
    actions = build_composed_host_actions()
    assert len(actions) == 13


def test_verify_code_gate_with_univerify_validates_inputs() -> None:
    bad_args: dict[str, object] = {"code_text": 123}
    with pytest.raises(TypeError):
        verify_code_gate_with_univerify(bad_args)

    summary = verify_code_gate_with_univerify(
        {"code_text": "def add(a: int, b: int) -> int:\n    return a + b\n", "filename": "math_ops.py"}
    )
    assert isinstance(summary, str)
    assert len(summary) > 0
