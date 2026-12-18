# UM-GIF-01 — UniMemory Graph Intelligence Fabric

**Version:** 1.0.1 (repository-reconciled)  
**Status:** APPROVED FOR ARCHITECTURE PLANNING; MODEL INTEGRATION HELD  
**Parent:** UniForge 2.0 / `packages/unimemory`  
**Baseline:** `master` @ `c604e47786ec382a3bbe70e00bd069484b791920`

## 1. Mission

Build a model-independent Graph Intelligence Fabric that coordinates specialist graph, knowledge-graph, temporal and document-retrieval engines over UniMemory's existing governed knowledge foundation.

The objective is not to replace UniMemory or to install every research repository. It is to make each useful capability available through a common contract, with reproducible evidence and safe fallback.

## 2. Repository-reconciled architectural placement

UniMemory already contains three substantial foundations:

1. **Core Memory Substrate:** SQLite/WAL/FTS5, working, episodic, semantic, codebase and procedural memory, Beacon controls, deterministic retrieval and PPR.
2. **UM-PIE:** project source ingestion, deterministic extraction, source authority, reconciliation, conflict/supersession, project context, impact analysis and traceability.
3. **UPIS:** immutable source versions, entity-resolution candidates, knowledge proposals, approval records, lifecycle events, signed event envelopes, replay/sequence controls and key revocation.

Uni-GIF must be a fourth, optional intelligence layer. It sits after authoritative capture/reconciliation and before evidence-governed result delivery.

### Authority model

- Core UniMemory and project stores remain authoritative.
- UM-PIE owns project source ingestion and knowledge reconciliation.
- UPIS owns governed proposal/approval and signed event lifecycle.
- Uni-GIF owns graph projections, engine orchestration, prediction candidates and benchmark evidence.
- UniVerify/UniGov and existing approval policies govern downstream use.
- No specialist engine writes authoritative memory.

## 3. Technology capability allocation

| Candidate | Intended task | Status |
|---|---|---|
| Existing PPR/BM25 | Deterministic recall baseline and fallback | Existing |
| Graphiti | Temporal knowledge lifecycle/provenance patterns | Study/reuse selectively |
| PyKEEN | Typed knowledge-graph link prediction | First ML experiment |
| NeoGFM | Structural graph prediction and embeddings | First GFM experiment |
| GraphPFN | Node classification/regression | Later experiment |
| TLogic | Temporal rule-based link prediction | Temporal experiment |
| TGN | Dynamic event graph learning | Later event-stream experiment |
| LightRAG | Document-to-graph retrieval patterns | Selective study/adapter |

A repository is not automatically a runtime dependency. Every candidate requires source review, license review, Python/PyTorch compatibility review, task-specific benchmark and resource evaluation.

## 4. Target logical package structure

```text
packages/unimemory/src/unimemory/graph_intelligence/
    contracts/
    projection/
    registry/
    orchestration/
    routing/
    fusion/
    evidence/
    policies/
    benchmarks/
    adapters/
        graphiti/
        pykeen/
        neogfm/
        graphpfn/
        tlogic/
        tgn/
        lightrag/
```

This is a logical target, not a mandate to create every directory immediately. Start with contracts, projection and benchmark scaffolding. Adapter modules are created only when an experiment is approved.

## 5. Common contracts

Initial conceptual interfaces:

- `GraphProjectionSpec`: source store, project scope, temporal window, edge policy, feature policy.
- `GraphSnapshotRef`: immutable snapshot ID, source commit/revision, schema version, content digest.
- `EngineCapability`: task types, supported graph semantics, dependency/runtime profile, resource requirements.
- `IntelligenceRequest`: task, query/context, project scope, snapshot reference, execution policy and resource budget.
- `PredictionCandidate`: candidate type, subject/relation/object or node label, raw score, calibrated confidence and model version.
- `EvidenceReference`: source IDs, fact IDs, source versions, timestamps and provenance.
- `IntelligenceResult`: engine/model metadata, task, candidates, evidence, execution metrics and status.
- `ExecutionPolicy`: permitted scope, data classification, offline/cloud policy, resource limits and timeout.

The contract must distinguish **raw model score**, **calibrated confidence**, **source authority** and **evidence quality**. They are not interchangeable.

## 6. Graph projection rules

Every projection must preserve or explicitly encode:

- Subject/entity identity and canonical entity mapping.
- Predicate/relation type.
- Directionality and symmetry policy.
- Valid-time and transaction-time.
- Confidence and source authority.
- Provenance/source-version references.
- Project/tenant scope.
- Snapshot version and content digest.

Do not pass the existing PPR `(subject, object, confidence)` tuple as a general-purpose graph schema. It discards relationship semantics and its current implementation symmetrizes edges.

Projection storage should be read-only and disposable/rebuildable. Prefer isolated projection artifacts or sidecar stores; do not add schema migrations to the authoritative database until the projection contract and lifecycle are approved.

## 7. Execution model

