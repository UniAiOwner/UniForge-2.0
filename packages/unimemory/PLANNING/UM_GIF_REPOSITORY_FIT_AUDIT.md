# UM-GIF-01 — UniMemory Repository Fit Audit

**Status:** Source audit reconciled with first implementation slice and CI evidence  
**Working branch:** `feat/um-gif-01-repo-fit-readme`  
**Baseline audited:** `master` @ `c604e47786ec382a3bbe70e00bd069484b791920`  
**Implementation checkpoint:** `7e4fb1538a940e25feee29e458f837b455f2f7cc`  
**Decision:** Integrate Uni-GIF as an optional, read-only intelligence layer over existing UniMemory/UM-PIE/UPIS foundations. Do not create a parallel memory substrate.

## 1. Executive decision

Uni-GIF fits UniMemory, but it must be placed after authoritative knowledge capture/reconciliation and before evidence-governed retrieval/result delivery.

Core UniMemory remains authoritative. UM-PIE remains responsible for source ingestion, deterministic extraction and reconciliation. UPIS remains responsible for source versions, proposals, approvals, signed event envelopes and governed integration. Uni-GIF will own read-only graph projections, specialist-engine orchestration, prediction candidates and benchmark evidence.

**Current gate:** GIF-P1 is OPEN. Model-runtime integration and graph projection work remain gated until semantic correctness, scope policy and package tests are green.

## 2. Verified repository baseline

| Item | Observation |
|---|---|
| Repository | `UniAiOwner/UniForge-2.0` |
| Baseline branch | `master` |
| Baseline SHA | `c604e47786ec382a3bbe70e00bd069484b791920` |
| Package Python requirement | `>=3.11` |
| Core declared dependencies | Typer, Rich, Pydantic |
| Baseline schema sequence | v1 through v10 |
| Feature branch schema | v11 adds semantic predicate policy registry |
| External graph/ML dependencies | Not present in core package dependencies |
| Test evidence | CI run 50354512234: 88 passed, 2 failed in UniMemory package job |

## 3. Existing capability map and Uni-GIF placement

| Existing subsystem | Current responsibility | Uni-GIF relationship |
|---|---|---|
| `db.py` | SQLite connection modes, migrations, transactions, FTS5 and schema | Remains authoritative storage foundation |
| `semantic.py` | Semantic facts, entity resolution, bounded graph traversal, PPR | Source graph and deterministic baseline |
| `retriever.py` | Multi-tier FTS/BM25 recall and PPR-associated facts | Existing recall engine; later router integration point |
| `engine.py` | Public orchestration, health, sync and memory APIs | Stable public boundary |
| `project_intelligence/engine.py` | UM-PIE ingestion and processing lifecycle | Source-grounded project knowledge input |
| `extractor.py` / `authority.py` | Deterministic extraction and source authority | Trusted ingestion layer |
| `reconciler.py` | Conflict, supersession and temporal reconciliation | Governed knowledge state before projection |
| `context_retriever.py` | Project-scoped context assembly | Retrieval consumer and baseline |
| `impact.py` / `traceability.py` | Change impact and requirement traceability | Graph intelligence consumers |
| `proposals.py` | Proposal lifecycle, approval and integration | Governance gate for proposed knowledge changes |
| `event_security.py` | Signed event handling, replay protection and key lifecycle | Event trust boundary |
| `registry.py` / `global_intelligence.py` | Project isolation and governed cross-project aggregation | Scope boundary for graph projections |
| `unigov_adapter.py` | Read-only UniGov snapshot integration | Policy/evidence input |

## 4. Critical findings and required controls

### F-01 — Predicate cardinality
Original finding: `add_fact()` retired every current fact with the same subject and predicate when object differed.

Implementation slice: schema v11 adds `semantic_predicate_policies`; policy API supports FUNCTIONAL and MULTI. Unknown predicates default to MULTI to prevent accidental loss. Existing `version` is seeded FUNCTIONAL.

**Remaining issue:** CI surfaced a compatibility expectation for `uses_memory_architecture`: existing behavior expects a new value to retire the previous one. This predicate must be reviewed and explicitly classified if its domain contract is functional. All other call sites require inventory before P1 closure.

### F-02 — Generic PPR projection discards edge semantics
PPR currently uses an undirected/tuple representation and cannot serve as a general typed graph contract.

Implementation slice adds `get_typed_local_neighborhood()`, returning directed SemanticFact records with predicate, provenance, authority and temporal metadata. Legacy PPR remains unchanged for compatibility.

### F-03 — PPR/project scope policy
Core `semantic_triplets` do not carry project_scope; facts are global within a database instance. ProjectRegistry creates physically isolated per-project intelligence databases. This is not evidence of cross-project database leakage. However, project-scoped retrieval and unscoped semantic PPR need an explicit product policy.

