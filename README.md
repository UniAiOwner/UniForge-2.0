<!-- UniForge documentation landing page; metrics are dated evidence snapshots. -->
<div align="center">

<img src="assets/uniforge_banner.svg" alt="UniForge — Governed Engineering System" width="100%" />

# UniForge 2.0

### A governed engineering system for AI-assisted software work.

**Plan with context. Execute inside boundaries. Verify with evidence. Review before release.**

[Why UniForge](#why-uniforge) · [Engineering loop](#engineering-loop) · [Architecture](#architecture) · [Quickstart](#quickstart) · [Documentation](docs/README.md)

[![Python](https://img.shields.io/badge/Python-%E2%89%A53.11-3776AB?style=flat-square&logo=python)](pyproject.toml)
[![CI](https://img.shields.io/github/actions/workflow/status/UniAiOwner/UniForge-2.0/ci.yml?branch=master&style=flat-square&label=CI)](.github/workflows)
[![Stars](https://img.shields.io/github/stars/UniAiOwner/UniForge-2.0?style=flat-square)](https://github.com/UniAiOwner/UniForge-2.0/stargazers)
[![License](https://img.shields.io/badge/License-see_repository-64748b?style=flat-square)](LICENSE)

</div>

---

> **The idea:** an AI coding workflow should not be a black box with a terminal attached. It should have explicit task state, bounded execution, independently checkable evidence, observable changes, and a human-controlled release boundary.

## Why UniForge?

AI agents can generate code quickly. Engineering teams still need to know whether the work respected constraints, ran inside an actual isolation boundary, was verified against the delivered artifact, can be rolled back safely, and is authorized for release.

UniForge brings those controls into one engineering workflow.

| Concern | Capability |
|---|---|
| Lost project context | **UniMemory** — structured memory, retrieval and provenance-aware context |
| Uncontrolled task lifecycle | **UniGov** — task state, DAGs, policy gates and checkpoints |
| Capability discovery | **UniSkill** — skill contracts, trust checks and routing |
| Unsafe execution | **UniExec** — Linux Bubblewrap sandbox, capability access and audit trail |
| Weak verification | **UniVerify** — layered analysis, invariants, formal checks and attestations |
| Change monitoring | **UniWatch** — file-system monitoring and drift signals |
| Component coordination | **UniBus** — local IPC and coordination primitives |
| Specialist planning | **Sovereign Triad + Deliberation Engine** |
| Engineering quality feedback | **UniReview** — quality assessment and approval-gated remediation |

These are cooperating components—not a claim that every task currently runs end-to-end without human intervention.

## Engineering loop

```mermaid
flowchart TD
 A["Developer / Agent submits task"] --> B["UniMemory retrieves context"]
 B --> C["UniSkill routes trusted capability"]
 C --> D["UniGov establishes task + checkpoints"]
 D --> E["Deliberation / Triad plan and critique"]
 E --> F["UniExec bounded sandbox execution"]
 F --> G["UniVerify checks artifact + evidence"]
 G --> H["UniReview assesses engineering quality"]
 H --> I{"Policy and approval gates satisfied?"}
 I -->|No| J["HOLD / findings / approval"]
 J --> D
 I -->|Yes| K["Human-controlled completion or release"]
 F -. observes .-> L["UniWatch"]
 L -. change signals .-> G
 D -. events .-> M["UniBus"]
 G -. verification events .-> M
 H -. review events .-> M
```

1. **Understand** — recover relevant project context and constraints.
2. **Select** — discover a suitable capability and validate its trust contract.
3. **Govern** — establish task state, acceptance criteria, dependencies and checkpoints.
4. **Reason** — plan, challenge assumptions and identify risk.
5. **Execute** — perform allowed work inside the configured boundary.
6. **Verify** — run relevant tests, static analysis and formal/invariant checks.
7. **Review** — assess engineering quality separately from correctness.
8. **Decide** — hold, request approval or complete under policy.

**Verification is not authorization.** A technical PASS does not itself grant permission for a sensitive operation.

## Architecture

UniForge has **nine core pillars**. UniReview is a quality-review capability, not a tenth pillar.

| Pillar | Package | Responsibility |
|---|---|---|
| 1. Governance | `packages/unigov` | Governed lifecycle, task state, checkpoints and policy/drift gates |
| 2. Skill Intelligence | `packages/uniskill` | Skill contracts, trust evaluation, discovery and routing |
| 3. Memory | `packages/unimemory` | Persistent memory, FTS5, graph retrieval and procedural records |
| 4. Verification | `packages/univerify` | Static analysis, invariants, formal checks and attestation |
| 5. Execution | `packages/uniexec` | Capability-based isolated workload execution |
| 6. Coordination | `packages/unibus` | Unix-domain-socket IPC and coordination |
| 7. Watchdog | `packages/uniwatch` | Workspace observation and drift signals |
| 8. Specialist Triad | `packages/triad` | Python, Kotlin and security-focused specialist analysis |
| 9. Deliberation | `packages/deliberation` | Structured councils, critique and planning |

### Keep decisions separate

- **UniVerify:** Is the artifact supported by acceptable verification evidence?
- **UniReview:** How strong is the engineering quality, and what material improvements are justified?
- **UniGov:** Is the requested operation permitted under current policy and task state?

A quality score cannot override failed verification; verification cannot override governance authorization.

## Security and trust boundaries

- **Fail closed:** required sandbox isolation is not silently replaced by host execution.
- **Capability-based access:** workload permissions are granted through explicit policy/session boundaries.
- **Evidence-bound verification:** results are tied to the artifact and evidence examined.
- **Human-controlled sensitive operations:** production credentials and high-impact actions require explicit authorization.
- **Constrained remediation:** UniReview remediation is approval-gated; failed post-change tests are expected to trigger rollback.
- **Observable state:** task state, events, audit trails and workspace changes are inspectable.

### UniExec Linux prerequisites

The hardened Linux backend depends on Bubblewrap, libseccomp and a delegated cgroup v2 parent with required controllers. UniExec does not modify systemd or host cgroup delegation. If isolation is unavailable, execution fails closed.

Documented limitations include no Windows isolation backend and no enforced cgroup `io.max` bandwidth/IOPS control. See [UniExec guide](packages/uniexec/README.md).

## Evidence, not hype

These are repository-reported test snapshots from specific environments—not universal guarantees.

| Evidence | Reported result | Context |
|---|---:|---|
| Monorepo test suite | **639 passed** | PR #7; live cgroup v2 delegation enabled |
| UniExec UE-SCC 1.1 | **196 passed, 0 skipped** | Privileged Linux with delegated cgroup v2; PR #8 |
| UniForge diagnostics | **17/17** | ISC-01 certification evidence |
| UniMemory 2.0 | **42/42** | PR #3 package hardening |
| UniVerify package | **136 passed** | UV-C5 report |

Evidence:
- [ISC-01 master certification report](PLANNING/ISC_01_MASTER_CERTIFICATION_REPORT.md)
- [639-test monorepo result — PR #7](https://github.com/UniAiOwner/UniForge-2.0/pull/7)
- [UniExec UE-SCC 1.1 — PR #8](https://github.com/UniAiOwner/UniForge-2.0/pull/8)
- [UniMemory 2.0 hardening — PR #3](https://github.com/UniAiOwner/UniForge-2.0/pull/3)
- [UniVerify UV-C5 independent release audit](packages/univerify/PLANNING/UV_C5_INDEPENDENT_RELEASE_AUDIT.md)

**Release caveat:** UV-C5 records `CONDITIONAL / PENDING_C4_AC_03_PROD_KEY`. Production Ed25519 private-key provisioning was not executed; explicit authorization, approved filesystem provisioning and subsequent verification remain required. Passing tests do not imply unconditional production certification.

## Quickstart

### Requirements

- Python **3.11+** (root `pyproject.toml`).
- Linux for the hardened Bubblewrap execution backend.
- `uv` or `pip`.
- Bubblewrap, libseccomp and delegated cgroup v2 for isolated UniExec workloads.

### Clone and install

```bash
git clone https://github.com/UniAiOwner/UniForge-2.0.git
cd UniForge-2.0

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[all]"
```

The root `[all]` extra declares optional packages; it does not install OS-level sandbox prerequisites. For local editable source-package development, follow [Installation & setup](docs/getting-started.md).

### First commands

```bash
uniforge --help
uniforge doctor
uniforge status
uniforge test
uniforge activate
```

Command availability can depend on installed extras and workspace integrations. Run `uniforge doctor` and inspect `uniforge --help` on the target machine before enabling agent writes.

## A bounded end-to-end demonstration

UED-01 exercised one controlled task in an isolated temporary repository: memory recall, skill routing, governance initialization, sandboxed test execution, deliberately failed edit and exact rollback, a clean fix, multi-language static analysis, ephemeral test attestation and a human-controlled commit gate.

This is integration evidence for **one bounded scenario**, not proof that all pillars autonomously solve arbitrary tasks or that production credential provisioning is complete.

## Documentation map

| Guide | Contents |
|---|---|
| [Documentation home](docs/README.md) | Complete guide index |
| [Getting started](docs/getting-started.md) | Environment, installation and first commands |
| [Architecture](docs/architecture.md) | Pillars, roles and decision boundaries |
| [Engineering workflow](docs/workflow.md) | Task lifecycle, failure path and human gates |
| [Security model](docs/security.md) | Sandbox assumptions and limitations |
| [Verification & evidence](docs/verification.md) | Tests, diagnostics and release caveats |
| [UniReview](docs/unireview.md) | Quality scoring and approved remediation |
| [Contributing](CONTRIBUTING.md) | Contribution and validation standards |

## Who should explore UniForge?

Developers and engineering teams interested in AI-assisted development with explicit governance, persistent project context, sandboxed execution, inspectable verification and human approval boundaries.

UniForge is an actively evolving engineering project. Review the security model, open issues and current release evidence before using it for sensitive workloads.

## Project principles

1. Evidence before claims.
2. Least privilege before convenience.
3. Verification separate from authorization.
4. Minimal remediation before broad rewrites.
5. Human control over high-impact operations.
6. No feature expansion without a demonstrated need.

## License, security and support

- License: see [LICENSE](LICENSE), if present in the repository.
- Issues: [GitHub Issues](https://github.com/UniAiOwner/UniForge-2.0/issues).
- Contributions: [CONTRIBUTING.md](CONTRIBUTING.md).
- Security: use GitHub's private vulnerability reporting if enabled for this repository.

---

<div align="center">

**Build with context. Execute with boundaries. Verify with evidence.**

<sub>UniForge 2.0 · An engineering system in active development</sub>

</div>