- Tier 0: SQLite, FTS5, BM25, bounded PPR and deterministic graph algorithms.
- Tier 1: lightweight optional graph/embedding algorithms.
- Tier 2: isolated workers for PyKEEN, NeoGFM, GraphPFN, TLogic and TGN.
- Tier 3: optional cloud execution only under explicit policy and data authorization.

Core UniMemory must work when all ML frameworks are absent. Do not force incompatible PyTorch versions into the package environment. Use isolated, reproducible environments and pinned model/dependency manifests.

## 8. Mandatory correctness and governance gates

1. Predicate cardinality policy (functional vs multi-valued).
2. Typed and directed edge contract.
3. Valid-time and transaction-time correctness.
4. Project isolation and approved global sharing only.
5. Immutable graph snapshot and provenance.
6. Prediction/fact separation.
7. No automatic entity merge or memory promotion.
8. Evidence-backed candidate results.
9. Resource budgets, timeouts and deterministic fallback.
10. Model/version/data-split reproducibility.

## 9. Execution phases

### GIF-P0 — Repository reconciliation
- Freeze exact commit and inventory.
- Reconcile master blueprint, DAG spec, UM-PIE and UPIS docs.
- Execute package tests and Ruff in the project environment.
- Record baseline and open defect register.

### GIF-P1 — Graph foundation hardening
- Predicate cardinality registry and regression tests.
- Typed/directed edge semantics.
- Project-scope propagation through entity resolution, neighborhood traversal and cache keys.
- Temporal filtering contract.
- Query-plan and index review.
- Multilingual retrieval investigation as a separate workstream.

### GIF-P2 — Read-only graph projection
- Projection specification and schema version.
- Snapshot builder and deterministic digest.
- Scope and temporal filtering.
- Rebuild/retention lifecycle.
- No write path to authoritative memory.

### GIF-P3 — Engine contract and adapters
- Typed request/result/candidate/evidence contracts.
- Capability registry.
- Dependency isolation and runtime health.
- Mock adapter tests and failure contracts.

### GIF-P4 — First controlled link-prediction benchmark
- Baselines: PPR (only where task-appropriate), Common Neighbours, Adamic-Adar, Resource Allocation, logistic/LightGBM graph features.
- ML candidates: PyKEEN and NeoGFM.
- Same graph snapshots, temporal splits and curated/hard negatives.
- Metrics: MRR, Hits@K, Precision@K, AUPRC, calibration, P50/P95 latency and peak RAM.

### GIF-P5 — Temporal intelligence
- Study Graphiti temporal lifecycle patterns.
- Evaluate TLogic and TGN on suitable timestamped event data.
- Measure temporal ranking, time leakage, latency and memory.

### GIF-P6 — Node and document intelligence
- GraphPFN node classification/regression on labelled datasets.
- LightRAG pattern evaluation on document-grounded retrieval.
- Keep node tasks and retrieval tasks on separate scorecards.

### GIF-P7 — Router and result fusion
- Task/capability routing.
- Single and multi-engine execution.
- Resource-aware selection, timeouts and fallbacks.
- Calibrated fusion only after benchmark evidence.
- Preserve per-engine score and provenance dimensions.

### GIF-P8 — Shadow deployment and governance
- Prediction-only mode.
- UniVerify/UniGov evidence checks.
- Approved UPIS proposal workflow for any candidate promotion.
- Audit logs, version pinning and rollback.

### GIF-P9 — Certification
- Quality, security, isolation, reproducibility, reliability, resource and regression gates.
- Production approval per engine and per task, not blanket approval.

## 10. Acceptance criteria

- Existing deterministic recall remains available and regression-tested.
- Zero project-scope leakage in adversarial tests.
- Zero unverified model-driven memory writes.
- Every candidate binds to a snapshot and evidence references.
- Optional engine failure cannot disable core recall.
- Engines are adopted only when they outperform relevant baselines under controlled evaluation.
- Full package tests, Ruff and monorepo CI pass on the exact release commit.

## 11. Initial decision

**Proceed with GIF-P0 and GIF-P1 planning. Hold model-runtime integration until graph correctness, project scope and projection semantics are certified.**

The UniForge intelligence architecture owns the contracts and governance; external repositories contribute replaceable specialist capabilities.


## 12. Implementation status

The first graph-foundation implementation slice is committed on \`feat/um-gif-01-repo-fit-readme\`:

- Schema migration v11 introduces \`semantic_predicate_policies\`.
- Unknown predicates default to \`MULTI\`; only explicitly \`FUNCTIONAL\` predicates retire previous current values.
- The historical \`version\` predicate is seeded as \`FUNCTIONAL\` to preserve its established behavior.
- \`get_typed_local_neighborhood()\` returns complete directed \`SemanticFact\` records, not lossy edge tuples.
- \`resolve_entities()\` accepts valid-time and transaction-time filters for historical graph traversal.
- Regression tests cover multi-valued facts, functional replacement, invalid policy rejection, directed/provenance preservation and historical seed resolution.

**Gate status:** Implemented code is not equivalent to a passed gate. Await full CI, inspect test results and review all existing predicate call sites before closing GIF-P1.
