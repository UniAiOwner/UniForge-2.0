"""ADB device QA and UIAutomator XML audit helpers for UniForge AndroidEngine."""

from __future__ import annotations

import re
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Callable, List, Optional

from uniforge.android_engine_models import AdbQaReport, ToolchainInfo, UiAuditReport

_ANDROID_PACKAGE_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$")


def adb_devices(adb_path: Optional[str]) -> List[str]:
    if not adb_path:
        return []
    proc = subprocess.run([adb_path, "devices"], capture_output=True, text=True, timeout=10)
    devices: List[str] = []
    for line in proc.stdout.splitlines()[1:]:
        parts = line.strip().split()
        if len(parts) >= 2 and parts[1] == "device":
            devices.append(parts[0])
    return devices


def audit_uiautomator_xml(xml_text: str, density_dpi: int = 420) -> tuple[int, List[str], List[str]]:
    """Parse uiautomator XML bounds for <48dp touch targets and overlapping clickable elements."""
    scale = max(density_dpi, 160) / 160.0
    touch_violations: List[str] = []
    overlap_violations: List[str] = []
    clickable_boxes: List[tuple[str, int, int, int, int]] = []
    bounds_re = re.compile(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]")

    root = ET.fromstring(xml_text)
    for node in root.iter("node"):
        if node.attrib.get("clickable") != "true":
            continue
        m = bounds_re.match(node.attrib.get("bounds", ""))
        if not m:
            continue
        x1, y1, x2, y2 = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))
        w_dp = (x2 - x1) / scale
        h_dp = (y2 - y1) / scale
        label = (
            node.attrib.get("resource-id")
            or node.attrib.get("content-desc")
            or node.attrib.get("text")
            or "clickable_node"
        )
        if w_dp < 48.0 or h_dp < 48.0:
            touch_violations.append(f"{label} ({w_dp:.1f}x{h_dp:.1f}dp < 48dp)")
        for prev_label, px1, py1, px2, py2 in clickable_boxes:
            if x1 < px2 and x2 > px1 and y1 < py2 and y2 > py1:
                overlap_violations.append(f"{label} overlaps {prev_label}")
        clickable_boxes.append((label, x1, y1, x2, y2))

    return len(clickable_boxes), touch_violations, overlap_violations


def screencap_and_uiautomator_audit(
    detect_toolchain: Callable[[], ToolchainInfo],
    out_png: Path,
    serial: Optional[str] = None,
) -> UiAuditReport:
    tc = detect_toolchain()
    if not tc.adb_path:
        return UiAuditReport(message="adb binary not found")
    devices = adb_devices(tc.adb_path)
    target_serial = serial or (devices[0] if devices else None)
    if not target_serial:
        return UiAuditReport(message="No online ADB devices connected")

    out_png = Path(out_png).resolve()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    shot_proc = subprocess.run(
        [tc.adb_path, "-s", target_serial, "exec-out", "screencap", "-p"],
        capture_output=True,
        timeout=20,
    )
    if shot_proc.returncode != 0 or not shot_proc.stdout:
        return UiAuditReport(device_serial=target_serial, message="adb screencap failed")
    out_png.write_bytes(shot_proc.stdout)

    dpi_proc = subprocess.run(
        [tc.adb_path, "-s", target_serial, "shell", "wm", "density"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    density_dpi = 420
    m_dpi = re.search(r"(\d+)", dpi_proc.stdout or "")
    if m_dpi:
        density_dpi = int(m_dpi.group(1))

    dump_xml_path = out_png.with_suffix(".xml")
    subprocess.run(
        [tc.adb_path, "-s", target_serial, "shell", "uiautomator", "dump", "/sdcard/window_dump.xml"],
        capture_output=True,
        timeout=20,
    )
    subprocess.run(
        [tc.adb_path, "-s", target_serial, "pull", "/sdcard/window_dump.xml", str(dump_xml_path)],
        capture_output=True,
        timeout=20,
    )

    clickable_count = 0
    touch_v: List[str] = []
    overlap_v: List[str] = []
    if dump_xml_path.exists():
        clickable_count, touch_v, overlap_v = audit_uiautomator_xml(
            dump_xml_path.read_text(encoding="utf-8", errors="ignore"),
            density_dpi=density_dpi,
        )

    passed = len(touch_v) == 0 and len(overlap_v) == 0
    return UiAuditReport(
        device_serial=target_serial,
        screenshot_path=str(out_png),
        dump_xml_path=str(dump_xml_path) if dump_xml_path.exists() else None,
        density_dpi=density_dpi,
        clickable_count=clickable_count,
        touch_target_violations=touch_v,
        overlap_violations=overlap_v,
        passed=passed,
        message="UI bounds audit passed" if passed else "Touch target or overlap violation detected",
    )


def adb_qa(
    detect_toolchain: Callable[[], ToolchainInfo],
    apk_path: Path,
    package_name: str,
    screenshot_out: Optional[Path] = None,
) -> AdbQaReport:
    if not _ANDROID_PACKAGE_RE.fullmatch(package_name or ""):
        return AdbQaReport(
            apk_path=str(apk_path),
            passed=False,
            message=f"Invalid Android package name: {package_name!r}",
        )
    tc = detect_toolchain()
    if not tc.adb_path:
        return AdbQaReport(apk_path=str(apk_path), message="adb binary not found in ANDROID_HOME/platform-tools")
    devices = adb_devices(tc.adb_path)
    if not devices:
        return AdbQaReport(
            apk_path=str(apk_path),
            message="No online ADB devices connected (connect USB/Wi-Fi or start emulator)",
        )
    serial = devices[0]
    if not apk_path.exists():
        return AdbQaReport(device_serial=serial, apk_path=str(apk_path), message="APK file does not exist")

    inst = subprocess.run(
        [tc.adb_path, "-s", serial, "install", "-r", str(apk_path)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if inst.returncode != 0:
        return AdbQaReport(
            device_serial=serial,
            apk_path=str(apk_path),
            message=f"adb install failed: {inst.stderr or inst.stdout}",
        )

    subprocess.run([tc.adb_path, "-s", serial, "logcat", "-c"], capture_output=True, timeout=10)
    launch = subprocess.run(
        [tc.adb_path, "-s", serial, "shell", "monkey", "-p", package_name, "-c", "android.intent.category.LAUNCHER", "1"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    time.sleep(3)
    logs = subprocess.run([tc.adb_path, "-s", serial, "logcat", "-d"], capture_output=True, text=True, timeout=15)
    crash_lines = [
        ln
        for ln in (logs.stdout or "").splitlines()
        if ("FATAL EXCEPTION" in ln or "ANR in" in ln) and package_name in (logs.stdout or "")
    ]
    launched = launch.returncode == 0
    touch_violations: List[str] = []
    saved_shot: Optional[str] = None
    if screenshot_out is not None and launched:
        ui_audit = screencap_and_uiautomator_audit(detect_toolchain, screenshot_out, serial=serial)
        saved_shot = ui_audit.screenshot_path
        touch_violations = ui_audit.touch_target_violations

    passed = launched and len(crash_lines) == 0
    return AdbQaReport(
        device_serial=serial,
        apk_path=str(apk_path),
        installed=True,
        launched=launched,
        crash_lines=crash_lines[:10],
        screenshot_path=saved_shot,
        touch_target_violations=touch_violations,
        passed=passed,
        message="ADB smoke launch passed with zero fatal crashes" if passed else "Launch or logcat fatal error detected",
    )


__all__ = [
    "adb_devices",
    "adb_qa",
    "audit_uiautomator_xml",
    "screencap_and_uiautomator_audit",
]
