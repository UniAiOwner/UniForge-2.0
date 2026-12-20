"""Contract tests for modularized UniGov scaffolder and turn_ledger submodules."""

from __future__ import annotations

from pathlib import Path

from unigov.scaffolder_dimensions_core import DIMENSIONS_CORE
from unigov.scaffolder_dimensions_ext import DIMENSIONS_EXT
from unigov.turn_ledger import AgentTurnLedger
from unigov.turn_ledger_models import (
    GENESIS_HASH,
    MAX_EVENT_PAYLOAD_BYTES,
    TURN_LEDGER_SCHEMA_VERSION,
    VALID_TRANSITIONS,
    EventType,
    TurnLedgerError,
    TurnStatus,
    canonical_json,
    compute_event_hash,
    redact_secrets,
)
from unigov.turn_ledger_queries import TurnLedgerQueryMixin


def test_scaffolder_dimension_submodules_contract() -> None:
    assert len(DIMENSIONS_CORE) == 8
    assert len(DIMENSIONS_EXT) == 7
    assert DIMENSIONS_CORE[0]["index"] == 1
    assert DIMENSIONS_CORE[-1]["index"] == 8
    assert DIMENSIONS_EXT[0]["index"] == 9
    assert DIMENSIONS_EXT[-1]["index"] == 15


def test_turn_ledger_models_and_queries_contract(tmp_path: Path) -> None:
    assert TURN_LEDGER_SCHEMA_VERSION == 1
    assert len(GENESIS_HASH) == 64
    assert MAX_EVENT_PAYLOAD_BYTES == 65536
    assert TurnStatus.COMPLETED in VALID_TRANSITIONS[TurnStatus.RUNNING]
    assert VALID_TRANSITIONS[TurnStatus.COMPLETED] == frozenset()
    assert issubclass(AgentTurnLedger, TurnLedgerQueryMixin)
    assert issubclass(TurnLedgerError, ValueError)

    redacted = redact_secrets({"api_key": "secret-val", "note": "Bearer abcdefghijklmno"})
    assert redacted["api_key"] == "[REDACTED]"
    assert redacted["note"] == "[REDACTED]"

    payload_json = canonical_json({"b": 2, "a": 1})
    assert payload_json == '{"a":1,"b":2}'
    digest = compute_event_hash(GENESIS_HASH, "evt-1", "turn-1", EventType.DECISION.value, payload_json)
    assert len(digest) == 64

    ledger = AgentTurnLedger(tmp_path / "ledger.db", workspace_root=tmp_path)
    turn = ledger.start_turn(task_id="T-1", execution_id="EX-1", agent_id="AG-1")
    ledger.record_decision(
        turn_id=turn["turn_id"],
        decision_id="D-1",
        decision_type="PLAN",
        summary="Modularize cleanly",
    )
    ok, msg = ledger.verify_turn_integrity(turn["turn_id"])
    assert ok is True
    assert "CHAIN_VALID" in msg
    assert ledger.get_turn(turn["turn_id"]) is not None
    assert len(ledger.list_turns(task_id="T-1")) == 1
    assert len(ledger.list_events(turn["turn_id"])) == 1
