# UniMemory

**Sovereign Cognitive Memory Substrate for UniCortex and UniForge**

UniMemory is an offline-first memory and project-intelligence system built around a deterministic SQLite foundation. It preserves working context, experiences, semantic facts, code structure and procedural rules, while adding source-grounded project knowledge, change-impact analysis, traceability and governed knowledge evolution.

> **Architecture status:** Core memory, UM-PIE and multiple UPIS capabilities exist in the repository. **Uni-GIF (Graph Intelligence Fabric) is a proposed next evolution and is not yet an implemented runtime subsystem.** See the planning documents before treating any proposed engine as available.

## What UniMemory does

- **Remember:** persist working context, episodes, semantic facts, code symbols and procedural invariants.
- **Retrieve:** combine SQLite FTS5/BM25 with bounded graph traversal and deterministic Personalized PageRank (PPR).
- **Understand projects:** ingest plans, ADRs, reports and source files into source-grounded project knowledge.
- **Track change:** preserve source versions, reconcile revisions and conflicts, and maintain knowledge lifecycle state.
- **Assess impact:** explore upstream/downstream dependencies, simulate proposed changes and produce traceability reports.
- **Govern evolution:** preserve provenance, authority, approvals, signed events and explicit project boundaries.

## Architecture at a glance

```mermaid
flowchart TD
    A[UniCortex / UniForge consumers] --> B[UniMemory Engine API]
    B --> C[Core Memory Substrate]
    B --> D[UM-PIE Project Intelligence]
    D --> E[UPIS: Immutable history, proposals, approvals and events]
    C --> F[SQLite + WAL + FTS5]
    D --> G[Project-scoped knowledge stores]
    C --> H[BM25 + bounded graph traversal + PPR]
    E --> I[Evidence, provenance and governance]
    H --> J[Unified recall and project context]
    I --> J
    K[Uni-GIF - proposed] -. future read-only projections .-> C
    K -. specialist graph engines .-> D
```

### Core memory capabilities

| Capability | Responsibility |
|---|---|
| Working memory | Active, scoped context with bounded lifecycle |
| Episodic memory | Task histories, outcomes and failure lessons |
| Semantic memory | Bi-temporal entity–predicate–object facts |
| Codebase VFS | Indexed source symbols and code navigation |
| Procedural memory | Governed invariants and approved operational rules |
| Beacon control plane | Mission scope, allowed paths and anti-drift boundaries |

Beacon is a control-plane safeguard, not an additional memory store.

### Project intelligence: UM-PIE

The **UniMemory Project Intelligence Engine (UM-PIE)** adds a project-aware knowledge lifecycle:

- Deterministic ingestion of project documents and supported source formats.
- Source registry, content hashes and incremental processing.
- Typed knowledge extraction and relationship discovery.
- Authority-aware reconciliation, conflict detection and supersession.
- Project context retrieval and historical decision context.
- Change-impact analysis, simulation and requirement-to-code/test traceability.
- Project registry and isolated project databases.

### Governed project evolution: UPIS

The **UniMemory Project Intelligence System (UPIS)** builds on UM-PIE with capabilities represented in the current codebase, including:

- Immutable source-version history and bitemporal project knowledge.
- Entity-resolution candidates without silent automatic merges.
- Durable knowledge proposals, ordered operations and approval records.
- Proposal lifecycle events and idempotency.
- Signed event envelopes, replay/sequence protection and key-revocation records.
- Security, recovery and production-readiness test suites.

These capabilities are versioned and should be verified against the exact commit and test run being deployed.

## Storage and retrieval

- **Core database:** SQLite at `~/.unicortex/brain_memory.db` by default.
- **Journal mode:** SQLite WAL, with explicit read/write connection modes.
- **Text retrieval:** SQLite FTS5 with BM25 ranking.
- **Associative retrieval:** bounded local graph neighborhood plus deterministic PPR.
- **Typed graph traversal:** a bounded neighborhood API preserves predicate, edge direction, provenance, authority and bitemporal metadata for downstream projections.
- **Predicate cardinality:** unknown predicates are multi-valued by default; explicitly configured functional predicates retain single-current-value replacement semantics.
- **Project knowledge:** managed through UM-PIE and the project registry; project stores are not interchangeable with the global core database.
- **Migrations:** ordered, checksummed schema migration ledger.

UniMemory does not require a hosted graph database, vector database, cloud inference service or LLM for its deterministic core.

## Quick start

Install the package in the repository's supported Python environment:

```bash
python -m pip install -e packages/unimemory
```

Useful CLI commands:

