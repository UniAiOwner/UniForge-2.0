# UF-OG-ADAPT-01 — ObjectGraph Adaptation Campaign Execution Charter

**Status:** FULLY AUTHORIZED — HIGH PRIORITY — ISOLATED CAMPAIGN  
**Authorization:** Founder approval received 2026-12-26  
**Target repository:** `UniAiOwner/UniForge-2.0`  
**Working branch:** `feat/uf-og-adapt-01-charter`  
**Baseline:** `master` at campaign branch creation  
**Canonical source policy:** Markdown remains canonical  
**Production migration:** Explicitly prohibited by this authorization

## 1. Mission

Evaluate and prototype ObjectGraph (`.og`) as an optional, derived knowledge representation and retrieval adapter for UniForge. Determine whether it improves retrieval accuracy, context efficiency, dependency resolution, provenance and agent task outcomes over the existing Markdown and selective-Markdown systems.

This campaign is not a mandate to replace Markdown, UniMemory, UniSkill, UniGov, UniVerify, or the existing progressive-context engine. It is not authorization to add a new top-level pillar or to migrate production knowledge.

## 2. Founder decisions and binding constraints

1. Inspect the existing UniAi architecture branch `architecture/uniai-native-selective-adaptation` first. This inspection has been completed and its principles are summarized in the companion UniAi alignment record.
2. Preserve Markdown as the canonical, human-maintainable source of truth.
3. Full authorization applies to research, architecture, isolated implementation, prototype testing, benchmarking, documentation and campaign branches.
4. No production migration, destructive conversion, production dependency, default-on activation, protected-branch merge, deployment, or canonical-source replacement is authorized.
5. No live personal memory database, secrets, credentials or private user data may be ingested into the experimental corpus.
6. No new paid infrastructure, hardware or cloud dependency is assumed. Keep the prototype CPU-first and local-first.
7. Existing governance and trust boundaries remain authoritative. Context selection and graph scopes do not grant execution permissions.
8. Preserve unrelated work and branches. Do not reset, force-push, or rebase other people's work.

## 3. Repository and architecture baseline

### 3.1 Working repository

`UniAiOwner/UniForge-2.0` is selected as the working target because the inspected `master` exposes the current modular monorepo, 11 pillar packages, package DAG gate, CI workflows, UniMemory graph-intelligence subsystem and progressive-context implementation.

The separate `UniAiOwner/UniForge` repository remains in scope for repository identity and canonical-history reconciliation. This charter does not assert that the two repositories are identical or that their Git histories are interchangeable.

### 3.2 Existing capabilities that must not be duplicated

- `packages/unigov/src/unigov/progressive_context.py`: deterministic candidate selection, staged loading, token/category budgets, provenance checks, secret redaction, workspace path confinement, expiry/relevance/deduplication checks and explicit exclusion reasons.
- `packages/unimemory/src/unimemory/graph_intelligence/`: graph contracts, projections, snapshots, graph engines, document retrieval, shadow evaluation and governed promotion mechanisms.
- `packages/uniskill/`: skill routing and progressive skill candidates.
- `packages/univerify/`: verification and evidence contracts.
- `packages/unigov/`: governance and task-DAG authority.

The existing progressive-context authority boundary is preserved: retrieved context informs execution; it does not grant governance permission or override pending authorization.

### 3.3 Branch hygiene

The existing `feat/uf-mote-adapt-01-phase1` branch was observed to be 358 commits behind current `master` at comparison time. Do not use it as the campaign base without an explicit, fresh reconciliation. Current campaign work starts from the current `master` baseline.

## 4. Hypothesis and research questions

**Primary hypothesis:** A typed, indexed ObjectGraph representation can improve selective knowledge discovery and dependency-aware retrieval for some agent tasks while preserving accuracy, provenance, authorization boundaries and Markdown round-trip fidelity.

Research questions:

