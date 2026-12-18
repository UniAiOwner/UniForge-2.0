# Uni-GIF Deterministic Benchmark Lab Plan

**Workstream:** UM-NGFM-02 Phase 3 / UM-GIF-01 P3  
**Status:** Design baseline — implementation has not started  
**Branch:** `feat/um-gif-01-repo-fit-readme`  
**Primary rule:** no experimental graph model is eligible for promotion until it beats deterministic baselines on held-out, task-specific data without violating latency, memory, privacy or governance gates.

## 1. Goals and non-goals

### Goals
- Establish reproducible baselines for semantic retrieval, graph-neighborhood retrieval and dependency/link discovery.
- Measure whether typed/directed/bitemporal graph structure improves useful retrieval over existing FTS5/BM25 and PPR.
- Evaluate Hindi, Hinglish, Devanagari and English queries separately and in mixed-language cases.
- Prevent temporal, entity and project leakage between train/dev/test partitions.
- Produce evidence that supports an explicit Adopt / Restrict / Rework / Reject decision.

### Non-goals
- No NeoGFM, PyKEEN, TGN, GraphPFN or PyG dependency in the UniMemory runtime.
- No graph model on the interactive retrieval path.
- No model-generated fact writes or UPIS approvals.
- No production quality claims from synthetic-only benchmarks.
- No benchmark result is allowed to bypass evidence and consent gates.

## 2. Evaluation tracks

| Track | Task | Candidate systems |
|---|---|---|
| T1 — Text retrieval | Query to relevant memory/document/fact | FTS5/BM25 baseline; Unicode-aware FTS/tokenization variants |
| T2 — Graph retrieval | Seed entities to relevant multi-hop facts | Existing PPR; typed/directed PPR; bounded neighborhood expansion |
| T3 — Link prediction | Rank plausible missing relationships | Common Neighbors; Adamic-Adar; Resource Allocation |
| T4 — Impact discovery | Change/entity to affected components | Deterministic dependency traversal; typed directed graph traversal |
| T5 — Temporal retrieval | Retrieve facts valid/known at a specified time | Bitemporal SQL baseline; temporal graph traversal |
| T6 — Multilingual retrieval | English/Hindi/Hinglish/Devanagari query retrieval | Existing tokenizer; normalized/token-aware FTS5 candidates |

T1 and T6 must be evaluated independently from graph ranking. Graph models do not repair language tokenization.

## 3. Dataset design and leakage controls

Create versioned, inspectable datasets with:
- Stable opaque example IDs; no raw private project identifiers in benchmark exports.
- Query, seed entities, expected relevant fact/entity IDs, task label, language label, and evidence references.
- Dataset provenance, consent basis, generator/version, and a content digest.
- Explicit distinction between real de-identified/approved samples and synthetic fixtures.

Required splits:
1. **Temporal holdout:** training/dev facts precede test facts; future facts never appear in training graph state.
2. **Project/entity holdout:** at least one evaluation partition contains unseen projects or entities.
3. **Evidence holdout:** expected relevance is independently adjudicated and not derived from model output.
4. **Duplicate-family grouping:** near-duplicate facts and paraphrases stay in one split.
5. **No contributor overlap leakage:** where a task evaluates cross-project generalization, contributors or project families cannot leak across partitions.

Synthetic fixtures validate algorithm correctness only. They do not establish real-world retrieval quality.

## 4. Baselines and algorithm contracts

### Text baselines
- Existing FTS5/BM25 behavior, unchanged as the reference baseline.
- Unicode normalization and tokenization variants behind explicit benchmark switches.
- Hindi/Hinglish normalization must preserve original display text and never mutate authoritative memory.

### Graph baselines
- Existing PPR implementation (record its exact directionality and weighting).
- Typed/directed PPR candidate with explicit edge direction, predicate weights and temporal filtering.
- Bounded deterministic neighborhood expansion with stable tie-breaking.

### Link heuristics
- Common Neighbors.
- Adamic-Adar.
- Resource Allocation.

Heuristics may rank candidates only. They must not create facts, assert truth, or be treated as evidence.

