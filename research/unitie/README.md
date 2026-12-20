# `research/unitie` — UniTIE Incubation Prototype (`UF-TIE-01`)

Isolated, ADR-authorized incubation workspace for **UniTIE (Temporal Intelligence & Software Evolution)**. See [`PLANNING/unitie/UF_TIE_01_ADR_AND_CONTRACTS.md`](../../PLANNING/unitie/UF_TIE_01_ADR_AND_CONTRACTS.md).

## Current Scope (`UF-TIE-01` + `UF-TIE-02`)

- **Implemented & Verified:**
  - `UF-TIE-01`: Typed Pydantic contracts (`ArtifactRef` with 64-char SHA-256 + `renamed_from` lineage, `EvidenceRef`, `TemporalEdge`, `TemporalSystemSnapshot`, `CurrentSystemModel`, `EvolutionSignal`, `CausalHypothesis`, `Forecast`, `ScenarioSpec`/`ScenarioResult`, `EngineeringRecommendation`, `ForecastOutcome`) and read-only `Protocol` ports (`src/unitie/contracts.py`).
  - `UF-TIE-02`: `TemporalEvidenceLedger` (`.uniforge/unitie.db` SQLite WAL, content-addressed SHA-256 blobs, `last_indexed_commit_sha` watermark, zero future-leakage `reconstruct_snapshot`), `ingest_git_history` (`git diff-tree -M` rename tracking + shallow-repo detection), and `scrub_sensitive_text` / `hash_author_identity`.
- **Not Yet Implemented:** Current-state drift projector (`UF-TIE-03`), causal/forecasting/simulation engines (`UF-TIE-04`–`07`), and Rule-of-Three qualification (`UF-TIE-08`).

## Boundaries

- Zero `uniforge` imports inside `src/unitie/`.
- Zero direct writes to frozen `UPIS v1.0` or `UniGov` SQLite databases.
- Not a standalone `packages/unitie/` pillar until `Workflow A + B` pass all qualification gates.

## Verification

```bash
PYTHONPATH=research/unitie/src pytest -q research/unitie/tests
ruff check research/unitie/
```