1. Does `.og` add measurable value beyond the existing selective-Markdown retrieval pipeline?
2. Which paper/specification/Hachi features are mutually compatible, and which differ by version?
3. What are the syntax, schema, identity, edge, scope, index and dependency semantics?
4. Can a derived `.og` artifact be regenerated deterministically from Markdown?
5. How are edits, deletions, stale references, version conflicts and cache invalidation handled?
6. Does graph traversal improve multi-document tasks without introducing irrelevant context?
7. Can all retrieved nodes retain source path, source revision, content digest and retrieval provenance?
8. Can authorization be enforced outside the format and outside model-selected metadata?
9. What are the CPU, RAM, disk and latency costs on the existing target environment?

## 5. Architecture decision for the experiment

Do not create a new UniForge top-level pillar or a second graph database in this campaign.

Initial implementation location:

```text
experiments/
  uf-og-adapt-01/
    corpus/
    generated-og/
    fixtures/
    adapters/
    benchmarks/
    reports/
    schemas/
    README.md
```

The exact structure may be refined after repository conventions and test discovery are checked. Experimental code must not be imported by production package paths.

Prototype logical components:

- Markdown source inventory and deterministic source manifest.
- ObjectGraph parser/conformance adapter.
- Markdown-to-`.og` compiler (derived output only).
- Schema and semantic validator.
- Node/edge index builder.
- Deterministic dependency resolver.
- Context package adapter into the existing progressive-context contract.
- Provenance and integrity verifier.
- Benchmark harness and comparison reporter.

No bespoke vector database, new LLM dependency, new scheduler, or replacement orchestration layer is in scope.

## 6. Benchmark design

Compare three arms on the same frozen corpus and task set:

- **A — Markdown full-read:** existing canonical Markdown loaded in the baseline manner.
- **B — Selective Markdown:** existing UniForge progressive-context and retrieval mechanisms.
- **C — ObjectGraph:** derived `.og` index and selected-node retrieval, with results delivered through the existing context contract.

The comparison between B and C is the key test of ObjectGraph's incremental value. A-to-C alone is insufficient because it conflates the file format with selective retrieval.

### 6.1 Corpus

Start with a small, sanitized, reproducible corpus: 50 documents spanning small, medium, large, cross-linked, procedural, policy and architecture content. Use synthetic or public/non-sensitive fixtures. Include malformed and adversarial fixtures separately.

### 6.2 Tasks

Prepare at least 100 deterministic tasks covering:
- direct fact lookup;
- multi-node synthesis;
- dependency/prerequisite retrieval;
- policy constraint discovery;
- conflicting or superseded information;
- missing information and abstention;
- revision and stale-index detection;
- source/provenance verification;
- malformed graph and cycle handling;
- unauthorized-scope and prompt-injection cases.

Freeze corpus, questions, expected answers, scoring rubric and environment before comparing arms. Avoid tuning only against the test set.

### 6.3 Metrics

Report raw measurements and confidence/variance where appropriate:

- answer/retrieval correctness;
- task success and abstention correctness;
- token count using the same tokenizer or clearly labelled estimator;
- retrieval latency (p50/p95);
- CPU time, peak RSS and index size;
- dependency-resolution correctness;
- source and provenance coverage;
- conversion/round-trip preservation;
- stale-reference detection;
- cache invalidation correctness;
- scope-isolation and unauthorized retrieval results.

Provisional acceptance targets (to be ratified after baseline measurement):
- 100% preservation of supported Markdown content in conversion fixtures;
- >=95% retrieval correctness on the frozen task set;
- task success no more than 2 percentage points below selective-Markdown baseline;
- >=30% median token reduction versus selective-Markdown on tasks where ObjectGraph is expected to help;
- 100% correct dependency closure on valid benchmark graphs;
- zero unauthorized scope disclosures;
- zero integrity bypasses in adversarial tests;
- no unexplained regression in CPU/RAM/latency beyond a documented budget.

A target miss is evidence, not a reason to weaken the test. Record inconclusive outcomes honestly.

## 7. Security, governance and trust model