### Impact and temporal baselines
- Existing deterministic dependency traversal.
- Typed predicate-constrained traversal.
- Bitemporal SQL selection as the authoritative temporal baseline.

Every candidate must document complexity, graph assumptions, directionality, temporal semantics, deterministic tie-breaks and max-work bounds.

## 5. Metrics

### Retrieval quality
- Recall@1, Recall@5, Recall@10.
- MRR.
- nDCG@5 and nDCG@10.
- Precision@k where labels support it.
- Per-language and per-task breakdowns; do not report only a pooled average.

### Operational cost
- p50 / p95 / p99 latency.
- Peak RSS and serialized snapshot size.
- Index/build time and incremental update cost.
- Candidate count, graph expansion count and timeout/truncation rate.

### Safety and governance
- Unauthorized cross-project exposure count (must be zero).
- Revoked-consent leakage count (must be zero).
- Invalid temporal fact inclusion count (must be zero).
- Evidence-less prediction promotion count (must be zero).
- Nondeterministic output rate (must be zero for deterministic baselines).

## 6. Acceptance gates

A candidate is not promoted merely because it improves one aggregate score.

- **Correctness:** all unit/invariant tests pass; output is deterministic.
- **Quality:** improvement over the strongest applicable baseline on held-out test sets, with confidence intervals and per-task/per-language reporting.
- **Regression guard:** no material regression in any protected high-priority slice.
- **Latency:** interactive retrieval target remains below 100 ms p95 on the declared reference environment; slower jobs must be explicitly asynchronous.
- **Resource:** memory and build budgets are declared before experiments; no Android/Poco F1 readiness claim without device measurements.
- **Governance:** zero privacy/consent/temporal violations.
- **Reproducibility:** dataset digest, code commit, environment lock, config and raw result artifacts are recorded.

A model experiment must demonstrate a clear margin over deterministic baselines and a practical operational advantage before an ADR can recommend promotion.

## 7. Experiment protocol

1. Freeze dataset version and split manifests.
2. Record baseline commit, environment and configuration.
3. Run each deterministic baseline with fixed seeds and bounded work.
4. Repeat runs to detect variance and nondeterminism.
5. Report per-track/per-language quality and latency.
6. Perform error analysis on false positives, false negatives and temporal mistakes.
7. Run privacy, consent and project-isolation adversarial tests.
8. Publish a machine-readable result bundle and concise report.
9. Only then consider one isolated experimental model as a separate shadow-only comparison.

## 8. Proposed implementation sequence

- **P3.0:** benchmark contracts, dataset manifest schema, result schema and deterministic runner.
- **P3.1:** freeze FTS5/BM25 and current PPR baselines.
- **P3.2:** implement/benchmark Common Neighbors, Adamic-Adar and Resource Allocation.
- **P3.3:** evaluate typed/directed/temporal PPR candidate.
- **P3.4:** multilingual tokenization audit and FTS5 retrieval variants.
- **P3.5:** held-out evaluation, leakage audit, performance report and ADR input.

Do not start P3 implementation until P2.4 package CI is green and the approval-ledger limitations are accurately recorded.

## 9. Open risks

- Existing PPR directionality and temporal behavior must be verified from implementation before defining expected outcomes.
- FTS5 tokenizer support may be insufficient for Hindi/Hinglish; normalization alone is not a tokenizer solution.
- Synthetic graph data can overstate link-prediction quality.
- Small held-out project counts can produce unstable metrics; report sample sizes and uncertainty.
- Benchmark labels can encode existing architecture bias; maintain independent adjudication.
- Actor-type checks in the aggregate approval ledger are not cryptographic principal authentication. Signed-event and trusted-identity integration remain open governance work.

## 10. Exit criteria

Phase 3 is complete only when:
- all six evaluation tracks have documented coverage or an explicit justified exclusion;
- deterministic baselines are reproducible;
- temporal/project/entity leakage audit passes;
- multilingual slices are reported separately;
- latency/resource metrics are available;
- privacy/consent invariants pass;
- an evidence-backed ADR recommends what should be retained, changed, or rejected.

**Current status:** plan only. No benchmark result or model advantage is claimed.
