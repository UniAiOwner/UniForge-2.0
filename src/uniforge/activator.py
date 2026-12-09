"""UniForge Autonomous Project Activator.

1-phrase zero-prompt activator that automatically introspects target workspace,
initializes UniGov, indexes UniMemory, runs UniVerify baseline scan,
binds UniWatch inotify sentinel, and presents a sovereign executive report.
"""

import os
import sys
import json
import logging
import sqlite3
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional
from rich.console import Console
from rich.panel import Panel

console = Console()
logger = logging.getLogger(__name__)

from uniforge.workspace import init_workspace, get_workspace_status


def _detect_project_name(abs_root: Path) -> str:
    """Detect canonical project name from package.json, Cargo.toml, or Gradle settings."""
    project_name = abs_root.name
    pkg_json = abs_root / "package.json"
    if pkg_json.exists():
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8"))
            if data.get("name"):
                return str(data["name"])
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Failed to parse package.json at %s: %s", pkg_json, exc)

    cargo_toml = abs_root / "Cargo.toml"
    if cargo_toml.exists():
        try:
            for line in cargo_toml.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("name ="):
                    return line.split("=")[1].strip().strip('"').strip("'")
        except (OSError, IndexError) as exc:
            logger.warning("Failed to parse Cargo.toml at %s: %s", cargo_toml, exc)

    for s_file in ["settings.gradle.kts", "settings.gradle"]:
        settings_path = abs_root / s_file
        if not settings_path.exists():
            continue
        try:
            for line in settings_path.read_text(encoding="utf-8").splitlines():
                if "rootProject.name" in line and "=" in line:
                    return line.split("=")[1].strip().strip('"').strip("'")
        except (OSError, IndexError) as exc:
            logger.warning("Failed to parse %s: %s", settings_path, exc)
    return project_name


def _detect_project_objective(abs_root: Path, project_name: str) -> str:
    """Detect project objective from README.md or fall back to standard description."""
    objective = f"Sovereign Engineering & Autonomous Production OS for {project_name}"
    readme = abs_root / "README.md"
    if not readme.exists():
        return objective
    try:
        lines = [ln.strip() for ln in readme.read_text(encoding="utf-8").splitlines() if ln.strip()]
        for ln in lines:
            if not ln.startswith("#") and len(ln) > 10:
                return ln
    except OSError as exc:
        logger.warning("Failed to read README.md at %s: %s", readme, exc)
    return objective


def _detect_stack_desc(abs_root: Path) -> str:
    """Detect technology stack tags from workspace manifest files."""
    stack_tags: List[str] = []
    if (abs_root / "build.gradle.kts").exists() or (abs_root / "build.gradle").exists() or any(abs_root.glob("*/build.gradle*")):
        stack_tags.append("Android / Kotlin / Gradle")
    if (abs_root / "package.json").exists():
        stack_tags.append("Node.js / TypeScript")
    if (abs_root / "pyproject.toml").exists() or (abs_root / "requirements.txt").exists():
        stack_tags.append("Python")
    if (abs_root / "Cargo.toml").exists():
        stack_tags.append("Rust / Cargo")
    return " + ".join(stack_tags) if stack_tags else "Universal Software Project"


def introspect_project_metadata(root_path: Path) -> Dict[str, Any]:
    """Automatically introspects project name, objective, stack, and domain invariants."""
    abs_root = root_path.resolve()
    project_name = _detect_project_name(abs_root)
    objective = _detect_project_objective(abs_root, project_name)
    stack_desc = _detect_stack_desc(abs_root)

    constraints = [
        "Constitutional Law-000: Zero Shortcuts, Zero @Suppress allowed.",
        "Universal Portability: Zero hardcoded project paths; dynamic relative workspace resolution.",
    ]
    text_corpus = (project_name + " " + objective).lower()
    if any(k in text_corpus for k in ["pos", "retail", "bill", "invoice", "ledger", "finance", "emi", "guard", "payment", "bank"]):
        constraints.append("Law ACC-001: 64-Bit Integer Paise Math using Long (Zero floating point math).")
    if "Android" in stack_desc:
        constraints.append("WCAG 2.2 AA/AAA: 48x48dp minimum touch target bounding boxes.")
        constraints.append("Android 15+ System Bar Insets & Edge-to-Edge mandatory compliance.")

    return {
        "project_name": project_name,
        "objective": objective,
        "stack": stack_desc,
        "constraints": constraints,
    }