**Remaining issue:** scope must be carried through seed resolution, edge expansion, cache identity, snapshot identity and result evidence. This is a P1 blocker before P2.

### F-04 — Core graph and UM-PIE project graph have different isolation models
No implicit union of global core facts, project knowledge and multiple project databases. Projection source must be explicitly global, single-project or an approved aggregate.

### F-05 — ASCII-centric tokenization
Current query tokenization can omit Hindi/Devanagari terms. Track as a separate retrieval-quality workstream; graph ML does not solve text-language understanding.

### F-06 — Cross-tier score calibration
BM25, PPR and model scores are not presumed comparable. Keep raw scores, calibrated confidence, source authority and evidence quality as distinct dimensions.

### F-07 — Historical planning documents
Older DAG/blueprint artifacts describe earlier baselines. They are marked historical/reconciled; preserve their evidence and do not treat them as current package inventories.

### F-08 — Existing UM-PIE/UPIS governance depth
Uni-GIF must consume existing validated state and emit evidence-linked prediction candidates. It must not duplicate ingestion, approval or signed-event security.

### F-09 — Existing graph simulation performance
Latest UniMemory package CI failed the synthetic graph benchmark: `simulate_architecture_change` measured 54,591 ms against a 2,000 ms assertion. This is an existing performance gate surfaced by the package run; it must be profiled and fixed without weakening the test threshold.

## 5. Target architecture and non-negotiable boundaries

1. Core UniMemory/UM-PIE/UPIS remain authoritative.
2. Graph projection is read-only, versioned, deterministic and rebuildable.
3. Every edge preserves predicate, direction, provenance, authority, valid-time, transaction-time and scope.
4. Every result binds to a project scope and snapshot ID.
5. Predictions are not facts; no automatic entity merge or memory promotion.
6. Existing UPIS proposal/approval path remains the only route for authoritative changes.
7. Core UniMemory remains usable with every optional ML engine absent.
8. Heavy frameworks run in isolated, pinned workers, not mandatory core dependencies.

## 6. Recommended implementation location

```text
packages/unimemory/src/unimemory/graph_intelligence/
    contracts.py
    projection/
    registry/
    orchestration/
    evidence/
    benchmarks/
    adapters/  # create per adapter only after experiment approval
```

Do not move existing modules in the first release. Begin with contracts and read-only projection only after P1 closes.

## 7. CI evidence and current status

Workflow run: [50354512234](https://github.com/UniAiOwner/UniForge-2.0/actions/runs/50354512234)

**UniMemory package job:** FAILED — 88 passed, 2 failed.
- `test_semantic_graph_and_bitemporal_evolution`: legacy `uses_memory_architecture` cardinality expectation not explicitly represented in the new policy table.
- `test_p5_synthetic_graph_performance_benchmarks`: architecture simulation took 54,591 ms against a 2,000 ms test limit.

Critical Ruff gate and full Ruff on changed files passed in this run.

**Monorepo job:** FAILED — 467 passed, 6 skipped, 8 failed. Failures are outside the UniMemory package and include UniExec sandbox/timeouts, self-learning symlink handling, UI designer build-gate expectation and dialogue/MCP integration. These should be triaged separately; do not conflate them with Uni-GIF package correctness.

## 8. Implementation status

| Work item | Status | Closure evidence |
|---|---|---|
| Schema v11 predicate policy registry | Implemented | `db.py` |
| Unknown predicates default MULTI | Implemented | `semantic.py` |
| Explicit FUNCTIONAL policy with history retirement | Implemented | `semantic.py` |
| Typed/directed neighborhood retrieval | Implemented | `semantic.py` |
| Bitemporal entity resolution | Implemented | `semantic.py` |
| Cardinality and typed traversal tests | Added; suite not green | Latest CI |
| Legacy predicate call-site inventory | Open | Call-site audit + tests |
| Scope-aware graph traversal contract | Open | P1 adversarial isolation tests |
| Simulation performance regression | Open | Profile + optimized benchmark |
| Read-only projection | Not started; blocked by P1 | P1 exit gate |
| Engine registry/model adapters | Not started; blocked by P2/P3 | Approved experiments |

## 9. Audit limitations

- Baseline source inspection was against the specified master SHA.
- CI evidence is for the feature branch checkpoint, not a certification of master.
- The failed package suite is not represented as a pass.
- Performance timing is CI-environment evidence and must be reproduced/profiled before assigning a root cause.
- No claim is made that model candidates are production-ready.

## 10. Decision

**APPROVE staged architecture and P0/P1 implementation; HOLD P2 projection and all model runtime integration until P1 gates pass.**

The full execution sequence, acceptance criteria, risk register and decision log are maintained in [UM-GIF Master Plan](./UM_GIF_MASTER_PLAN.md).
