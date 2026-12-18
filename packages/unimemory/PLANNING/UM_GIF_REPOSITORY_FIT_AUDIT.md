# UM-GIF-01 — UniMemory Repository Fit Audit

**Status:** Source-level audit; implementation not started  
**Audited branch:** `master`  
**Audited commit:** `c604e47786ec382a3bbe70e00bd069484b791920`  
**Scope:** `packages/unimemory/`  
**Decision:** Integrate Uni-GIF as an optional, read-only intelligence layer over existing UniMemory/UM-PIE/UPIS foundations. Do not create a parallel memory substrate.

## 1. Executive decision

Uni-GIF fits UniMemory, but it must be placed **after authoritative knowledge capture/reconciliation and before governed retrieval/result delivery**.

The repository already contains substantial capabilities that overlap with the proposed fabric:

- Core semantic graph, bitemporal fact fields, FTS5 and bounded PPR retrieval.
- UM-PIE source ingestion, deterministic extraction, authority-aware reconciliation, project knowledge, context retrieval, impact analysis and traceability.
- UPIS source versioning, entity-resolution candidates, durable proposals/approvals/lifecycle events and signed event processing.
- Project registry and isolated project intelligence databases.
- UniGov read-only adapter and adapters for sibling intelligence services.

Therefore, Uni-GIF should orchestrate specialist engines against read-only, versioned projections of existing knowledge. It must not duplicate ingestion, source authority, proposal approval, event security or authoritative storage.

## 2. Verified repository baseline

| Item | Observation |
|---|---|
| Repository | `UniAiOwner/UniForge-2.0` |
| Default branch | `master` |
| Baseline SHA | `c604e47786ec382a3bbe70e00bd069484b791920` |
| Package Python requirement | `>=3.11` |
| Core declared dependencies | Typer, Rich, Pydantic |
| Schema migration sequence | v1 through v10 in current source |
| Core tests | Security, retrieval/bitemporal, intelligence, reliability |
| Project intelligence tests | UM-PIE plus UPIS Phase 1–9 suites |
| External graph/ML dependencies | Not present in core package dependencies |
| Current package README | 31 lines; does not describe UM-PIE/UPIS depth or proposed Uni-GIF |

This is a source/repository inspection. The package test suite and Ruff were **not executed as part of this audit**. Historical reports are retained as historical evidence only.

## 3. Existing capability map and Uni-GIF placement

| Existing subsystem | Current responsibility | Uni-GIF relationship |
|---|---|---|
| `db.py` | SQLite connection modes, migrations, transactions, FTS5 and schema | Remains authoritative storage foundation |
| `semantic.py` | Semantic facts, entity resolution, bounded graph traversal, PPR | Source graph and deterministic baseline |
| `retriever.py` | Multi-tier FTS/BM25 recall and PPR-associated facts | Existing recall engine; later router integration point |
| `engine.py` | Public orchestration, health, sync and memory APIs | Stable public boundary; avoid invasive rewrite |
| `project_intelligence/engine.py` | UM-PIE ingestion and processing lifecycle | Source-grounded project knowledge input |
| `extractor.py` / `authority.py` | Deterministic extraction and source authority | Preserve as trusted ingestion layer |
| `reconciler.py` | Conflict, supersession and temporal reconciliation | Produces governed knowledge state before projection |
| `context_retriever.py` | Project-scoped context assembly | Retrieval consumer and baseline |
| `impact.py` / `traceability.py` | Change impact and requirement traceability | High-value graph intelligence consumers |
| `proposals.py` | Proposal lifecycle, approval and integration | Governance gate for proposed knowledge changes |
| `event_security.py` | Signed event handling, replay protection and key lifecycle | Event trust boundary; never bypass |
| `registry.py` / `global_intelligence.py` | Project isolation and governed cross-project aggregation | Tenant/project boundary for graph projections |
| `unigov_adapter.py` | Read-only UniGov snapshot integration | Policy/evidence input, not a model write path |

### Placement

Recommended flow:

1. Core memory and UM-PIE/UPIS capture, normalize, reconcile and govern source knowledge.
2. A new Graph Projection subsystem exports a bounded, typed, time-aware, project-scoped read-only graph snapshot.
3. Specialist engines execute behind adapters with explicit capability declarations and resource budgets.
4. A result normalizer records model/version, task, snapshot, candidates, evidence references and execution metrics.
5. UniVerify/UniGov policy and existing approval workflows decide whether any candidate can influence downstream knowledge.
6. Existing UniMemory retrieval and project-context APIs remain available even when all optional engines are disabled.

## 4. Critical findings and design constraints

### F-01 — Predicate cardinality is not modelled in semantic fact insertion

**Evidence:** `SemanticGraphManager.add_fact()` retires every current fact with the same subject and predicate when the object differs.

