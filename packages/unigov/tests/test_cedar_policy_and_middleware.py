"""Tests for Cedar Policy-as-Code adapter and FastMCP + DBOS middleware pipeline."""

from pathlib import Path

from unigov.cedar_policy import (
    AuthorizationRequest,
    PolicyEffect,
    PolicyRule,
    evaluate_tool_authorization,
    probe_cedar_engine,
)
from unigov.invocation_middleware import (
    InvocationContext,
    InvocationMiddlewarePipeline,
    StepCheckpointStore,
)


def test_cedar_forbid_overrides_permit_and_default_deny() -> None:
    probe = probe_cedar_engine()
    assert probe.mode in {"cedarpy", "deterministic_python_fallback"}

    rules = [
        PolicyRule(rule_id="allow-read", effect=PolicyEffect.PERMIT, actions=["read_*"]),
        PolicyRule(rule_id="forbid-secrets", effect=PolicyEffect.FORBID, resources=["*.env"]),
    ]

    ok = evaluate_tool_authorization(
        AuthorizationRequest(principal="agent-1", action="read_file", resource="src/app.py"),
        rules,
    )
    assert ok.allowed is True

    denied_forbid = evaluate_tool_authorization(
        AuthorizationRequest(principal="agent-1", action="read_file", resource=".env"),
        rules,
    )
    assert denied_forbid.allowed is False
    assert "FORBID_OVERRIDE" in denied_forbid.reason

    denied_default = evaluate_tool_authorization(
        AuthorizationRequest(principal="agent-1", action="write_file", resource="src/app.py"),
        rules,
    )
    assert denied_default.allowed is False
    assert denied_default.reason == "DEFAULT_DENY_NO_MATCHING_PERMIT"


def test_middleware_pipeline_policy_gate_and_checkpoint_resume(tmp_path: Path) -> None:
    store = StepCheckpointStore(tmp_path / "state.db")
    rules = [
        PolicyRule(
            rule_id="allow-verified",
            effect=PolicyEffect.PERMIT,
            actions=["run_step"],
            required_context={"approved": True},
        )
    ]
    pipeline = InvocationMiddlewarePipeline(policy_rules=rules, checkpoint_store=store)

    calls = 0

    def _handler(ctx: InvocationContext) -> dict:
        nonlocal calls
        calls += 1
        return {"ok": True, "step": ctx.step_key}

    blocked = pipeline.execute(
        InvocationContext(
            principal="agent-1",
            action="run_step",
            resource="repo",
            auth_context={"approved": False},
            workflow_id="wf-1",
            step_key="step-1",
        ),
        _handler,
    )
    assert blocked.allowed is False
    assert calls == 0

    first = pipeline.execute(
        InvocationContext(
            principal="agent-1",
            action="run_step",
            resource="repo",
            auth_context={"approved": True},
            workflow_id="wf-1",
            step_key="step-1",
        ),
        _handler,
    )
    assert first.allowed is True
    assert first.from_checkpoint is False
    assert calls == 1

    resumed = pipeline.execute(
        InvocationContext(
            principal="agent-1",
            action="run_step",
            resource="repo",
            auth_context={"approved": True},
            workflow_id="wf-1",
            step_key="step-1",
        ),
        _handler,
    )
    assert resumed.allowed is True
    assert resumed.from_checkpoint is True
    assert resumed.result == {"ok": True, "step": "step-1"}
    assert calls == 1
