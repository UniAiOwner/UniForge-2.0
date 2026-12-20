"""Direct import and contract tests for newly extracted UniMemory submodules."""

from __future__ import annotations

from collections import OrderedDict
from pathlib import Path

from unimemory import engine as engine_module
from unimemory import semantic as semantic_module
from unimemory import semantic_neighborhood
from unimemory.db import init_db
from unimemory.engine_maintenance import (
    compute_doctor_report,
    rebuild_fts_index_records,
)
from unimemory.engine_pi_mixin import ProjectIntelligenceEngineMixin
from unimemory.project_intelligence import cli as pi_cli
from unimemory.project_intelligence import context_retriever
from unimemory.project_intelligence import engine as pi_engine
from unimemory.project_intelligence.cli_common import console as cli_console
from unimemory.project_intelligence.cli_common import open_project
from unimemory.project_intelligence.cli_doctor import run_upis_doctor
from unimemory.project_intelligence.cli_proposals import proposal_app
from unimemory.project_intelligence.context_graph import (
    DEPENDENCY_PREDICATES,
    project_scoped_triplets,
    traverse_project_graph,
)
from unimemory.project_intelligence.context_history import (
    explain_decision_history_timeline,
    gather_historical_context,
)
from unimemory.project_intelligence.engine_queries import (
    compute_diagnostics,
    get_project_state_rows,
)
from unimemory.project_intelligence.resolution import EntityResolver
from unimemory.project_intelligence.sync_pipeline import (
    chunk_large_text,
    source_id,
)
from unimemory.semantic_sync import (
    export_semantic_jsonl,
    import_semantic_jsonl,
)


def test_modularized_all_exports() -> None:
    for mod, expected in [
        (semantic_module, ("NeighborhoodQueryResult", "SemanticGraphManager")),
        (pi_engine, ("ProjectIntelligenceEngine", "SUPPORTED_EXTENSIONS", "IGNORED_DIRS")),
        (engine_module, ("UniMemoryEngine", "get_engine")),
        (pi_cli, ("upis_app", "context_app", "proposal_app", "doctor_cmd")),
        (context_retriever, ("ProjectContextAssembler", "SCORING_VERSION")),
    ]:
        exported = getattr(mod, "__all__", [])
        for symbol in expected:
            assert symbol in exported
            assert hasattr(mod, symbol)


def test_semantic_submodules_contracts(tmp_path: Path) -> None:
    db_path = tmp_path / "sem.db"
    conn = init_db(db_path)
    try:
        identity = semantic_neighborhood.compute_database_identity(conn)
        assert str(db_path.resolve()) in identity

        scores = semantic_neighborhood.compute_hipporag_pagerank_scores(
            ["Alpha"],
            [("Alpha", "Beta", 1.0), ("Beta", "Gamma", 0.5)],
            top_k=2,
        )
        assert scores and scores[0][0] == "Beta"

        cache: OrderedDict = OrderedDict()
        assert semantic_neighborhood.query_local_neighborhood(conn, cache, 4, []) == []

        out_jsonl = tmp_path / "facts.jsonl"
        assert export_semantic_jsonl(conn, out_jsonl) == 0
        assert import_semantic_jsonl(conn, tmp_path / "missing.jsonl") == {
            "imported": 0,
            "skipped_duplicates": 0,
        }
    finally:
        conn.close()


def test_project_intelligence_engine_submodules_contracts(tmp_path: Path) -> None:
    sid = source_id("proj_a", "README.md")
    assert sid.startswith("src-")
    assert chunk_large_text("hello", max_chars=10) == ["hello"]

    conn = init_db(tmp_path / "pi.db")
    try:
        diag = compute_diagnostics(conn, project_scope="proj_a")
        assert diag["sources_registered"] == 0
        assert get_project_state_rows(conn, "proj_a") == []
    finally:
        conn.close()


def test_engine_submodules_contracts(tmp_path: Path) -> None:
    assert hasattr(ProjectIntelligenceEngineMixin, "recall_project_context")
    db_path = tmp_path / "eng.db"
    conn = init_db(db_path)
    try:
        report = compute_doctor_report(
            conn,
            db_path,
            active_beacon=None,
            um_pie_diag={"sources_registered": 0},
        )
        assert report["is_healthy"] is True
        counts = rebuild_fts_index_records(conn)
        assert counts["semantic"] == 0
    finally:
        conn.close()


def test_cli_submodules_contracts() -> None:
    assert cli_console is not None
    assert callable(open_project)
    assert proposal_app.info.name == "proposal"
    assert callable(run_upis_doctor)


def test_context_submodules_contracts(tmp_path: Path) -> None:
    assert "DEPENDS_ON" in DEPENDENCY_PREDICATES
    conn = init_db(tmp_path / "ctx.db")
    try:
        scoped = project_scoped_triplets(conn, "proj_a", set())
        assert scoped == []
        triplets, paths = traverse_project_graph(
            [],
            set(),
            set(),
            {},
            lambda _kid, _delta, _reason: None,
            max_graph_hops=2,
            max_graph_edges=10,
        )
        assert triplets == [] and paths == []

        assert gather_historical_context(conn, "proj_a", set()) == []
        timeline = explain_decision_history_timeline(
            conn,
            EntityResolver(conn),
            "proj_a",
            "MissingEntity",
        )
        assert timeline["revision_count"] == 0
    finally:
        conn.close()
