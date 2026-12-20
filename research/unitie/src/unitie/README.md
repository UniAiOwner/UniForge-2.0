# `research/unitie/src/unitie` — Incubation Source Package

| Module | Phase | Purpose & Exports |
| :--- | :--- | :--- |
| [`contracts.py`](contracts.py) | `UF-TIE-01` | 12 canonical Pydantic schemas + 3 read-only `Protocol` ports |
| [`redaction.py`](redaction.py) | `UF-TIE-02` | `scrub_sensitive_text`, `hash_author_identity` (secret & PII scrubbing) |
| [`ledger.py`](ledger.py) | `UF-TIE-02` | `TemporalEvidenceLedger` (`.uniforge/unitie.db` WAL, content-addressed blobs, watermark, `reconstruct_snapshot`) |
| [`history.py`](history.py) | `UF-TIE-02` | `ingest_git_history`, `HistoryIngestReport` (incremental watermark + `-M` rename tracking) |

- Parent workspace: [`../../README.md`](../../README.md)
- ADR specification: [`PLANNING/unitie/UF_TIE_01_ADR_AND_CONTRACTS.md`](../../../../PLANNING/unitie/UF_TIE_01_ADR_AND_CONTRACTS.md)
