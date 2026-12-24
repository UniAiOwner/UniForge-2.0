"""Characterization/regression tests for trusted-runtime directory symlinks.

These fixtures are synthetic and remain entirely under pytest's tmp_path.
They never traverse or read a real host directory target.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from uniexec.trusted_runtime import generate_runtime_manifest, verify_trusted_runtime


def _build_minimal_runtime(base_dir: Path) -> Path:
    """Build a tiny synthetic runtime using the current interpreter as its Python link."""
    runtime_dir = base_dir / "python-pytest"
    bin_dir = runtime_dir / "runtime" / "bin"
    site_dir = runtime_dir / "runtime" / "lib" / (
        f"python{sys.version_info.major}.{sys.version_info.minor}"
    ) / "site-packages"
    bin_dir.mkdir(parents=True)
    site_dir.mkdir(parents=True)

    py_target = Path(sys.executable).resolve()
    version = subprocess.check_output(
        [
            str(py_target),
            "-c",
            "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}.{sys.version_info[2]}')",
        ],
        text=True,
    ).strip()
    shutil.copy2(py_target, bin_dir / "python")
    (runtime_dir / "runtime" / "pyvenv.cfg").write_text(
        f"home = {py_target.parent}\ninclude-system-site-packages = false\nversion = {version}\n",
        encoding="utf-8",
    )
    (runtime_dir / "requirements.lock").write_text("pytest==9.2.0\n", encoding="utf-8")

    packages = {
        "pytest": "9.2.0",
        "pluggy": "1.7.0",
        "iniconfig": "2.3.1",
        "packaging": "26.3",
        "pygments": "2.21.0",
    }
    for package, package_version in packages.items():
        (site_dir / package).mkdir()
        (site_dir / package / "__init__.py").write_text(
            f"__version__ = {package_version!r}\n", encoding="utf-8"
        )
        dist_info = site_dir / f"{package}-{package_version}.dist-info"
        dist_info.mkdir()
        (dist_info / "METADATA").write_text(
            f"Metadata-Version: 2.1\nName: {package}\nVersion: {package_version}\n",
            encoding="utf-8",
        )
    return runtime_dir


def _site_packages(runtime_dir: Path) -> Path:
    return next((runtime_dir / "runtime" / "lib").glob("python*/site-packages"))


@pytest.mark.parametrize("link_style", ["absolute", "relative"])
def test_external_directory_symlink_is_rejected(tmp_path: Path, link_style: str) -> None:
    runtime_dir = _build_minimal_runtime(tmp_path)
    generate_runtime_manifest(runtime_dir)

    external_dir = tmp_path / "external-target"
    external_dir.mkdir()
    (external_dir / "marker.txt").write_text("synthetic-only\n", encoding="utf-8")
    link = _site_packages(runtime_dir) / "external-package"
    target = (
        external_dir
        if link_style == "absolute"
        else Path("../../../../../external-target")
    )
    link.symlink_to(target, target_is_directory=True)

    result = verify_trusted_runtime(runtime_dir, approved_roots=(tmp_path,))
    assert result.valid is False
    assert result.classification == "INVALID"
    assert result.error_code == "SYMLINK_ESCAPE_DETECTED"


def test_dangling_directory_symlink_is_rejected(tmp_path: Path) -> None:
    runtime_dir = _build_minimal_runtime(tmp_path)
    generate_runtime_manifest(runtime_dir)

    link = _site_packages(runtime_dir) / "dangling-package"
    link.symlink_to(tmp_path / "missing-target", target_is_directory=True)

    result = verify_trusted_runtime(runtime_dir, approved_roots=(tmp_path,))
    assert result.valid is False
    assert result.classification == "INVALID"
    assert result.error_code == "SYMLINK_ESCAPE_DETECTED"


def test_internal_directory_symlink_remains_within_trusted_root(tmp_path: Path) -> None:
    runtime_dir = _build_minimal_runtime(tmp_path)
    site_dir = _site_packages(runtime_dir)
    target_dir = site_dir / "internal-target"
    target_dir.mkdir()
    (target_dir / "marker.txt").write_text("trusted synthetic fixture\n", encoding="utf-8")
    generate_runtime_manifest(runtime_dir)

    link = site_dir / "internal-alias"
    link.symlink_to(target_dir, target_is_directory=True)

    result = verify_trusted_runtime(runtime_dir, approved_roots=(tmp_path,))
    assert result.valid is True
    assert result.classification == "TRUSTED"
