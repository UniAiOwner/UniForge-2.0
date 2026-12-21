"""Roborazzi/Paparazzi Snapshot Engine Detection, Setup, Diff & Verification."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageChops
from rich.console import Console

from .screen_blueprint import ScreenBlueprint, _collect_snapshot_pngs, _find_project_root

console = Console()


def detect_screenshot_engines(project_root: Path) -> Dict[str, Any]:
    """Detect whether Roborazzi and/or Paparazzi are configured in an Android Gradle project."""
    root = Path(project_root).resolve()
    texts: List[str] = []
    toml = root / "gradle" / "libs.versions.toml"
    if toml.exists():
        texts.append(toml.read_text(encoding="utf-8", errors="ignore"))
    for gradle_file in list(root.glob("build.gradle*")) + list(root.glob("*/build.gradle*")):
        texts.append(gradle_file.read_text(encoding="utf-8", errors="ignore"))
    joined = "\n".join(texts).lower()

    has_roborazzi = "io.github.takahirom.roborazzi" in joined or "roborazzi" in joined
    has_paparazzi = "app.cash.paparazzi" in joined or "paparazzi" in joined
    has_robolectric = "org.robolectric" in joined or "robolectric" in joined
    gradlew = root / "gradlew"
    recommended = "roborazzi" if has_roborazzi else ("paparazzi" if has_paparazzi else "ast")

    return {
        "roborazzi": has_roborazzi,
        "paparazzi": has_paparazzi,
        "robolectric": has_robolectric,
        "recommended": recommended,
        "gradlew": str(gradlew) if gradlew.exists() else None,
        "snapshots": [str(p) for p in _collect_snapshot_pngs(root)],
    }


def _resolve_gradle_bin(project_root: Path) -> Optional[str]:
    gradlew = project_root / "gradlew"
    if gradlew.exists():
        return str(gradlew)
    return shutil.which("gradle")


def _find_matching_snapshot_tests(project_root: Path, screen_name: str) -> List[str]:
    """Locate JVM snapshot test classes referencing screen_name for fast --tests filtering."""
    if not screen_name:
        return []
    key = screen_name.replace("Screen", "").strip()
    targets: List[str] = []
    for kt in project_root.rglob("*SnapshotTest.kt"):
        if any(p in {".git", ".gradle", "build"} for p in kt.parts):
            continue
        text = kt.read_text(encoding="utf-8", errors="ignore")
        if screen_name in text or (key and key in text):
            pkg_m = re.search(r"^\s*package\s+([\w.]+)", text, re.MULTILINE)
            cls_m = re.search(r"class\s+(\w+)", text)
            if pkg_m and cls_m:
                targets.append(f"{pkg_m.group(1)}.{cls_m.group(1)}")
    return targets


def _run_gradle_screenshot_task(
    project_root: Path,
    engine: str,
    mode: str = "record",
    screen_name: str = "",
    no_daemon: bool = False,
) -> Tuple[bool, str, List[Path]]:
    """Execute Roborazzi or Paparazzi Gradle task (record or verify) with optional --tests filter."""
    gradle_bin = _resolve_gradle_bin(project_root)
    if not gradle_bin:
        return False, "Gradle wrapper (./gradlew) not found in project root.", []

    eng = engine.lower()
    if eng == "roborazzi":
        task = "recordRoborazziDebug" if mode == "record" else "verifyRoborazziDebug"
    elif eng == "paparazzi":
        task = "recordPaparazziDebug" if mode == "record" else "verifyPaparazziDebug"
    else:
        return False, f"Unsupported Gradle screenshot engine: {engine}", []

    cmd = [gradle_bin, task]
    if no_daemon:
        cmd.append("--no-daemon")
    for test_cls in _find_matching_snapshot_tests(project_root, screen_name):
        cmd.extend(["--tests", test_cls])
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(project_root),
            capture_output=True,
            text=True,
            timeout=300,
        )
        out_text = (proc.stdout or "") + "\n" + (proc.stderr or "")
        snaps = _collect_snapshot_pngs(project_root, screen_name=screen_name)
        return proc.returncode == 0, out_text.strip(), snaps
    except Exception as exc:
        return False, str(exc), []


def diff_screen_images(
    reference_path: Path,
    actual_path: Path,
    diff_out_path: Optional[Path] = None,
    threshold: int = 18,
    normalize_aspect: bool = True,
) -> Dict[str, Any]:
    """Compare two UI images with DPI/aspect normalization and emit a visual diff heatmap PNG."""
    ref_p = Path(reference_path).resolve()
    act_p = Path(actual_path).resolve()
    with Image.open(ref_p) as ref_im, Image.open(act_p) as act_im:
        act_rgb = act_im.convert("RGB")
        ref_rgb = ref_im.convert("RGB")
        resized = ref_rgb.size != act_rgb.size
        if resized:
            if normalize_aspect and ref_rgb.size[0] > 0 and ref_rgb.size[1] > 0:
                scale = min(act_rgb.size[0] / ref_rgb.size[0], act_rgb.size[1] / ref_rgb.size[1])
                scaled_w = max(1, int(round(ref_rgb.size[0] * scale)))
                scaled_h = max(1, int(round(ref_rgb.size[1] * scale)))
                fitted = ref_rgb.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)
                canvas = Image.new("RGB", act_rgb.size, (0, 0, 0))
                canvas.paste(fitted, ((act_rgb.size[0] - scaled_w) // 2, (act_rgb.size[1] - scaled_h) // 2))
                ref_rgb = canvas
            else:
                ref_rgb = ref_rgb.resize(act_rgb.size, Image.Resampling.LANCZOS)

        diff = ImageChops.difference(ref_rgb, act_rgb)
        diff_data = list(diff.get_flattened_data() if hasattr(diff, "get_flattened_data") else diff.getdata())
        act_data = list(act_rgb.get_flattened_data() if hasattr(act_rgb, "get_flattened_data") else act_rgb.getdata())
        total = len(diff_data)
        changed = 0
        heat_pixels: List[Tuple[int, int, int]] = []
        for (dr, dg, db), (ar, ag, ab) in zip(diff_data, act_data):
            if max(dr, dg, db) > threshold:
                changed += 1
                heat_pixels.append((255, 36, 96))
            else:
                heat_pixels.append((int(ar * 0.45), int(ag * 0.45), int(ab * 0.45)))

        match_pct = round(100.0 * (total - changed) / max(1, total), 2)
        saved_diff: Optional[str] = None
        if diff_out_path is not None:
            dp = Path(diff_out_path).resolve()
            dp.parent.mkdir(parents=True, exist_ok=True)
            heat = Image.new("RGB", act_rgb.size)
            heat.putdata(heat_pixels)
            heat.save(dp, format="PNG")
            saved_diff = str(dp)

        return {
            "reference": str(ref_p),
            "actual": str(act_p),
            "width": act_rgb.size[0],
            "height": act_rgb.size[1],
            "resized_reference": resized,
            "total_pixels": total,
            "changed_pixels": changed,
            "match_percent": match_pct,
            "passed": match_pct >= 95.0,
            "diff_image": saved_diff,
        }


def build_screen_audit(bp: ScreenBlueprint, out_image: Optional[Path] = None) -> Dict[str, Any]:
    """Generate structured AI-readable layout & accessibility audit telemetry for a ScreenBlueprint."""
    touch_issues = [n.name for n in bp.nodes if not n.has_48dp_ok]
    img_size: Optional[List[int]] = None
    if out_image and Path(out_image).exists():
        with Image.open(out_image) as im:
            img_size = [im.size[0], im.size[1]]
    return {
        "screen_name": bp.screen_name,
        "source_path": bp.source_path,
        "nodes_count": len(bp.nodes),
        "touch_48dp_issues": touch_issues,
        "touch_48dp_ok": len(touch_issues) == 0,
        "preview_functions": bp.preview_functions,
        "sheets": bp.sheets,
        "nav_targets": bp.nav_targets,
        "real_snapshots_count": len(bp.real_snapshots),
        "image_size": img_size,
        "theme_tokens": bp.theme_tokens,
    }


def verify_screen_snapshots(target_path: Path, engine: str = "auto") -> Dict[str, Any]:
    """Run Roborazzi or Paparazzi visual regression verification on an Android project."""
    tp = Path(target_path).resolve()
    root = _find_project_root(tp) if tp.is_file() else tp
    info = detect_screenshot_engines(root)

    chosen = engine.lower()
    if chosen == "auto":
        chosen = info["recommended"] if info["recommended"] in {"roborazzi", "paparazzi"} else ""
    if not chosen:
        return {
            "ok": False,
            "engine": "none",
            "message": "Neither Roborazzi nor Paparazzi is configured. Run `uniforge screen-setup` first.",
            "snapshots": info["snapshots"],
        }

    ok, output, snaps = _run_gradle_screenshot_task(root, engine=chosen, mode="verify")
    return {
        "ok": ok,
        "engine": chosen,
        "message": "Visual regression verification passed." if ok else "Visual regression verification failed.",
        "output": output[-2000:],
        "snapshots": [str(s) for s in snaps],
    }


def setup_screenshot_engine(project_root: Path, engine: str = "roborazzi", write: bool = True) -> Dict[str, Any]:
    """Bootstrap Roborazzi or Paparazzi in an Android Gradle project (idempotent)."""
    root = Path(project_root).resolve()
    eng = engine.lower()
    if eng not in {"roborazzi", "paparazzi"}:
        raise ValueError(f"Unsupported engine '{engine}'. Choose 'roborazzi' or 'paparazzi'.")

    toml_path = root / "gradle" / "libs.versions.toml"
    app_gradle = root / "app" / "build.gradle.kts"
    changes: List[str] = []

    namespace = "com.example.app"
    if app_gradle.exists():
        ns_match = re.search(r'namespace\s*=\s*"([^"]+)"', app_gradle.read_text(encoding="utf-8", errors="ignore"))
        if ns_match:
            namespace = ns_match.group(1)

    if toml_path.exists():
        toml_text = toml_path.read_text(encoding="utf-8")
        new_toml = toml_text
        if eng == "roborazzi" and "roborazzi" not in toml_text:
            new_toml = _inject_toml_entries(
                new_toml,
                versions=['roborazzi = "1.43.1"', 'robolectric = "4.14.1"'],
                libraries=[
                    'roborazzi = { group = "io.github.takahirom.roborazzi", name = "roborazzi", version.ref = "roborazzi" }',
                    'roborazzi-compose = { group = "io.github.takahirom.roborazzi", name = "roborazzi-compose", version.ref = "roborazzi" }',
                    'roborazzi-junit-rule = { group = "io.github.takahirom.roborazzi", name = "roborazzi-junit-rule", version.ref = "roborazzi" }',
                    'robolectric = { group = "org.robolectric", name = "robolectric", version.ref = "robolectric" }',
                ],
                plugins=['roborazzi = { id = "io.github.takahirom.roborazzi", version.ref = "roborazzi" }'],
            )
        elif eng == "paparazzi" and "paparazzi" not in toml_text:
            new_toml = _inject_toml_entries(
                new_toml,
                versions=['paparazzi = "1.3.5"'],
                libraries=[],
                plugins=['paparazzi = { id = "app.cash.paparazzi", version.ref = "paparazzi" }'],
            )
        if new_toml != toml_text:
            changes.append(str(toml_path))
            if write:
                toml_path.write_text(new_toml, encoding="utf-8")

    if app_gradle.exists():
        g_text = app_gradle.read_text(encoding="utf-8")
        new_g = g_text
        plugin_line = f"    alias(libs.plugins.{eng})"
        if f"plugins.{eng}" not in new_g and "plugins {" in new_g:
            new_g = new_g.replace("plugins {\n", f"plugins {{\n{plugin_line}\n", 1)
        if eng == "roborazzi":
            if "isIncludeAndroidResources" not in new_g and "android {" in new_g:
                new_g = new_g.replace(
                    "android {\n",
                    "android {\n    testOptions { unitTests { isIncludeAndroidResources = true } }\n",
                    1,
                )
            dep_lines = [
                "    testImplementation(libs.robolectric)",
                "    testImplementation(libs.roborazzi)",
                "    testImplementation(libs.roborazzi.compose)",
                "    testImplementation(libs.roborazzi.junit.rule)",
                "    testImplementation(platform(libs.androidx.compose.bom))",
                "    testImplementation(libs.androidx.compose.ui.test.junit4)",
            ]
            missing_deps = [d for d in dep_lines if d.strip() not in new_g]
            if missing_deps and "dependencies {" in new_g:
                new_g = new_g.replace("dependencies {\n", "dependencies {\n" + "\n".join(missing_deps) + "\n", 1)
        if new_g != g_text:
            changes.append(str(app_gradle))
            if write:
                app_gradle.write_text(new_g, encoding="utf-8")

    test_dir = root / "app" / "src" / "test" / "java" / Path(*namespace.split("."))
    starter_name = "ScreenSnapshotTest.kt" if eng == "roborazzi" else "PaparazziScreenSnapshotTest.kt"
    starter_path = test_dir / starter_name
    if not starter_path.exists():
        changes.append(str(starter_path))
        if write:
            test_dir.mkdir(parents=True, exist_ok=True)
            starter_path.write_text(_starter_snapshot_test(namespace, eng), encoding="utf-8")

    return {
        "engine": eng,
        "project_root": str(root),
        "namespace": namespace,
        "written": write,
        "changed_files": changes,
        "starter_test": str(starter_path),
    }


def _inject_toml_entries(text: str, versions: List[str], libraries: List[str], plugins: List[str]) -> str:
    for header, items in (("[versions]", versions), ("[libraries]", libraries), ("[plugins]", plugins)):
        if not items:
            continue
        block = "\n".join(items)
        if header in text:
            text = text.replace(f"{header}\n", f"{header}\n{block}\n", 1)
        else:
            text = text.rstrip() + f"\n\n{header}\n{block}\n"
    return text


def _starter_snapshot_test(namespace: str, engine: str) -> str:
    if engine == "roborazzi":
        return f"""package {namespace}

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onRoot
import com.github.takahirom.roborazzi.captureRoboImage
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.GraphicsMode

@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class ScreenSnapshotTest {{
    @get:Rule
    val composeRule = createComposeRule()

    @Test
    fun captureSampleScreen() {{
        composeRule.setContent {{
            MaterialTheme {{
                Text("UniForge Roborazzi Ready")
            }}
        }}
        composeRule.onRoot().captureRoboImage("build/outputs/roborazzi/ScreenSnapshot.png")
    }}
}}
"""
    return f"""package {namespace}

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import app.cash.paparazzi.Paparazzi
import org.junit.Rule
import org.junit.Test

class PaparazziScreenSnapshotTest {{
    @get:Rule
    val paparazzi = Paparazzi()

    @Test
    fun captureSampleScreen() {{
        paparazzi.snapshot {{
            MaterialTheme {{
                Text("UniForge Paparazzi Ready")
            }}
        }}
    }}
}}
"""


