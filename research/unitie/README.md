# `research/unitie` — UniTIE Incubation Prototype (`UF-TIE-01` .. `UF-TIE-08`)

Isolated, ADR-authorized incubation workspace for **UniTIE (Temporal Intelligence & Software Evolution)**. See [`PLANNING/unitie/UF_TIE_01_ADR_AND_CONTRACTS.md`](../../PLANNING/unitie/UF_TIE_01_ADR_AND_CONTRACTS.md).

## Current Scope (`UF-TIE-01` .. `UF-TIE-08` Incubation Complete)

- **`UF-TIE-01` (`contracts.py`):** 12 canonical Pydantic models (`ArtifactRef` full 64-char SHA-256 + `renamed_from` lineage, `EvidenceRef`, `TemporalEdge`, `TemporalSystemSnapshot`, `CurrentSystemModel`, `EvolutionSignal`, `CausalHypothesis`, `Forecast`, `ScenarioSpec`/`ScenarioResult`, `EngineeringRecommendation`, `ForecastOutcome`) + 3 read-only `Protocol` ports.
- **`UF-TIE-02` (`ledger.py`, `history.py`, `redaction.py`):** `.uniforge/unitie.db` SQLite WAL store with SHA-256 blobs, incremental commit watermark, `git diff-tree -M` rename lineage, shallow-repo `partial_history` flag, and secret/PII scrubbing.
- **`UF-TIE-03` (`current_state.py`):** Cross-domain `CurrentSystemModel` with Python AST signatures, domain coverage, and `DOC_PATH_MISSING` drift detection.
- **`UF-TIE-04` .. `UF-TIE-07` (`evolution.py`, `forecasting.py`, `simulation.py`, `direction.py`):** Churn/hotspot signals, falsifiable causal hypotheses, persistence-baseline EMA forecasts (`MAE`, `Brier`, `80%` interval, concept-drift invalidation), non-mutating what-if impact propagation, and human-gated `EngineeringRecommendation`.
- **`UF-TIE-08` (`tests/test_evolution_and_proofs.py`):** Rule-of-Three **Workflow A** (`UniForge` repo) & **Workflow B** (`UiDesigner` token -> code -> test) verified end-to-end.

## Verification

```bash
PYTHONPATH=research/unitie/src pytest -q research/unitie/tests
ruff check research/unitie/
```
