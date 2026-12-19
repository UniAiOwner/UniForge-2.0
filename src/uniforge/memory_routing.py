"""Scope-safe helpers for opening project-bound UniMemory engines."""
from __future__ import annotations

from pathlib import Path

from unimemory.project_intelligence.registry import ProjectRegistry


def open_project_memory_engine(
    project_root: Path | str,
    project_scope: str | None = None,
    *,
    project_registry: ProjectRegistry | None = None,
    storage_root: Path | str | None = None,
    register_if_missing: bool = False,
):
    """Open a physically isolated UniMemory engine for one registered project.

    The local project .uniforge registry is the default. Callers must opt in to
    registration; an existing ID bound to a different root is always rejected.
    """
    root = Path(project_root).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Project root does not exist: {root}")
    project_id = (project_scope or root.name).strip()
    if not project_id:
        raise ValueError("project_scope must be a non-empty project ID")
    registry = project_registry or ProjectRegistry(
        storage_root=Path(storage_root).expanduser().resolve()
        if storage_root is not None
        else root / ".uniforge"
    )
    record = registry.get_project(project_id)
    if record is None:
        if not register_if_missing:
            raise PermissionError(
                f"Project '{project_id}' is not registered; refusing global UniMemory fallback"
            )
        registry.register_project(project_id, root)
    else:
        registered_root = Path(str(record["project_root"])).resolve()
        if registered_root != root:
            raise PermissionError(
                f"Project '{project_id}' is registered to '{registered_root}', not '{root}'"
            )
    engine = registry.open_project_engine(project_id)
    if getattr(engine, "project_root", None) != root:
        engine.close()
        raise PermissionError(
            f"Project '{project_id}' registry binding changed while opening its engine"
        )
    return engine