**Risk:** Multi-valued predicates such as `CONTAINS`, `DEPENDS_ON`, `USES` or `RELATED_TO` can lose valid current edges when another target is added.

**Required action:** Introduce an explicit predicate policy registry (functional, multi-valued, symmetric/asymmetric, temporal semantics). Preserve existing behavior only for explicitly functional predicates. Add regression tests before model projections are enabled.

### F-02 — Generic PPR projection discards edge semantics

**Evidence:** Local neighborhood retrieval selects `subject, object, confidence`; PPR constructs undirected adjacency in both directions.

**Risk:** Predicate type, direction, provenance, authority and temporal validity are lost. A directional dependency or ownership edge can be treated as symmetric association.

**Required action:** Keep legacy PPR as a bounded associative baseline, but create a separate typed projection contract. Do not use the PPR edge tuple as the NeoGFM/PyKEEN/TLogic input contract.

### F-03 — PPR does not accept project scope

**Evidence:** `UnifiedRetriever.retrieve()` receives `project_scope` for working memory and FTS filtering, but calls `compute_hipporag_pagerank(start_entities=...)` without scope. Semantic graph traversal itself has no project-scope parameter.

**Risk:** Core semantic_triplets do not carry a project_scope column; they are global within the database instance. ProjectRegistry creates physically isolated per-project intelligence databases, so this is not evidence of cross-project database leakage. However, UnifiedRetriever's project-scoped FTS filtering and unscoped PPR traversal express different policies: global semantic facts are available to associative recall without an explicit include-global switch. The product contract must state whether that is intentional, and tests must verify that project databases never share graph rows.

**Required action:** Add a scope contract and tests. Decide whether global facts are visible under a project policy, and enforce it consistently in seed resolution, neighborhood traversal, cache keys and FTS.

### F-04 — Core semantic graph and UM-PIE project graph have different isolation models

**Evidence:** Core semantic facts reside in the shared memory database. UM-PIE uses project-scoped knowledge, and ProjectRegistry provides per-project intelligence databases.

**Risk:** A projection that merges these stores without an explicit policy could leak project-specific data or double-count facts.

**Required action:** Projection source must be explicit: global core, one project database, or an approved aggregate. No implicit cross-project union. Respect GlobalIntelligenceLayer consent and contributor thresholds.

### F-05 — Query tokenization is ASCII-centric

**Evidence:** `UnifiedRetriever.analyze_query()` tokenizes using `[A-Za-z0-9_]+`.

**Risk:** Devanagari/Hindi terms are omitted from lexical and entity seed generation.

**Required action:** Treat multilingual tokenization as a separate retrieval-quality workstream. Do not assume graph ML will solve text-language understanding.

### F-06 — Cross-tier score calibration needs an empirical baseline

**Evidence:** BM25 candidates are normalized per result list while PPR scores are passed as bounded values into the same candidate ranking path.

**Risk:** Scores from different mechanisms may not be calibrated or comparable. ML confidence must not be inserted directly into the same scalar without calibration.

**Required action:** Preserve score provenance and per-engine score dimensions. Learn/validate fusion only on a labelled benchmark corpus.

### F-07 — Existing plan artifacts are stale or incomplete for the current implementation

**Evidence:** `UNIMEMORY_2_0_DAG_SPEC.md` records an older SHA, 13 source files and 3 test files; current package has UM-PIE and UPIS implementation and a v10 migration sequence.

**Risk:** Antigravity or future contributors may plan against an obsolete package inventory and obsolete phase assumptions.

**Required action:** Mark the old DAG spec as historical/superseded after reconciling it with the current master blueprint and current source. Do not silently overwrite historical audit evidence.

### F-08 — Existing project intelligence is richer than the proposed first Uni-GIF sketch

**Evidence:** UM-PIE/UPIS already provide deterministic ingestion, project context, proposals, approvals, signed event envelopes, key lifecycle and event replay/sequence controls.

**Risk:** A second graph ingestion/approval pipeline would duplicate functionality and weaken governance.

**Required action:** Uni-GIF consumes existing validated state and emits evidence-linked prediction candidates. Existing UPIS proposal/approval path remains the only route for authoritative knowledge changes.

## 5. Target architecture fit

```mermaid
flowchart TD
    A[Core UniMemory + UM-PIE + UPIS] --> B[Authoritative knowledge stores]
    B --> C[Read-only Graph Projection Builder]
    C --> D[Versioned project-scoped graph snapshots]
    D --> E[Uni-GIF capability router]
    E --> F[PPR / graph algorithms]
    E --> G[PyKEEN]
    E --> H[NeoGFM]
    E --> I[GraphPFN]
    E --> J[TLogic / TGN]
    E --> K[LightRAG patterns]
    F --> L[Candidate result normalizer]
    G --> L
    H --> L
    I --> L
    J --> L
    K --> L
    L --> M[Evidence validation + UniVerify/UniGov]
    M --> N[Read-only intelligence response]
    M -. approved proposal only .-> O[Existing UPIS approval/integration workflow]
```