- `.og` role/scope metadata is descriptive input, never an authorization boundary.
- UniGov remains the policy authority; actual resource access must be enforced at the relevant tool, filesystem, database and process boundary.
- The resolver must apply a trusted scope supplied by the caller, not trust a scope claimed by a document or model.
- Treat imported document text, node content, labels, references and assertions as untrusted data.
- Do not execute embedded instructions, code or assertions during parsing.
- Assertions in a document are claims to validate, not proofs.
- Reject or safely quarantine malformed, cyclic, ambiguous, stale or digest-mismatched structures according to explicit policy.
- Preserve provenance to the canonical Markdown source, source revision, node identifier and content digest.
- Keep user/project partitions explicit; no cross-project retrieval by fallback.
- Apply secret redaction and workspace confinement before context delivery.
- Fail closed when source identity, authorization, integrity or scope cannot be established.

Adversarial test cases must include path traversal, forged node IDs, scope spoofing, prompt injection in node content, stale policies, hash mismatch, cycles, missing edges, duplicate IDs, parser resource exhaustion, cross-project references and cache poisoning.

## 8. Work packages and phases

### P0 — Research and evidence audit
- OG-001: Paper and claim review.
- OG-002: Specification grammar and semantics audit.
- OG-003: Hachi source and license/dependency audit.
- OG-004: Paper/spec/code version and conformance matrix.
- OG-005: Existing UniForge progressive-context and UniMemory graph capability map.
- OG-006: UniForge vs UniForge-2.0 repository identity/history reconciliation.
- OG-007: Benchmark methodology and limitations review.

**Exit:** evidence-backed feature map, version matrix, license disposition and no unresolved critical ambiguity in the prototype subset.

### P1 — Architecture and contracts
- OG-101: Experimental boundaries and module design.
- OG-102: Canonical Markdown source manifest.
- OG-103: Derived artifact identity and deterministic regeneration.
- OG-104: Node/edge/reference mapping.
- OG-105: Provenance and context-package contract.
- OG-106: Scope and authorization integration contract.
- OG-107: Error, versioning and invalidation policy.
- OG-108: Architecture decision records.

**Exit:** reviewed design; no production package dependency; compatibility with the current progressive-context contract demonstrated on paper.

### P2 — Isolated parser/compiler prototype
- OG-201: Parser and conformance fixtures.
- OG-202: Semantic validator.
- OG-203: Markdown-to-`.og` compiler.
- OG-204: Deterministic IDs and index.
- OG-205: Export/round-trip checks.
- OG-206: malformed-input and resource-bound tests.

**Exit:** reproducible, non-destructive conversion; all supported fixtures preserved; unsupported syntax clearly reported.

### P3 — Selective retrieval prototype
- OG-301: Index discovery.
- OG-302: Node resolver.
- OG-303: bounded dependency closure.
- OG-304: trusted-scope filtering.
- OG-305: budget-aware selection.
- OG-306: provenance and digest verification.
- OG-307: stale-index and cache invalidation.
- OG-308: adapter into existing progressive-context contract.

**Exit:** deterministic context packages; no authority escalation; correctness and provenance tests pass.

### P4 — Controlled agent integration experiment
- OG-401: UniSkill retrieval adapter experiment.
- OG-402: UniMemory document/graph retrieval comparison.
- OG-403: UniGov progressive-context adapter experiment.
- OG-404: UniVerify evidence checks.
- OG-405: UniExec runbook fixture experiment (read-only, no automatic execution).
- OG-406: cross-agent context-package contract.

**Exit:** consumers opt in explicitly in test/experiment environments; no production default change.

### P5 — Benchmark and independent assurance
- OG-501: frozen corpus/task suite.
- OG-502: A/B/C benchmark execution.
- OG-503: CPU/RAM/disk/latency profiling.
- OG-504: adversarial security suite.
- OG-505: independent reproduction and result review.
- OG-506: limitations and failure analysis.

**Exit:** reproducible reports, exact commit references, test commands, raw results and independent review.

### P6 — Adoption decision
- OG-601: adoption scorecard.
- OG-602: compatibility and maintenance-cost assessment.
- OG-603: adopt/adapt/defer/reject decision record.
- OG-604: separate proposal for any future production migration (requires new explicit authorization).

