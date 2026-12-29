# UniDesign — Architecture Hypothesis

**Status:** Conceptual architecture; requires feasibility and threat-model review.

## 1. Ten proposed subsystems

1. **Experience Constitution** — principles, invariants, policy and governance.
2. **Intent Intelligence Engine** — intent classification, task decomposition and goal hierarchy.
3. **Context Engine** — permitted device, viewport, task, workflow, session and operational context.
4. **User Experience Model** — explicit preferences and carefully bounded, non-sensitive inferred signals.
5. **Experience Reasoning Engine** — proposes what to prioritize, reveal, group, expand or adapt.
6. **Experience Compiler** — validates typed experience descriptions and produces a constrained render plan.
7. **Design Runtime** — tokens, themes, components, layout and motion primitives.
8. **Interaction Runtime** — touch, pointer, keyboard, voice, assistive and approved agent interactions.
9. **Platform Rendering Adapters** — native Android, web and desktop renderers.
10. **Experience Observability & Learning** — task outcomes, adaptation quality, reversals and reliability.

Security, privacy, accessibility, policy enforcement and observability are cross-cutting requirements.

## 2. AI-to-renderer trust boundary

**Invariant:** AI must not directly render UI, write unrestricted executable UI code, or bypass platform and policy validation.

Proposed flow:

`Intent + permitted Context → Experience Proposal (typed IR) → Schema/Policy/A11y/Platform Validation → Approved Render Plan → Native Renderer`

The Experience IR should be:
- Typed and versioned.
- Declarative, not arbitrary executable code.
- Schema-validated.
- Bound to registered components and data contracts.
- Explicit about action intent, permissions and reversibility.
- Rejectable with machine-readable validation findings.
- Deterministically renderable for a given approved plan and platform capability set.

The compiler is a trust boundary, not a styling convenience.

## 3. Context dimensions

Candidate context dimensions:
- Device capability and input modality.
- Viewport and spatial constraints.
- Current task and goal hierarchy.
- Workflow and application state (read-only to the adaptation engine unless separately authorized).
- Session continuity.
- Environment constraints, where explicitly permitted.
- Operational context such as role and feature availability.

Avoid sensitive profiling. Explicit preferences must be distinguishable from inferred signals. Inferences should have confidence, provenance, expiry and user-control semantics.

## 4. UniAER — adaptive runtime

Proposed runtime: **UniAER (UniDesign Adaptive Experience Runtime)**.

The runtime may adapt:
- Structural composition.
- Information prominence and detail.
- Available approved functions.
- Interaction affordances.
- Visual density and emphasis.

### Authorization bands

| Change | Default authorization |
|---|---|
| Highlight relevant information | Automatic |
| Expand contextual details | Automatic, dismissible |
| Change noncritical density | Automatic, reversible |
| Reorganize a workspace | User preference or policy |
| Replace primary navigation | Explicit user approval |
| Change permissions | Explicit authorization flow |
| Execute financial/business action | Separate transaction authorization |

Adaptation authorization never substitutes for transaction authorization.

## 5. Stability Controller

A Stability Controller should reduce or suspend adaptation when:
- Context confidence is low.
- Adaptation frequency becomes disruptive.
- Users repeatedly reverse or reject changes.
- Task outcomes deteriorate.
- Platform constraints or accessibility checks fail.

The stable experience remains available as a fallback.

## 6. Validation pipeline

Every proposed experience should be checked for:
1. IR schema and version compatibility.
2. Component registry membership.
3. Data-contract validity and data minimization.
4. Action permission and authorization separation.
5. Accessibility semantics, focus order and contrast.
6. Layout bounds, responsive constraints and platform capabilities.
7. Performance budgets and graceful degradation.
8. Explainability and reversibility requirements.
9. Deterministic fallback behaviour.

Validation failure must produce a safe fallback, not a partially trusted UI.

## 7. Experience Material System (EMS)

EMS is a semantic visual-material model, not a mandatory aesthetic.

Proposed layers:
- Foundation: color, typography, spacing, geometry, elevation and motion.
- Semantic: surface, content, action, feedback and focus.
- Experience: discover, focus, analysis and operation.
- Platform: Android, web and desktop mappings.

Visual materials should communicate hierarchy and state. Avoid locking UniDesign to glassmorphism, neumorphism or any single visual trend.

## 8. Platform adapters

- Android adapter: Kotlin and Jetpack Compose; preserve native semantics and accessibility.
- Web adapter: TypeScript and React; preserve browser semantics and keyboard behaviour.
- Desktop adapter: choose technology after platform and capability research.

Shared contracts should standardize meaning, not force pixel-identical rendering.

## 9. Observability

Measure:
- Task success and completion time.
- Error and recovery rate.
- Adaptation acceptance and rejection.
- Reversal frequency.
- Time to locate critical information.
- User comprehension and perceived predictability.
- Accessibility failures.
- Runtime latency, resource usage and fallback frequency.

Do not optimize engagement or adaptation frequency as proxies for user benefit.
