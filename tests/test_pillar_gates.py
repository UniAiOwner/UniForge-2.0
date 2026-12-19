"""Automated enforcement of UniForge Pillar Qualification Gates (11 + N)."""

from __future__ import annotations

import ast
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGES_DIR = REPO_ROOT / "packages"
CI_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "monorepo-ci.yml"

# Legacy flat-layout packages predating src/<pkg>/ + README.md standardization
_LEGACY_FLAT_PACKAGES = {"deliberation", "triad"}


def _iter_pillar_dirs() -> list[Path]:
    return sorted(
        p for p in PACKAGES_DIR.iterdir()
        if p.is_dir() and not p.name.startswith((".", "_"))
    )


def test_all_pillars_have_required_package_structure() -> None:
    pillars = _iter_pillar_dirs()
    assert len(pillars) >= 11, f"Expected >= 11 pillars, found {[p.name for p in pillars]}"

    for pkg_dir in pillars:
        assert (pkg_dir / "pyproject.toml").is_file(), f"{pkg_dir.name}: missing pyproject.toml"
        tests_dir = pkg_dir / "tests"
        assert tests_dir.is_dir(), f"{pkg_dir.name}: missing tests/ directory"
        assert list(tests_dir.rglob("test_*.py")), f"{pkg_dir.name}: no test_*.py files in tests/"

        if pkg_dir.name not in _LEGACY_FLAT_PACKAGES:
            assert (pkg_dir / "README.md").is_file(), f"{pkg_dir.name}: missing README.md"
            src_pkg = pkg_dir / "src" / pkg_dir.name
            assert src_pkg.is_dir(), f"{pkg_dir.name}: missing src/{pkg_dir.name}/"


def test_gate3_zero_uniforge_imports_in_pillar_sources() -> None:
    violations: list[str] = []
    for pkg_dir in _iter_pillar_dirs():
        src_root = pkg_dir / "src" if (pkg_dir / "src").is_dir() else pkg_dir
        for py_file in sorted(src_root.rglob("*.py")):
            rel = py_file.relative_to(REPO_ROOT)
            if "tests" in rel.parts or py_file.name.startswith("test_"):
                continue
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(rel))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name == "uniforge" or alias.name.startswith("uniforge."):
                            violations.append(f"{rel}:{node.lineno}: import {alias.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    if node.module == "uniforge" or node.module.startswith("uniforge."):
                        violations.append(f"{rel}:{node.lineno}: from {node.module} import ...")
    assert not violations, "Gate 3 violation (uniforge import in pillar):\n" + "\n".join(violations)


def test_gate7_ci_workflow_discovers_all_pillars() -> None:
    text = CI_WORKFLOW.read_text(encoding="utf-8")
    uses_dynamic_install = "for pkg in packages/*" in text or "packages/*/" in text
    if uses_dynamic_install:
        assert "packages/*" in text
        return
    for pkg_dir in _iter_pillar_dirs():
        assert f"packages/{pkg_dir.name}" in text, f"{pkg_dir.name} missing from monorepo-ci.yml"
