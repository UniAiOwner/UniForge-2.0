# 01_VISION_AND_CONSTRAINTS — Vision, Personas & Constitutional Hard Constraints
**Project:** UniForge-2.0-offline  
**Architectural Layer:** `LAYER_1_DOMAIN`  
**Dimension Overview:** Core problem statement, target personas, non-goals, and non-negotiable architectural laws.

---

### Live Tasks in this Dimension
- [ ] **M1-AUDIT-00** (`PENDING`): Capability and Ownership Audit
- [ ] **M1-AUDIT-02** (`READY`): Reconcile Documentation Inconsistencies
- [ ] **M2-ARCH-00** (`PENDING`): Architecture and Contract Design

### Locked Project Constraints
- Constitutional Law-000: Zero Shortcuts, Zero @Suppress allowed.
- Maximum of four direct pillar dependencies.
- Must be deterministic and reproducible for fixed inputs.
- Must maintain temporal partitioning (no future leakage in historical reconstruction).
- Must not import from uniforge/ inside the pillar source.
- Must not treat forecasts as proofs; all inferences must link to source evidence.
- No new package (packages/unitie/) until Rule-of-Three qualification is met.
- UniTIE must not duplicate existing pillar functionality (UniMemory, UniGov, UniReview, etc.).
- UniTIE must not self-authorize, self-verify, or bypass UniExec/UniGov controls.
- Universal Portability: Zero hardcoded project paths; dynamic relative workspace resolution.

### Modular Specifications in this Dimension
- [01_Core_Vision_and_Product_Philosophy.md](./01_Core_Vision_and_Product_Philosophy.md): Core Vision, Operating Philosophy & Continuity Layer
- [02_User_Personas_and_Shopfront_Reality.md](./02_User_Personas_and_Shopfront_Reality.md): User Personas, Shopfront Realities & Ground Constraints
- [03_Constitutional_Invariants_and_Laws.md](./03_Constitutional_Invariants_and_Laws.md): Constitutional Laws, Strict Engineering Rules & Invariants
- [04_System_Boundaries_and_Non_Goals.md](./04_System_Boundaries_and_Non_Goals.md): System Boundaries, Scope Limits & Explicit Non-Goals
