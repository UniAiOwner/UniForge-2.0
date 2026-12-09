<div align="center">

<img src="assets/uniforge_banner.svg" alt="UniForge 2.0 — Sovereign Autonomous Engineering Workbench" width="100%"/>

*UniForge unifies task governance (`UniGov`), codebase memory (`UniMemory`), formal & invariant verification (`UniVerify`), Bubblewrap sandboxing (`UniExec`), live AST watching (`UniWatch`), skill routing (`UniSkill`), UDS IPC (`UniBus`), specialist councils (`Sovereign Triad` & `Deliberation`), and autonomous Android UI/Application engineering (`UniUiDesigner` P0–P12) into one local-first CLI and MCP platform.*

</div>

---

## Architecture Overview

```mermaid
flowchart TD
A["uniforge activate / CLI"] --> B["UniGov Task DAG"]
B --> C["UniSkill + UniMemory"]
C --> D["UniExec Sandbox + UniWatch"]
D --> E["UniVerify Z3 + Law-000"]
E --> F["UniUiDesigner P0-P12"]
F --> G["Certification & Release"]
```

---

## Core Pillars & Modules

| # | Pillar | Location | Core Role |
| :-: | :--- | :--- | :--- |
| 1 | **UniGov** | `packages/unigov` | Task DAG, 15-Dim Vision Sync, AST Cache, Error Telemetry |
| 2 | **UniSkill** | `packages/uniskill` | Surgical Skill Router & SHA-256 Parity (`211/211` skills) |
| 3 | **UniMemory** | `packages/unimemory` | 5-Tier Living Memory (`brain_memory.db`) & SQLite WAL |
| 4 | **UniVerify** | `packages/univerify` | Z3 SMT Prover, Law-000 `InvariantGuard`, Artifact Scorer |
| 5 | **UniExec** | `packages/uniexec` | Linux Bubblewrap (`bwrap`) Sandboxed Execution Runtime |
| 6 | **UniBus** | `packages/unibus` | Unix Domain Socket IPC & File Work Mutex Bus |
| 7 | **UniWatch** | `packages/uniwatch` | Linux Inotify Continuous AST Sentinel |
| 8 | **Sovereign Triad** | `packages/triad` | Python + Kotlin + AppSec Specialist Council |
| 9 | **Deliberation** | `packages/deliberation` | Frontal Lobe Deliberative Councils & MCTS Planner |
| 10 | **UniUiDesigner** | `src/uniforge/ui_designer` | P0–P12 Autonomous UI, Adaptation, Visual QA & Android Engineering |

---

## Quick Start

```bash
# Activate governance, memory, and diagnostics in a project
uniforge activate

# Run holistic 17-pillar diagnostics
uniforge doctor

# Run isolated UI Designer & Android compatibility tests
UNICORTEX_BRAIN_MEMORY_DB=/tmp/uniforge_test_brain.db pytest tests/ui_designer/ tests/test_design_engine.py tests/test_android_engine.py -q
```

---

## Certification & Documentation

- **System Certification:** [UNIFORGE_SYSTEM_CERTIFICATION.md](UNIFORGE_SYSTEM_CERTIFICATION.md) — Current verdict: **`UNIFORGE_CONDITIONALLY_READY`** (`Implementation: 9.1/10`, `Verification: 8.4/10`)
- **Documentation Hub:** [docs/index.md](docs/index.md)
- **UniUiDesigner P0–P12 Guide:** [docs/unidesigner/overview.md](docs/unidesigner/overview.md)
- **Changelog:** [CHANGELOG.md](CHANGELOG.md)
