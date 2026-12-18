from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from unimemory.engine import UniMemoryEngine
from unimemory.graph_intelligence.contracts import ProjectionScope, ScopeKind
from unimemory.graph_intelligence.projection.builder import GraphProjectionBuilder
from unimemory.graph_intelligence.projection.snapshot import GraphSnapshotStore


def test_snapshot_store_publish_load_and_republish_are_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "source.db"
    with UniMemoryEngine(db_path=db_path) as engine:
        engine.store_fact("UniMemory", "USES", "SQLite")

    first = GraphProjectionBuilder.build_global(db_path)
    second = GraphProjectionBuilder.build_global(db_path)
    store = GraphSnapshotStore(tmp_path / "derived")

    published = store.publish(first)
    republished = store.publish(second)
    loaded = store.load(first.manifest.snapshot_id)

    assert published == republished
    assert loaded.manifest.snapshot_id == first.manifest.snapshot_id
    assert loaded.manifest.content_digest == first.manifest.content_digest
    assert len(store.list_snapshots()) == 1


def test_snapshot_store_rejects_corrupted_artifact(tmp_path: Path) -> None:
    db_path = tmp_path / "source.db"
    with UniMemoryEngine(db_path=db_path) as engine:
        engine.store_fact("A", "LINKS_TO", "B")

    projection = GraphProjectionBuilder.build_global(db_path)
    store = GraphSnapshotStore(tmp_path / "derived")
    path = store.publish(projection)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["manifest"]["content_digest"] = "0" * 64
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValidationError):
        store.load(projection.manifest.snapshot_id)


def test_snapshot_prune_is_confined_to_selected_scope(tmp_path: Path) -> None:
    alpha_db = tmp_path / "alpha.db"
    beta_db = tmp_path / "beta.db"
    with UniMemoryEngine(db_path=alpha_db) as engine:
        engine.store_fact("Alpha", "VERSION", "1")
    with UniMemoryEngine(db_path=beta_db) as engine:
        engine.store_fact("Beta", "VERSION", "1")

    alpha_first = GraphProjectionBuilder.build_global(alpha_db)
    alpha_second = GraphProjectionBuilder.build_global(alpha_db)
    beta_projection = GraphProjectionBuilder.build_global(beta_db)
    # Rebind the test fixtures to explicit project scopes and recompute IDs
    # through the same builder's scoped internal path.
    from unimemory.graph_intelligence.projection.builder import GraphProjectionBuilder as Builder

    alpha_scope = ProjectionScope(kind=ScopeKind.PROJECT, project_id="alpha")
    beta_scope = ProjectionScope(kind=ScopeKind.PROJECT, project_id="beta")
    alpha_first = Builder._build_path(alpha_db, scope=alpha_scope, temporal=alpha_first.manifest.temporal,
                                      include_inactive=False, max_nodes=100, max_edges=100)
    alpha_second = Builder._build_path(alpha_db, scope=alpha_scope, temporal=alpha_second.manifest.temporal,
                                       include_inactive=False, max_nodes=100, max_edges=100)
    beta_projection = Builder._build_path(beta_db, scope=beta_scope, temporal=beta_projection.manifest.temporal,
                                          include_inactive=False, max_nodes=100, max_edges=100)

    store = GraphSnapshotStore(tmp_path / "derived")
    store.publish(alpha_first)
    store.publish(alpha_second)
    store.publish(beta_projection)

    removed = store.prune(scope=alpha_scope, keep_latest=1)
    remaining = store.list_snapshots()

    assert len(removed) == 1
    assert len([item for item in remaining if item.manifest.scope == alpha_scope]) == 1
    assert len([item for item in remaining if item.manifest.scope == beta_scope]) == 1