```bash
# Search across memory capabilities
unimemory recall "architecture decisions" --top-k 5

# Store a semantic relationship
unimemory store "UniMemory" "PART_OF" "UniForge"

# Record an execution lesson
unimemory episode "UniForge" "Complete baseline audit" "Record the exact commit and test evidence"

# Set active working context
unimemory working "active_mission" "UM-GIF-01" --project "UniForge"

# Index codebase symbols
unimemory sync "/path/to/project"

# Ingest plans, ADRs, reports and code into UM-PIE
unimemory sync-knowledge "/path/to/project" --scope "UniForge"

# Inspect project knowledge and conflicts
unimemory project-state --scope "UniForge"
unimemory conflicts --scope "UniForge" --status "OPEN"

# Run health checks and inspect current state
unimemory doctor
unimemory status
```

For the complete command surface, run `unimemory --help` and `unimemory upis --help`.

Semantic graph policy example (using a `SemanticGraphManager` instance):

```python
# Default for unknown predicates is MULTI: adding another edge preserves earlier facts.
sem.add_fact("UniForge", "CONTAINS", "UniMemory")
sem.add_fact("UniForge", "CONTAINS", "UniVerify")

# Opt in to replacement only when the domain predicate is truly functional.
sem.set_predicate_policy("CURRENT_RELEASE", "FUNCTIONAL")

# Typed graph traversal keeps the original directed relation and its evidence.
edges = sem.get_typed_local_neighborhood(["UniForge"], max_hops=2)
```

## Design principles

1. **Deterministic core:** identical data and configuration should produce reproducible deterministic results.
2. **Offline-first:** core memory and retrieval remain useful without network access.
3. **Provenance by design:** important knowledge must retain source, authority, time and processing history.
4. **Human authority:** high-impact knowledge promotion and policy decisions require explicit governance.
5. **No silent data loss:** failed migrations, incomplete scans and integrity failures must be visible.
6. **Fail closed:** uncertain security boundaries deny unsafe operations.
7. **Project isolation:** project knowledge is scoped; cross-project sharing requires explicit governance.
8. **Backward-compatible evolution:** schema changes use versioned migrations and regression tests.
9. **Explainable retrieval:** retrieval results should expose their source and selection rationale.
10. **Optional intelligence:** external models must never become mandatory dependencies of the deterministic core.

## Uni-GIF: proposed next evolution

**UniMemory Graph Intelligence Fabric (UM-GIF-01)** is the proposed model-independent orchestration layer for specialist graph capabilities.

Candidate research areas:

| Candidate | Intended experiment |
|---|---|
| Graphiti | Temporal knowledge lifecycle and provenance patterns |
| PyKEEN | Typed knowledge-graph link prediction |
| NeoGFM | Structural graph prediction and node embeddings |
| GraphPFN | Node classification and regression |
| TLogic | Temporal rule-based prediction |
| TGN | Dynamic event-graph learning |
| LightRAG | Document-to-graph retrieval patterns |

No candidate is approved as a production dependency by this README. Each must pass license, compatibility, quality, resource, isolation and governance evaluation. Engines will consume versioned, read-only graph projections and return evidence-linked candidates; they must not write directly to authoritative memory.

## Repository layout

```text
packages/unimemory/
├── src/unimemory/
│   ├── db.py                    # SQLite, migrations and FTS helpers
│   ├── semantic.py              # Semantic graph and PPR
│   ├── retriever.py             # Unified deterministic retrieval
│   ├── engine.py                # Public engine orchestration
│   ├── models.py                # Typed data contracts
│   ├── beacon.py                # Mission boundary controls
│   └── project_intelligence/    # UM-PIE and UPIS capabilities
├── tests/                       # Core, security, retrieval, UM-PIE and UPIS tests
├── PLANNING/                    # Architecture, execution and audit records
├── README.md
└── pyproject.toml
```

The tree above highlights the main architectural areas; it is not an exhaustive file inventory.

## Engineering and verification

Run from the repository root:

```bash
ruff check packages/unimemory
pytest packages/unimemory/tests -v --tb=short
```

A green historical report is not proof that the current checkout passes. Record the exact commit SHA, environment, command and complete output for every certification claim.

## Planning documents

- [UniMemory 2.0 Master Blueprint](PLANNING/UNIMEMORY_2_0_MASTER_BLUEPRINT.md) — historical design baseline; see its reconciliation notice.
- [UM-PIE Completion Report](PLANNING/UM_PIE_COMPLETION_REPORT.md) — historical completion evidence; not a substitute for current-master verification.
- [Uni-GIF Repository Fit Audit](PLANNING/UM_GIF_REPOSITORY_FIT_AUDIT.md)
- [Uni-GIF Master Plan](PLANNING/UM_GIF_MASTER_PLAN.md)
- [Legacy DAG Spec](PLANNING/UNIMEMORY_2_0_DAG_SPEC.md) — retained for traceability and explicitly marked historical.

## License

MIT. See the repository license and individual dependency licenses before redistributing bundled components.
