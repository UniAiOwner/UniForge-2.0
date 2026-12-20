# UniUI / UniDesign — Temporary Design Plan Workspace

**Status:** Exploratory planning baseline with user-approved visual direction; not yet an approved product implementation specification.  
**Working codename:** UniUI Design Plan  
**Intended platform identity:** UniDesign  
**Version:** 0.7.0-draft  
**Last reconciled:** 2026-12-21

## Purpose

This temporary workspace captures the emerging vision, research, architecture hypotheses, visual identity, governance constraints and phased execution plan for **UniDesign**.

UniDesign is intended to become an independent, reusable experience architecture and design ecosystem. It must not be implemented as a UniForge-specific UI framework or embedded inside UniCortex.

## Current north star

**UniDesign — The Adaptive Experience Architecture**

A human-centred, intelligence-native, cross-platform experience ecosystem that helps software understand intent, organize complexity and adapt predictably while preserving human agency.

Proposed paradigm: **Intent-Centric Experience Architecture (ICEA)**.  
Proposed adaptive runtime: **UniAER — UniDesign Adaptive Experience Runtime**.  
Proposed AI-to-renderer contract: typed **Experience Intermediate Representation (Experience IR)**.  
Proposed visual language: **Experience Material System (EMS)**.

These names and boundaries remain hypotheses until P0 research and architecture review are complete.

## Approved visual direction

The user has approved:
- **Visual direction:** Hybrid.
- **Interface feel:** Intelligent.
- **Information density:** Adaptive.
- **Flagship concept:** UniDesign Adaptive Business Dashboard.

The approved image is a visual north star, not a pixel-perfect template or a source of canonical business data. The detailed visual constitution formalizes the approved direction while exact tokens and component behaviours remain subject to specification and validation.

## Workspace contents

- [Master vision and plan](MASTER_PLAN.md)
- [Visual Constitution v1.0](VISUAL_CONSTITUTION.md)
- [Visual System Specification v1.0 draft](VISUAL_SYSTEM_SPECIFICATION.md)
- [Component Architecture v1.0 draft](COMPONENT_ARCHITECTURE.md)
- [Component Anatomy & State Matrix v1.0 draft](COMPONENT_ANATOMY_STATE_MATRIX.md)
- [Prior-art research and competitive landscape](PRIOR_ART_RESEARCH.md)
- [Protocol interoperability review](PROTOCOL_INTEROPERABILITY_REVIEW.md)
- [A2UI Android / Jetpack Compose feasibility assessment](A2UI_ANDROID_FEASIBILITY.md)
- [Human factors and adaptive interaction research](HUMAN_FACTORS_RESEARCH.md)
- [Architecture hypothesis](ARCHITECTURE.md)
- [Visual laboratory](VISUAL_LAB.md)
- [Execution roadmap and gates](ROADMAP.md)
- [Decision register](DECISIONS.md)

## Working rules

1. Treat architecture and implementation claims as proposals until evidence and decisions are recorded.
2. Preserve traceability: every major design decision should cite its rationale, alternatives and consequences.
3. Separate visual identity from adaptive runtime architecture.
4. Never allow an AI model to render arbitrary UI or execute unrestricted generated code.
5. Runtime adaptation must not silently mutate business data, permissions or consequential application state.
6. UniDesign remains independent; UniForge, AiForge and product applications may consume its contracts later.
7. Do not claim implementation, validation or conformance until evidence exists.
8. Keep this folder temporary until the UniDesign repository and governance model are formally established.
9. Prefer interoperability and reuse over creating a proprietary protocol without evidence of a concrete gap.
10. The approved visual reference guides atmosphere and design intent; it does not mandate identical layouts across products.
11. Treat numerical token values in draft specifications as candidates until contrast, localization, platform and user testing validate them.
12. Treat shared components as contracts with evidence, not merely reusable visual wrappers.
13. Component contracts cannot grant business or transaction authority to renderers or adaptive agents.

## Relationship to UniForge 2.0

This folder is a planning artifact stored in UniForge 2.0 for continuity and collaboration only. It does **not** make UniDesign a UniForge subsystem, create a runtime dependency, or authorize changes to UniForge packages, APIs, CLI behaviour or release status.

## Current status

- [x] Temporary planning workspace established on an isolated documentation branch.
- [x] Initial vision and architecture hypotheses captured.
- [x] Initial prior-art scan documented; deeper protocol and HCI research remains open.
- [x] Initial A2UI / AG-UI / MCP Apps protocol-layer comparison documented.
- [x] Official AndroidX A2UI Compose renderer, catalog model, protocol version and alpha release status assessed from primary documentation.
- [x] Initial human-factors synthesis added; full-text HCI source appraisal and user validation remain open.
- [x] User-approved visual direction recorded: Hybrid / Intelligent / Adaptive density.
- [x] Visual Constitution v1.0 formalization drafted and indexed.
- [x] Visual System Specification v1.0 draft created with candidate semantic tokens, scales, component contracts and conformance checklist.
- [x] Component Architecture v1.0 draft created with component taxonomy, state separation, adaptation permissions, event model and catalog governance.
- [x] Component Anatomy & State Matrix v1.0 draft created for 20 component families, including shared invariants and test matrix.
- [ ] Review Android Compose mappings and API signatures.
- [ ] Map WCAG 2.2 AA and applicable native accessibility requirements to concrete tests.
- [ ] Validate all palette pairs and finalize light/dark token mappings.
- [ ] Complete responsive patterns and platform mappings.
- [ ] Run isolated A2UI v0.9.1 Android compatibility spike; no production dependency authorized.
- [ ] Build native Compose component showcase and flagship interactive prototype.
- [ ] Validate L0–L3 behaviour, accessibility, user control and task outcomes.
- [ ] Experience policy/adaptation contract feasibility specification.
- [ ] UniAER threat, safety and adaptation-governance review.
- [ ] Independent architecture review.
- [ ] Decide whether to create a standalone UniDesign repository.
