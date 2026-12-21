# UniDesign — Execution Roadmap and Qualification Gates

**Status:** Proposed sequencing; dates and numeric thresholds intentionally unset.

## P0 — Research and Constitution

**Outputs**
- Prior-art matrix covering design systems, adaptive interfaces, agentic UI, multimodal interaction and accessibility.
- ICEA problem statement and Constitution v1.0 proposal.
- Terminology and architecture decision register.
- Threat model, privacy boundaries and adaptation authorization model.
- Independent review of novelty claims and feasibility.

**Exit gate:** claims are evidence-backed; unresolved risks and non-goals are explicit; constitution approved.

## P1 — Visual Identity Laboratory

**Outputs**
- Four independent visual territories.
- Moodboards, component studies and six screen explorations.
- Adaptive-state prototypes.
- Comparative evaluation and Visual DNA proposal.

**Exit gate:** a selected visual direction is supported by usability, accessibility and technical evidence; no visual lock-in before comparison.

## P2 — Core Design System

**Outputs**
- Visual Constitution and semantic token/theme contracts.
- Component taxonomy, contracts and anatomy/state matrices.
- Native component showcase and responsive workspace patterns.
- Accessibility, adaptation and visual conformance approach.
- Isolated Android feasibility spike; no dependency adoption without review.

**Exit gate:** deterministic components render consistently, preserve state and pass defined accessibility, responsive, platform and adaptation checks. Candidate tokens are contrast-verified. Stable L0 experience remains fully usable.

### P2 sub-stages

**P2.1 — Component contract baseline**
- [x] Component taxonomy and architecture proposal.
- [x] Anatomy/state/adaptation contracts for first 20 component families.
- [x] Cross-component invariants and test evidence matrix.
- [x] Initial native Compose contract mapping documented.
- [ ] Independent component contract review.
- [ ] Map accessibility requirements to concrete automated and manual tests.

**P2.2 — Native renderer feasibility**
- [x] Map core contracts to Jetpack Compose APIs and semantics at documentation level.
- [ ] Verify exact APIs and pinned versions in a compiling sample.
- [ ] Verify state preservation, stable keys, focus and navigation.
- [ ] Test dynamic type, localization, dark theme and reduced motion.
- [ ] Validate offline/failure fallbacks and no-AI L0 operation.
- [ ] Keep A2UI as optional isolated candidate until compatibility and risk review passes.

**P2.3 — Showcase and flagship**
- [ ] Implement only the first justified component subset.
- [ ] Build L0 baseline and bounded L1/L2 adaptations.
- [ ] Add L3 only after schema, catalog, host authorization and accessibility gates.
- [ ] Run usability and accessibility tests; compare task outcomes with static baseline.

## P3 — Experience Intelligence

**Outputs**
- Intent and context schemas.
- User Experience Model with explicit/inferred provenance.
- Experience IR v0.x and schema validator, only if existing protocols leave a demonstrated gap.
- Reasoning proposal interface and policy constraints.
- Component adaptation capability declarations and trusted catalog contract.

**Exit gate:** proposals are typed, auditable, rejectable and cannot execute arbitrary code or mutate application/transaction state.

## P4 — Adaptive Runtime

**Outputs**
- UniAER adaptation lifecycle.
- Stability Controller.
- Authorization and explanation surfaces.
- Safe fallback and reversibility mechanisms.

**Exit gate:** adaptation is bounded, observable, reversible where applicable and isolated from transaction state.

## P5 — Platform SDKs

**Outputs**
- Android adapter first.
- Web adapter after contract stabilization.
- Desktop adapter after feasibility review.
- Developer documentation and conformance suite.

**Exit gate:** platform adapters preserve semantic behaviour and accessibility without forcing pixel-identical UI.

## P6 — UniCortex flagship pilot

**Outputs**
- One end-to-end workflow.
- L0–L3 experience tests.
- Baseline and outcome measurement.
- Independent usability, safety and architecture review.

**Exit gate:** measurable user benefit without unacceptable loss of predictability, control or accessibility.

## P7 — Ecosystem expansion

**Outputs**
- Evaluate UniRetail, UniMed, UniGuard, UniForge and AiForge as consumers.
- External developer preview only after SDK, governance and support maturity.
- Versioning, compatibility and deprecation policy.

**Exit gate:** independent governance, stable contracts and clear product ownership boundaries.

## Execution discipline

- Deterministic experience first.
- Assistive adaptation before autonomous adaptation.
- Adaptive composition before constrained generative composition.
- No premature multi-agent or autonomous UI implementation.
- Do not block research on creating a standalone repository; do not create implementation coupling before contracts stabilize.
- Each phase requires evidence, an owner, risks, acceptance criteria and an explicit gate decision.