### Non-negotiable boundaries

- No specialist model writes to `semantic_triplets`, `project_knowledge`, proposals or event logs.
- No model may merge entities or promote a fact automatically.
- Every result is bound to a project scope and graph snapshot ID.
- Predictions are not facts; model confidence is not source authority.
- Every edge retains predicate, direction, provenance, authority and valid/transaction time in projection data.
- Global aggregation requires the existing sharing policy; no implicit cross-project training.
- The core package remains usable with all ML adapters absent.
- Heavy dependencies live in optional extras or isolated worker environments, not the core dependency set.

## 6. Recommended implementation location

Start with a new package-internal namespace:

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
```

Do not move or rename existing modules in the first milestone. Do not add model dependencies to `pyproject.toml` core dependencies. First create contracts, a read-only projection prototype and benchmark harness.

## 7. Revised phase dependency order

| Phase | Work | Depends on |
|---|---|---|
| GIF-P0 | Baseline, stale-doc reconciliation, tests and defect register | Current master SHA |
| GIF-P1 | Predicate cardinality, typed/directed edges, scope and temporal contracts | P0 |
| GIF-P2 | Read-only graph projection + snapshot/version model | P1 |
| GIF-P3 | Engine contract, capability registry and isolated adapters | P2 |
| GIF-P4 | PPR vs PyKEEN vs NeoGFM controlled link-prediction benchmark | P3 |
| GIF-P5 | Temporal experiments: TLogic, TGN; Graphiti pattern study | P2–P3 |
| GIF-P6 | Node-level experiments: GraphPFN; LightRAG document retrieval study | P2–P3 |
| GIF-P7 | Task router, resource budgets and evidence-preserving result fusion | P4–P6 |
| GIF-P8 | Shadow mode, UniVerify/UniGov and UPIS proposal integration | P7 |
| GIF-P9 | Package, security, quality, performance and governance certification | P8 |

**Dependency correction:** Phase P1 graph correctness and scope isolation must precede every model benchmark. The first benchmark should compare only models appropriate to the same task. Do not rank GraphPFN node classification, TGN event prediction and NeoGFM link prediction in one aggregate leaderboard.

## 8. README redesign requirements

The package README should explain, in this order:

1. One-sentence product definition and current implementation status.
2. Capabilities and architecture diagram.
3. Five core memory tiers and Beacon control plane.
4. UM-PIE and UPIS as implemented subsystems.
5. Storage, retrieval and project isolation.
6. Verified CLI quick start.
7. Engineering principles and governance boundaries.
8. Uni-GIF as a clearly labelled proposal, not an existing feature.
9. Repository layout, testing commands and planning links.

## 9. Audit limitations

- This is source-level inspection of the identified master commit.
- No local checkout was available to execute tests or inspect runtime database contents.
- No claim is made that current master passes all tests or Ruff in this session.
- Historical completion reports are not treated as current-master certification.
- Before implementation, rerun the complete package test suite and Ruff against the exact branch head.

## 10. Decision

**APPROVE architecture planning; HOLD model runtime integration.**

Uni-GIF belongs as an optional read-only intelligence fabric between the existing authoritative knowledge lifecycle and governed retrieval. UM-PIE remains the ingestion/reconciliation layer; UPIS remains the source-version/proposal/approval/event-governance layer; core UniMemory remains the authoritative memory and deterministic retrieval substrate.


## 11. Implementation progress — feature branch

**Working branch:** \`feat/um-gif-01-repo-fit-readme\`

| Work item | Status | Evidence |
|---|---|---|
| Schema v11 predicate policy registry | Implemented | \`db.py\` |
| Unknown predicates default to MULTI | Implemented | \`semantic.py\` |
| Explicit FUNCTIONAL policy with historical retirement | Implemented | \`semantic.py\` |
| Typed/directed neighborhood retrieval | Implemented | \`semantic.py\` |
| Bitemporal entity resolution for historical seeds | Implemented | \`semantic.py\` |
| Predicate cardinality regression tests | Added | \`test_phase2_retrieval_bitemporal.py\` |
| Typed/directed and temporal neighborhood tests | Added | \`test_phase2_retrieval_bitemporal.py\` |
| Full monorepo CI | Running; not yet certified | GitHub Actions |

**Important:** Source changes are committed to the feature branch. Do not mark GIF-P1 complete until the latest workflow passes and the new behavior has been reviewed against existing call sites and migration compatibility.
