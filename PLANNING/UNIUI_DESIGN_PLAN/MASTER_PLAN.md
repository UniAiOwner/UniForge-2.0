# UniDesign — Master Vision and Plan

**Document status:** Draft 0.1.0  
**Decision status:** Vision proposal; not a frozen constitution.

## 1. Vision

Create a new experience paradigm in which software does not merely display screens. It understands the user's current intent, organizes information and capabilities around that intent, and adapts within predictable, explainable and user-governed boundaries.

**Positioning:** UniDesign — The Adaptive Experience Architecture.  
**Design ambition:** Intelligence with Human Warmth.

The ambition is not to create another component library or theme pack. UniDesign should define an architecture that connects intent, context, experience reasoning, validated composition, platform rendering and outcome learning.

## 2. Scope

UniDesign has two intended audiences:

- **Internal ecosystem:** UniCortex, UniRetail, UniMed, UniGuard, UniForge and AiForge may consume shared principles, specifications, SDKs or renderers where appropriate.
- **External ecosystem:** developers and product teams may eventually use documented contracts, SDKs, conformance tooling and component registries.

UniDesign is an independent platform. No consuming product owns its constitution or core contracts.

## 3. Proposed paradigm: Intent-Centric Experience Architecture (ICEA)

Traditional design systems primarily standardize visual tokens, components and interaction patterns. ICEA proposes an additional architectural layer: the experience is composed and adapted around a declared task and its relevant context.

A conceptual experience cycle:

1. Understand intent and goal hierarchy.
2. Gather permitted, relevant context.
3. Determine the user's current experience needs.
4. Propose an experience plan using typed, approved structures.
5. Validate policy, accessibility, data contracts and platform constraints.
6. Render through deterministic platform adapters.
7. Explain meaningful adaptations and observe outcomes.
8. Improve proposals without bypassing governance.

## 4. Constitutional principles — proposed

1. **Intent First:** organize experiences around the user's goal, not internal system structure.
2. **Context Awareness:** use relevant context, not indiscriminate personalization.
3. **Human Sovereignty:** preserve user agency, override and control.
4. **Predictable Adaptation:** changes must be bounded, understandable and reversible where possible.
5. **Progressive Complexity:** reveal complexity when it helps the task.
6. **Persistent Mental Model:** preserve stable navigation and conceptual continuity.
7. **Multimodal Equality:** touch, pointer, keyboard, voice and assistive input are first-class.
8. **Accessibility by Design:** accessibility is a system constraint, not a final polish step.
9. **Explainable Intelligence:** meaningful changes should have understandable reasons.
10. **Privacy by Architecture:** minimize collection, retention and inference; distinguish explicit preferences from inferred signals.
11. **Cross-Platform Continuity:** preserve semantics across platforms while respecting native conventions.
12. **Graceful Degradation:** core workflows remain usable when intelligence, network or advanced rendering is unavailable.
13. **No Silent Consequential Actions:** adaptation cannot silently execute financial, permission, data-destructive or other consequential actions.

## 5. Conceptual experience states

These are experience modes, not fixed screens:

- **Discover:** orient, explore and understand available capabilities.
- **Focus:** concentrate on a goal and its relevant information.
- **Operate:** perform a task through clear, efficient controls.
- **Understand:** inspect evidence, status, reasoning and outcomes.

A single application may move between these modes without losing the user's mental model.

## 6. Differentiation

The primary differentiator is **adaptive intelligence under explicit governance**.

Adaptation dimensions:
- Structural — arrangement and grouping.
- Informational — relevance, detail and prioritization.
- Functional — approved capabilities surfaced for the task.
- Interactional — input and control patterns.
- Visual — density, emphasis and presentation.

Adaptation levels:
- **L0 Stable:** core navigation and workflows remain consistent.
- **L1 Assistive:** highlight, annotate or recommend.
- **L2 Adaptive:** apply bounded, reversible layout and density changes.
- **L3 Generative:** compose task-specific experiences only from approved, typed components and validated contracts.

L3 does not mean arbitrary AI-generated executable UI code.

## 7. Experience adaptation lifecycle

**Observe → Interpret → Propose → Evaluate → Authorize → Apply → Explain → Evaluate Outcome**

The runtime must separate:
- Experience state (what is shown and how it is arranged).
- Application state (business data and workflow state).
- Authorization state (what the user or policy permits).
- Transaction state (whether an operation has actually been committed).

Changing one must not implicitly mutate another.

## 8. Product and platform strategy

Initial platform targets:
- Android: Kotlin + Jetpack Compose.
- Web: TypeScript + React.
- Desktop: platform adapter selected after feasibility research.
- Spatial/XR: future research, not a P0 dependency.

Native platform conventions and accessibility APIs take precedence over visual uniformity.

## 9. Flagship pilot

**UniCortex** is the proposed flagship validation environment because it can demonstrate complex, intelligence-rich workspaces. It is a pilot consumer, not the owner or definition of UniDesign.

The pilot must test the same experience contract across stable, assistive, adaptive and constrained generative states. It must measure task completion, errors, reversals, adaptation rejection, comprehension and accessibility.

## 10. Success criteria

The system should demonstrate:
- Faster or more reliable task completion without reducing user control.
- Lower navigation and information-search effort.
- High predictability and low unwanted adaptation.
- Clear explanation and easy reversal of nontrivial changes.
- Consistent semantics across supported platforms.
- Accessibility conformance and graceful operation without AI/network access.
- No unauthorized business-state, permission or transaction changes.

Numeric thresholds will be defined during pilot requirements and baseline measurement, not invented in this draft.
