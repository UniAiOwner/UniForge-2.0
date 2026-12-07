# UniSkill Hardening — Phase 0 and Phase 1 Baseline

Status: Initial engineering baseline  
Base branch: master  
Base commit: 1083db641d43493a6cca673b720d3ff14aaaa921  
Implementation branch: feature/uniskill-hardening

## 1. Authority boundaries

- UniSkill owns skill discovery, manifest contracts, dependency composition, evaluation, and learning.
- UniGov 2.1 owns policy decisions, lifecycle authorization, and human approval.
- UniExec owns isolated execution. UniSkill must not provide a host-process fallback.
- UniVerify owns independent verification and evidence attestation.

A reference to an approval or verification result is not proof by itself. Integrations must resolve references against the issuing authority and bind them to the exact skill identity, version, and artifact digest.

## 2. Baseline facts

The master ref was inspected before implementation and resolved to the base commit above. The UniSkill package contains source modules, tests, package metadata, README, and PLANNING materials.

The project owner reports that the local baseline currently has 26 passing tests. This is recorded as owner-provided baseline information; it has not been independently re-executed by this remote repository operation. A reproducible CI run and exact command/output must be attached before claiming a verified baseline.

## 3. Confirmed P0 regression targets

| ID | Location | Defect | Required regression assertion |
|---|---|---|---|
| US-P0-01 | cli.py:303 | Parity reads drift while audit returns mismatch fields, allowing false zero-drift reporting | Non-empty mismatches produce non-zero drift and unhealthy status |
| US-P0-02 | linter.py:94 | Vehicle-metaphor tuple fields unpacked in the wrong order | Line, matched term, and source text remain correctly identified |
| US-P0-03 | elevate.py:299 | max(final_score, 100.0) forces a perfect score | A measured score below 100 remains below 100 |
| US-P0-04 | runner.py:59 | Direct subprocess.run creates an unsandboxed execution path | UniSkill fails closed or delegates to UniExec; no host fallback |
| US-P0-05 | sync.py:111 | Destination deleted before replacement copy completes | Failed staging/copy preserves the previous published target |
| US-P0-06 | economizer.py:152 | // 4 is a rough token heuristic presented as a token count | API/docs label it heuristic or use tokenizer-backed count |

These are regression targets, not claims that the defects have already been fixed.

## 4. Canonical contracts

### Skill Manifest Contract

Required fields: stable skill_id, strict SemVer version, full-artifact SHA-256 digest, provenance, dependencies, and declared capabilities. Artifact digest and canonical manifest digest are distinct.

### Skill Lifecycle Contract

DISCOVERED -> PARSED -> IDENTIFIED -> INTEGRITY_VERIFIED -> TRUST_VERIFIED -> DEPENDENCIES_RESOLVED -> COMPATIBILITY_TESTED -> GOVERNANCE_APPROVED -> AVAILABLE

DEPRECATED and REVOKED are control/terminal states. Transitions are ordered and fail closed. AVAILABLE requires recorded references for every mandatory gate.

### Skill Evidence Contract

- T0 — Unassessed: untrusted or user-supplied material.
- T1 — Source identified: source identity is recorded, not authenticated.
- T2 — Integrity verified: artifact digest checked by an identified verifier.
- T3 — Provenance attested: publisher/source provenance has an independently resolvable attestation.
- T4 — Behavior independently verified: capability behavior passed independent verification against the exact artifact digest.

Trust class and lifecycle state are separate dimensions. Trust does not equal approval; approval does not equal trust. T2+ evidence must identify a verifier and a resolvable verification reference. Integrations must authenticate issuers/verifiers rather than trusting self-asserted fields.

## 5. Initial implementation

- src/uniskill/contracts.py: manifest, provenance, dependency, SemVer and digest contracts.
- src/uniskill/evidence.py: evidence envelope, T0-T4 semantics, artifact binding and freshness checks.
- src/uniskill/lifecycle.py: ordered fail-closed lifecycle with append-only events and mandatory gate references.
- tests/test_contracts.py: contract and transition regression tests.

## 6. Verification status

This implementation is on the feature branch only and is not yet a verified release. Run the complete package test suite and CI; record exact command, environment, test count, and result. Do not claim a test passed unless its execution result is available.
