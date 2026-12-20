"""Contract tests for modularized uniskill learning and CLI submodules."""
from __future__ import annotations

from pathlib import Path

from uniskill.cli import app, trust_app
from uniskill.cli_ops import doctor_cmd, register_ops_commands
from uniskill.cli_trust import register_trust_and_lifecycle_commands
from uniskill.cli_trust import trust_app as trust_sub_app
from uniskill.learning_lifecycle import LearningProposalLedger
from uniskill.learning_models import (
    LEARNING_SCHEMA_VERSION,
    LearningClassification,
    compute_candidate_digest,
    screen_candidate_lesson,
)
from uniskill.learning_telemetry import (
    SkillOutcomeType,
    audit_skill_hygiene,
    compute_skill_effectiveness,
    record_skill_outcome,
)


def test_learning_submodules_contracts(tmp_path: Path) -> None:
    assert LEARNING_SCHEMA_VERSION == 1
    digest = compute_candidate_digest("Always validate input bounds.")
    assert len(digest) == 64

    screening = screen_candidate_lesson(
        candidate_lesson="Always validate input bounds before running.",
        source_component="uniskill.cli",
        source_observation_ids=["obs-1"],
    )
    assert screening.accepted is True
    assert screening.classification == LearningClassification.CANDIDATE_LESSON

    db_path = tmp_path / "state.db"
    ledger = LearningProposalLedger(db_path)
    assert ledger.get_schema_version() == LEARNING_SCHEMA_VERSION

    tel_id = record_skill_outcome(
        db_path,
        skill_id="sample-skill",
        outcome=SkillOutcomeType.APPLIED_CLEAN,
    )
    assert tel_id.startswith("tel-")
    eff = compute_skill_effectiveness(db_path, skill_id="sample-skill")
    assert eff["skills"][0]["helpful_count"] == 1

    hygiene = audit_skill_hygiene(tmp_path / "missing-skills")
    assert hygiene["scanned_skills"] == 0


def test_cli_submodules_contracts() -> None:
    assert trust_sub_app is trust_app
    assert callable(doctor_cmd)
    assert callable(register_ops_commands)
    assert callable(register_trust_and_lifecycle_commands)
    registered_names = {
        cmd.name or (cmd.callback.__name__ if cmd.callback else "")
        for cmd in app.registered_commands
    }
    assert {"status", "doctor", "ensure", "outdated", "extract", "compose", "hygiene", "effectiveness"}.issubset(
        registered_names
    )
