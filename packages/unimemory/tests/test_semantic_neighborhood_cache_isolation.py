from __future__ import annotations

from pathlib import Path

from unimemory import semantic as semantic_module
from unimemory.db import init_db
from unimemory.semantic import SemanticGraphManager


def test_neighborhood_cache_is_partitioned_by_database_identity(
    tmp_path: Path, monkeypatch
) -> None:
    conn_a = init_db(tmp_path / "project-a.db")
    conn_b = init_db(tmp_path / "project-b.db")
    try:
        SemanticGraphManager(conn_a).add_fact("SharedSeed", "LINKS_TO", "ProjectAOnly")
        SemanticGraphManager(conn_b).add_fact("SharedSeed", "LINKS_TO", "ProjectBOnly")
        active = {"conn": conn_a}
        monkeypatch.setattr(semantic_module, "get_db_connection", lambda: active["conn"])
        manager = SemanticGraphManager()

        first = manager.get_local_neighborhood(["SharedSeed"])
        active["conn"] = conn_b
        second = manager.get_local_neighborhood(["SharedSeed"])

        assert first == [("SharedSeed", "ProjectAOnly", 1.0)]
        assert second == [("SharedSeed", "ProjectBOnly", 1.0)]
    finally:
        conn_a.close()
        conn_b.close()


def test_neighborhood_cache_invalidates_after_external_database_commit(tmp_path: Path) -> None:
    db_path = tmp_path / "shared.db"
    reader_conn = init_db(db_path)
    writer_conn = init_db(db_path)
    try:
        reader = SemanticGraphManager(reader_conn)
        writer = SemanticGraphManager(writer_conn)
        writer.add_fact("SharedSeed", "LINKS_TO", "FirstNode")
        assert reader.get_local_neighborhood(["SharedSeed"]) == [
            ("SharedSeed", "FirstNode", 1.0)
        ]

        writer.add_fact("SharedSeed", "LINKS_TO", "SecondNode")
        refreshed = reader.get_local_neighborhood(["SharedSeed"])

        assert set(refreshed) == {
            ("SharedSeed", "FirstNode", 1.0),
            ("SharedSeed", "SecondNode", 1.0),
        }
    finally:
        reader_conn.close()
        writer_conn.close()


def test_mutating_returned_neighborhood_does_not_poison_cache(tmp_path: Path) -> None:
    conn = init_db(tmp_path / "mutable-cache.db")
    try:
        manager = SemanticGraphManager(conn)
        manager.add_fact("SharedSeed", "LINKS_TO", "StableNode")

        first = manager.get_local_neighborhood(["SharedSeed"])
        first.clear()
        second = manager.get_local_neighborhood(["SharedSeed"])

        assert second == [("SharedSeed", "StableNode", 1.0)]
    finally:
        conn.close()



def test_neighborhood_cache_invalidates_when_default_connection_is_reopened(
    tmp_path: Path, monkeypatch
) -> None:
    db_path = tmp_path / "reopened.db"
    bootstrap = init_db(db_path)
    bootstrap.close()
    opened = []

    def open_reader():
        conn = init_db(db_path)
        opened.append(conn)
        return conn

    monkeypatch.setattr(semantic_module, "get_db_connection", open_reader)
    reader = SemanticGraphManager()
    writer_conn = init_db(db_path)
    try:
        writer = SemanticGraphManager(writer_conn)
        writer.add_fact("SharedSeed", "LINKS_TO", "FirstNode")
        assert reader.get_local_neighborhood(["SharedSeed"]) == [
            ("SharedSeed", "FirstNode", 1.0)
        ]

        writer.add_fact("SharedSeed", "LINKS_TO", "SecondNode")
        refreshed = reader.get_local_neighborhood(["SharedSeed"])

        assert set(refreshed) == {
            ("SharedSeed", "FirstNode", 1.0),
            ("SharedSeed", "SecondNode", 1.0),
        }
    finally:
        writer_conn.close()
        for conn in opened:
            conn.close()