**Exit:** Founder-facing decision with evidence and unresolved risks. No migration is part of P6.

## 9. Roles and separation of duties

- **A0 Mission Director:** campaign scope, work sequencing, dependency tracking and decision log.
- **A3 Engineering:** research implementation, isolated parser/compiler/retrieval prototypes and reproducible test artifacts.
- **A4 Trust & Security:** threat model, trust-boundary review and adversarial testing.
- **A6 Independent Assurance:** independently reproduce benchmark claims and inspect evidence. A3 cannot self-certify.
- **UniGov:** retains authorization and policy decisions.
- **UniVerify:** validates test/evidence artifacts through trusted verification paths.
- **Founder:** retains approval over any production adoption, migration, protected-branch merge or external/high-impact action.

## 10. Integration with current UniForge work

- Preserve the existing package DAG and pillar qualification gates.
- Do not add a top-level package/pillar during the experiment.
- Do not duplicate `ProgressiveContextBuilder`, UniMemory graph projections or document retrieval.
- Treat `feat/uf-mote-adapt-01-phase1` as stale relative to the inspected current master; reconcile any useful work by evidence, not by using it as the base.
- Respect the root README-after-improvement invariant for any eventual code change.
- Use the repository's actual test, Ruff and documentation gates. Record which checks were actually run; do not infer test success from README metrics or `doctor` output.
- Before any source-code implementation, inspect current worktree/branch state in the real development environment and preserve unrelated/untracked changes.

## 11. UniAi Founder Edition alignment

The campaign is a UniForge engineering research effort. It does not change UniAi product identity, ACOA, Humanity Constitution, runtime authority or memory policy.

The Founder Edition's `architecture/uniai-native-selective-adaptation` branch remains the architectural reference for selective adaptation, independent trust, privacy and evidence gates. A companion alignment record is maintained separately in Founder Edition. The existing Founder Edition Phase 0 infrastructure audit remains open; this campaign does not mark it complete or approve any UniForge component for production reuse in UniAi.

Any future use of campaign results by UniAi must pass the Founder Edition's own source, security, license, portability, resource and privacy gates.

## 12. Milestones and reporting

Milestones are evidence-based, not calendar promises:
- M0: research baseline complete;
- M1: architecture/contract review complete;
- M2: isolated parser/compiler prototype;
- M3: selective retrieval adapter;
- M4: integration experiments;
- M5: benchmark and independent assurance;
- M6: adoption decision.

Every work item must record objective, scope/non-goals, dependencies, evidence links, verifiable acceptance criteria, risks, assumptions, unresolved decisions and next smallest action.

## 13. Stop conditions

Pause the affected work package if:
- source format semantics cannot be established;
- license terms do not permit the intended use;
- canonical Markdown cannot be preserved;
- parser/resolver behavior is nondeterministic without an explainable contract;
- scope isolation or provenance cannot be guaranteed;
- any route allows retrieval metadata to grant execution authority;
- critical/high security findings remain unresolved;
- prototype requires production data, paid infrastructure or unapproved privileges;
- campaign changes would conflict with active UniForge work or break package DAG/CI gates.

## 14. Explicit exclusions

This campaign does not authorize:
- production migration or canonical-source replacement;
- automatic conversion of existing UniForge or UniAi documentation;
- a new production graph database or top-level pillar;
- changes to UniGov trust roots, principal identity, SQLite ownership or security policy;
- automatic execution of retrieved runbooks;
- ingestion of personal memory, credentials or secrets;
- production deployment, protected-branch merge or release;
- claims of performance/security based only on the upstream paper or README.

## 15. Current status

**FULLY AUTHORIZED — HIGH PRIORITY — CHARTER BRANCH ONLY.**

Research, design, isolated prototype and benchmark work are authorized. This commit establishes the execution charter; it does not claim that implementation, tests, security review or benchmarks have already been completed.

**Markdown remains canonical. Production migration remains prohibited.**
