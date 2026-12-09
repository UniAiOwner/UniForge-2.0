"""WS-03: Android Build and Install Verification Gate."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path
from typing import Callable, List, Optional

from uniforge.ui_designer.verification.models import (
    BuildGateResult,
    BuildGateStatus,
    RuntimeEnvironmentReport,
)

BuildRunner = Callable[[List[str], Path, int], tuple[int, str, str]]


def _default_build_runner(cmd: List[str], cwd: Path, timeout: int = 300) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout, check=False)
        return proc.returncode, proc.stdout, proc.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, "", str(exc)


class AndroidBuildGate:
    """Executes Gradle build & ADB install only when real prerequisites exist."""

    def __init__(self, runner: BuildRunner = _default_build_runner) -> None:
        self._run = runner

    def verify_build(
        self,
        project_path: Path,
        env: RuntimeEnvironmentReport,
        *,
        task: str = ":app:assembleDebug",
        device_serial: Optional[str] = None,
    ) -> BuildGateResult:
        root = Path(project_path).resolve()
        if not root.is_dir():
            return BuildGateResult(
                status=BuildGateStatus.BUILD_BLOCKED_ENVIRONMENT,
                project_path=str(root),
                details=f"Project directory does not exist: {root}",
            )

        has_gradle_files = (root / "build.gradle.kts").is_file() or (root / "build.gradle").is_file()
        if not has_gradle_files:
            return BuildGateResult(
                status=BuildGateStatus.BUILD_NOT_APPLICABLE,
                project_path=str(root),
                details="No build.gradle(.kts) found; project is source-only (EXISTING mode).",
                limitations=["Gradle build skipped because project has no Gradle build scripts."],
            )

        gradlew = root / "gradlew"
        wrapper_jar = root / "gradle" / "wrapper" / "gradle-wrapper.jar"
        cmd: Optional[List[str]] = None
        if gradlew.is_file() and wrapper_jar.is_file():
            cmd = [str(gradlew), task]
        elif env.gradle_available:
            cmd = ["gradle", task]

        if cmd is None or not env.java_available:
            return BuildGateResult(
                status=BuildGateStatus.BUILD_BLOCKED_TOOLING,
                project_path=str(root),
                gradlew_path=str(gradlew) if gradlew.is_file() else None,
                details="Gradle/gradle-wrapper.jar or JDK unavailable; compilation remains UNVERIFIED.",
                limitations=["Gradle compilation could not run locally."],
            )

        rc, out, err = self._run(cmd, root, 300)
        if rc != 0:
            snippet = (err or out).strip().splitlines()[-5:]
            return BuildGateResult(
                status=BuildGateStatus.BUILD_FAIL,
                project_path=str(root),
                gradlew_path=str(gradlew) if gradlew.is_file() else None,
                exit_code=rc,
                details=f"Gradle task '{task}' failed (exit={rc}): {' | '.join(snippet)}",
            )

        apks = sorted(root.glob("app/build/outputs/apk/**/*.apk"))
        if not apks:
            return BuildGateResult(
                status=BuildGateStatus.BUILD_FAIL,
                project_path=str(root),
                gradlew_path=str(gradlew) if gradlew.is_file() else None,
                exit_code=0,
                details="Gradle exited 0 but no output APK artifact was produced.",
            )

        apk = apks[0]
        apk_sha = hashlib.sha256(apk.read_bytes()).hexdigest()[:16]
        installed_dev: Optional[str] = None
        if device_serial and env.adb_path:
            irc, _iout, ierr = self._run([env.adb_path, "-s", device_serial, "install", "-r", str(apk)], root, 120)
            if irc != 0:
                return BuildGateResult(
                    status=BuildGateStatus.BUILD_FAIL,
                    project_path=str(root),
                    apk_path=str(apk),
                    apk_sha256=apk_sha,
                    exit_code=irc,
                    details=f"APK built but ADB install failed on {device_serial}: {ierr.strip()}",
                )
            installed_dev = device_serial

        return BuildGateResult(
            status=BuildGateStatus.BUILD_PASS,
            project_path=str(root),
            gradlew_path=str(gradlew) if gradlew.is_file() else None,
            apk_path=str(apk),
            apk_sha256=apk_sha,
            installed_on_device=installed_dev,
            exit_code=0,
            details=f"Gradle task '{task}' passed (APK sha256={apk_sha}).",
        )