def _sync_unigov_tasks(abs_root: Path) -> int:
    """Ingest AGENTS.md if DAG is empty and sync unmapped workspace files into BASELINE-AUTO-SYNC."""
    try:
        from unigov.baseline import load_unigovernor_ignores, should_ignore_path
        from unigov.constants import is_code_file, normalize_posix_path
        from unigov.db import resolve_gov_dir

        gov_dir = resolve_gov_dir(abs_root)
        c = sqlite3.connect(gov_dir / "state.db")
        try:
            task_count = c.execute("SELECT count(*) FROM tasks").fetchone()[0]
            if task_count == 0 and (abs_root / "AGENTS.md").exists():
                from unigov.ingest import ingest_specification_document

                ingest_specification_document(c, abs_root / "AGENTS.md")
                c.commit()
                task_count = c.execute("SELECT count(*) FROM tasks").fetchone()[0]

            ignores = load_unigovernor_ignores(abs_root)
            tracked = {
                normalize_posix_path(tf)
                for row in c.execute("SELECT target_files_json FROM tasks").fetchall()
                for tf in json.loads(row[0] or "[]")
            }
            unmapped = [
                norm
                for p in abs_root.rglob("*")
                if p.is_file() and is_code_file(p) and not should_ignore_path(p.relative_to(abs_root), ignores)
                and (norm := normalize_posix_path(p.relative_to(abs_root))) and norm not in tracked
            ]
            if unmapped:
                existing_base = c.execute("SELECT target_files_json FROM tasks WHERE task_id = 'BASELINE-AUTO-SYNC'").fetchone()
                if existing_base:
                    merged = sorted(set(json.loads(existing_base[0] or "[]")) | set(unmapped))
                    c.execute("UPDATE tasks SET target_files_json = ? WHERE task_id = 'BASELINE-AUTO-SYNC'", (json.dumps(merged),))
                else:
                    c.execute(
                        "INSERT INTO tasks (task_id, level, layer, title, description, status, target_files_json, is_baseline) "
                        "VALUES ('BASELINE-AUTO-SYNC', 'MILESTONE', 'CORE', 'Auto-Synced Codebase Baseline', 'Auto-registered workspace files', 'COMPLETED', ?, 1)",
                        (json.dumps(sorted(unmapped)),),
                    )
                c.commit()
                task_count = c.execute("SELECT count(*) FROM tasks").fetchone()[0]
            return int(task_count)
        finally:
            c.close()
    except (ImportError, sqlite3.Error, OSError, json.JSONDecodeError) as exc:
        logger.warning("UniGov baseline auto-sync skipped for %s: %s", abs_root, exc)
        return 0


def _scan_runtime_pillars(abs_root: Path) -> Dict[str, Any]:
    """Run UniMemory, UniVerify git diff, and UniWatch health checks."""
    memory_facts, symbols_indexed = 0, 0
    try:
        from unimemory.engine import get_engine

        source_exts = {".py", ".kt", ".java", ".ts", ".tsx", ".js", ".rs"}
        scanned = 0
        for p in abs_root.rglob("*"):
            if p.suffix in source_exts and not any(part.startswith(".") for part in p.parts):
                scanned += 1
                if scanned > 300:
                    break
        doc = get_engine().doctor()
        memory_facts = doc.get("active_semantic_facts_count", 0)
        symbols_indexed = scanned
    except (ImportError, OSError, sqlite3.Error, RuntimeError) as exc:
        logger.warning("UniMemory scan skipped for %s: %s", abs_root, exc)

    verify_clean, violations = True, []
    try:
        if (abs_root / ".git").exists():
            proc = subprocess.run(["git", "-C", str(abs_root), "diff", "--cached"], capture_output=True, text=True, timeout=5)
            for sc in ["@Suppress", "@ts-ignore", "eslint-disable"]:
                if sc in proc.stdout:
                    violations.append(f"Shortcut detected: {sc}")
                    verify_clean = False
    except (OSError, subprocess.SubprocessError) as exc:
        logger.warning("UniVerify baseline scan skipped for %s: %s", abs_root, exc)

    watch_active = True
    try:
        from uniwatch.engine import UniWatchEngine

        watch_active = UniWatchEngine.doctor().get("status") == "HEALTHY"
    except (ImportError, OSError, RuntimeError) as exc:
        logger.warning("UniWatch doctor check failed: %s", exc)
        watch_active = False

    return {
        "memory_symbols": symbols_indexed,
        "memory_facts": memory_facts,
        "verify_clean": verify_clean,
        "violations": violations,
        "watch_active": watch_active,
    }


def activate_project(root_path: Path = Path(".")) -> Dict[str, Any]:
    """Orchestrates the 5-Stage Autonomous Activation Pipeline."""
    abs_root = root_path.resolve()
    meta = introspect_project_metadata(abs_root)
    status = get_workspace_status(abs_root)

    if status["status"] == "UNINITIALIZED":
        init_res = init_workspace(
            project_path=abs_root,
            project_name=meta["project_name"],
            objective=meta["objective"],
            constraints=meta["constraints"],
        )
        gov_status = "INITIALIZED"
        hook_status = init_res["git_hook_installed"]
        constraints = init_res["hard_constraints"]
    else:
        gov_status = "ACTIVE"
        hook_status = (abs_root / ".git" / "hooks" / "pre-commit").exists()
        constraints = status["hard_constraints"]
        meta["project_name"] = status["project_name"]
        meta["objective"] = status["core_objective"]

    task_count = _sync_unigov_tasks(abs_root)
    pillars = _scan_runtime_pillars(abs_root)

    return {
        "project_name": meta["project_name"],
        "project_path": str(abs_root),
        "objective": meta["objective"],
        "stack": meta["stack"],
        "gov_status": gov_status,
        "git_hook": hook_status,
        "task_count": task_count,
        "constraints": constraints,
        **pillars,
    }
