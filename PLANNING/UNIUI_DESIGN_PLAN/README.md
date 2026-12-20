# UniUI / UniDesign — Temporary Design Plan Workspace

**Status:** Exploratory planning baseline; not an approved product specification.  
**Working codename:** UniUI Design Plan  
**Intended platform identity:** UniDesign  
**Version:** 0.3.0-draft  
**Last reconciled:** 2026-12-21

## Purpose

This temporary workspace captures the emerging vision, research, architecture hypotheses, visual exploration programme, governance constraints and phased execution plan for **UniDesign**.

UniDesign is intended to become an independent, reusable experience architecture and design ecosystem. It must not be implemented as a UniForge-specific UI framework or embedded inside UniCortex.

## Current north star

**UniDesign — The Adaptive Experience Architecture**

A human-centred, intelligence-native, cross-platform experience ecosystem that helps software understand intent, organize complexity and adapt predictably while preserving human agency.

Proposed paradigm: **Intent-Centric Experience Architecture (ICEA)**.  
Proposed adaptive runtime: **UniAER — UniDesign Adaptive Experience Runtime**.  
Proposed AI-to-renderer contract: typed **Experience Intermediate Representation (Experience IR)**.  
Proposed visual language: **Experience Material System (EMS)**.

These names and boundaries remain hypotheses until P0 research and architecture review are complete.

## Workspace contents

- [Master vision and plan](MASTER_PLAN.md)
- [Prior-art research and competitive landscape](PRIOR_ART_RESEARCH.md)
- [Protocol interoperability review](PROTOCOL_INTEROPERABILITY_REVIEW.md)
- [A2UI Android / Jetpack Compose feasibility assessment](A2UI_ANDROID_FEASIBILITY.md)
- [Human factors and adaptive interaction research](HUMAN_FACTORS_RESEARCH.md)
- [Architecture hypothesis](ARCHITECTURE.md)
- [Visual laboratory](VISUAL_LAB.md)
- [Execution roadmap and gates](ROADMAP.md)
- [Decision register](DECISIONS.md)

## Working rules

1. Treat all content as a proposal until an explicit decision is recorded.
2. Preserve traceability: every major design decision should cite its rationale, alternatives and consequences.
3. Separate visual identity from adaptive runtime architecture.
4. Never allow an AI model to render arbitrary UI or execute unrestricted generated code.
5. Runtime adaptation must not silently mutate business data, permissions or consequential application state.
6. UniDesign remains independent; UniForge, AiForge and product applications may consume its contracts later.
7. Do not claim implementation, validation or conformance until evidence exists.
8. Keep this folder temporary until the UniDesign repository and governance model are formally established.
9. Prefer interoperability and reuse over creating a proprietary protocol without evidence of a concrete gap.

## Relationship to UniForge 2.0

This folder is a planning artifact stored in UniForge 2.0 for continuity and collaboration only. It does **not** make UniDesign a UniForge subsystem, create a runtime dependency, or authorize changes to UniForge packages, APIs, CLI behaviour or release status.

## Current status

- [x] Temporary planning workspace established on an isolated documentation branch.
- [x] Initial vision and architecture hypotheses captured.
- [x] Initial prior-art scan documented; deeper protocol and HCI research remains open.
- [x] Initial A2UI / AG-UI / MCP Apps protocol-layer comparison documented.
- [x] Official AndroidX A2UI Compose renderer, catalog model, protocol version and alpha release status assessed from primary documentation.
- [x] Initial human-factors synthesis added; full-text HCI review and user validation remain open.
- [ ] Run isolated A2UI v0.9.1 Android compatibility spike; no production dependency authorized.
- [ ] Constitution v1.0 review and approval.
- [ ] Visual territories and comparative prototypes.
- [ ] Experience policy/adaptation contract feasibility specification.
- [ ] UniAER threat, safety and adaptation-governance review.
- [ ] Independent architecture review.
- [ ] Decide whether to create a standalone UniDesign repository.
