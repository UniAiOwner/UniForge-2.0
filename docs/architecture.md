# Architecture

UniForge 2.0 is organized around nine core pillars plus supporting capabilities. The goal is explicit separation of responsibilities—not nine independent agents duplicating the same work.

## The nine pillars

| Pillar | Package | Primary responsibility |
|---|---|---|
| UniGov | `packages/unigov` | Governed task lifecycle, state transitions, checkpoints, policy and drift gates |
| UniSkill | `packages/uniskill` | Skill manifest contracts, trust evaluation, discovery and routing |
| UniMemory | `packages/unimemory` | Persistent memory, hybrid retrieval, graph context and procedural records |
| UniVerify | `packages/univerify` | Static analysis, invariants, formal checks and cryptographic attestation |
| UniExec | `packages/uniexec` | Capability-based isolated workload execution |
| UniBus | `packages/unibus` | Local IPC and coordination primitives |
| UniWatch | `packages/uniwatch` | Workspace observation and file-change/drift signals |
| Sovereign Triad | `packages/triad` | Specialist analysis for Python, Kotlin and security |
| Deliberation Engine | `packages/deliberation` | Structured deliberation, critique and planning |

**UniReview** is a quality-review capability. It is not a tenth pillar.

## Decision boundaries

### UniVerify: evidence decision

UniVerify produces a verification decision such as `PASS`, `FAIL`, `INCOMPLETE` or `INVALID`. Its result describes the verification evidence and artifact examined.

### UniGov: policy decision

UniGov governs whether an operation is allowed under current policy and task state (for example, `ALLOW`, `DENY`, `HOLD` or escalation). A verification PASS does not itself authorize an action.

### UniReview: quality assessment

UniReview assesses engineering quality and may propose a minimal remediation plan. A quality score cannot override verification or governance.

## Responsibility flow

```mermaid
flowchart LR
 M["UniMemory"] --> S["UniSkill"]
 S --> G["UniGov"]
 G --> D["Deliberation + Triad"]
 D --> X["UniExec"]
 X --> V["UniVerify"]
 V --> R["UniReview"]
 R --> H["Human / policy gate"]
 W["UniWatch"] -. observes .-> X
 B["UniBus"] -. coordinates .-> G
 B -.-> V
 B -.-> R
```

This is a conceptual responsibility flow. Integration depth varies by command and task type; consult implementation, tests and certification reports for specific guarantees.
