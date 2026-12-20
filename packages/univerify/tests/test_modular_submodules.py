"""Contract tests for modularized univerify artifact and execution submodules."""
from __future__ import annotations

from pathlib import Path

from univerify.artifact_checks import (
    evaluate_test_evidence,
    inspect_expected_artifacts,
    inspect_protected_paths,
)
from univerify.artifact_models import (
    ArtifactExpectation,
    ArtifactOperation,
    ArtifactVerificationVerdict,
    TrustedTaskExpectationSpec,
)
from univerify.artifact_verifier import verify_execution_artifacts
from univerify.execution.uniexec_adapter import UniExecAdapter
from univerify.execution.uniexec_helpers import (
    build_execution_request,
    build_pytest_script,
    compute_workspace_digest,
    parse_junit_xml,
)


def test_artifact_submodules_contracts(tmp_path: Path) -> None:
    target = tmp_path / "hello.py"
    target.write_text("def greet() -> str:\n    return 'hi'\n", encoding="utf-8")

    spec = TrustedTaskExpectationSpec(
        task_id="t-1",
        authorized_by="unigov",
        expected_artifacts=[
            ArtifactExpectation(relative_path="hello.py", expected_operation=ArtifactOperation.CREATED)
        ],
    )
    records, identities, violations, reasons, seen, partial = inspect_expected_artifacts(
        ws_root=tmp_path,
        task_spec=spec,
        exec_id="exec-1",
        task_id="t-1",
        ws_id="ws-1",
        now_iso="2026-12-20T00:00:00+00:00",
    )
    assert len(records) == 1
    assert records[0].verification_status == ArtifactVerificationVerdict.VERIFIED
    assert len(identities) == 1
    assert not violations
    assert not reasons
    assert "hello.py" in seen
    assert partial is False

    prot_records, prot_reasons = inspect_protected_paths(
        ws_root=tmp_path,
        task_spec=spec,
        seen_paths=seen,
        exec_id="exec-1",
        task_id="t-1",
        ws_id="ws-1",
        now_iso="2026-12-20T00:00:00+00:00",
    )
    assert prot_records == []
    assert prot_reasons == []

    l4, t_status, refs, req_flag, t_reasons = evaluate_test_evidence(
        test_evidence=None,
        test_exemption=None,
        exec_id="exec-1",
        ws_id="ws-1",
        bundle_digest="abc",
    )
    assert l4 is None
    assert t_status == "INCOMPLETE"
    assert refs == []
    assert req_flag is True
    assert t_reasons
    assert callable(verify_execution_artifacts)


def test_uniexec_helpers_contracts(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    digest = compute_workspace_digest(tmp_path)
    assert len(digest) == 64

    total, passed, failed, errors, msgs, err = parse_junit_xml(
        '<testsuite tests="2" failures="0" errors="0" skipped="0"></testsuite>'
    )
    assert (total, passed, failed, errors, msgs, err) == (2, 2, 0, 0, [], None)

    script = build_pytest_script(tmp_path, tmp_path / "a.py")
    assert "junit.xml" in script
    req = build_execution_request("print(1)", "task-1", 5.0)
    assert req.task_id == "task-1"
    assert hasattr(UniExecAdapter, "_build_backend")
