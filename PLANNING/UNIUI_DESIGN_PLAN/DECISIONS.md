# UniDesign — Decision Register

**Status:** Confirmed user-level direction plus open architecture hypotheses.  
**Rule:** A proposal is not an approved architecture decision unless its status is explicitly changed with rationale.

| ID | Topic | Current position | Status |
|---|---|---|---|
| UD-D001 | Strategic ambition | Invent a new paradigm rather than merely copy or combine existing systems | User-confirmed direction |
| UD-D002 | Primary differentiation | Adaptive intelligence | User-confirmed direction |
| UD-D003 | Scope | Internal products and future external developers/platforms | User-confirmed direction |
| UD-D004 | Paradigm | Intent-Centric Experience Architecture (ICEA) | Proposed; novelty not established |
| UD-D005 | Runtime | UniAER — UniDesign Adaptive Experience Runtime | Proposed |
| UD-D006 | AI/UI boundary | Typed declarative contract; no unrestricted AI-generated executable UI | Proposed invariant; overlaps existing work and requires threat-model validation |
| UD-D007 | Visual personality | Intelligent interface feel | User-approved |
| UD-D008 | Surface philosophy | Hybrid visual direction combining warmth, spatial depth, precision and dynamic composition | User-approved direction; exact material tokens remain open |
| UD-D009 | Visual expression | Intelligent, warm, precise and restrained | Formalized interpretation of approved direction; detailed validation pending |
| UD-D010 | Information density | Adaptive | User-approved |
| UD-D011 | Pilot | UniCortex Business Workspace flagship concept | Approved visual concept; pilot implementation still proposed |
| UD-D012 | Initial platform order | Android first; web and desktop after contract validation | Proposed based on current ecosystem direction |
| UD-D013 | Protocol strategy | Compare and reuse/adapt existing protocols before designing a new one | Research recommendation; pending architecture approval |
| UD-D014 | Differentiation claim | Governed end-to-end experience lifecycle, state-domain separation, stability and evidence-linked conformance | Research hypothesis; not a novelty claim |
| UD-D015 | Candidate protocol stack | A2UI for UI surfaces; AG-UI for agent events when needed; MCP for tools/data; host-owned policy layer | Preliminary candidate; requires implementation spike |
| UD-D016 | Flagship visual reference | User-provided UniDesign Adaptive Business Dashboard image | User-approved reference asset; visual north star, not a pixel-perfect template |
| UD-D017 | Visual Constitution | VISUAL_CONSTITUTION.md v1.0.0 | Formalized baseline; review and conformance specifications pending |
| UD-D018 | Visual System Specification | VISUAL_SYSTEM_SPECIFICATION.md v1.0.0-draft | Candidate tokens and component contracts pending validation |
| UD-D019 | Component Architecture | COMPONENT_ARCHITECTURE.md v1.0.0-draft | Architecture proposal; component-level validation pending |
| UD-D020 | Component Anatomy & State Matrix | COMPONENT_ANATOMY_STATE_MATRIX.md v1.0.0-draft | 20 component contracts drafted; platform/accessibility validation pending |
| UD-D021 | Android Compose mapping | Native Foundation/Material 3 mapping with UniDesign semantic wrappers; no required A2UI dependency | Draft implementation direction; exact versions and API compilation pending |

## Open decisions

1. Final name and brand architecture: UniDesign vs UniUI working codename.
2. Whether ICEA is genuinely novel enough to justify a new paradigm claim.
3. Whether to adopt, extend or adapt A2UI/W3C/other protocols rather than define a new IR.
4. Experience IR schema, component model and versioning strategy, if existing protocols leave a demonstrated gap.
5. Context permission model and inference retention policy.
6. Exact boundary between user preference, runtime policy and explicit authorization.
7. Contrast-verified semantic palette and final dark-theme mappings.
8. Typeface licensing, script coverage and platform fallback.
9. Compose/Material 3 version pinning and minimum supported Android version.
10. Chart renderer and scalable data-table strategy.
11. Standalone repository timing and ownership/governance model.
12. Pilot workflow and measurable acceptance thresholds.
13. Exact A2UI protocol/renderer version support, license and migration risk for Android.

## Change protocol

For each decision record:
- Decision ID and date.
- Status: proposed, accepted, superseded or rejected.
- Context and problem.
- Alternatives considered.
- Evidence and rationale.
- Consequences and migration implications.
- Approver and review reference.
