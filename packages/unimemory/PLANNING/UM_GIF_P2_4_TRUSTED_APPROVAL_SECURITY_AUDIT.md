# UM-GIF P2.4 — Trusted Aggregate Approval Security Audit

**Audit ID:** UM-GIF-P2.4-SEC-01  
**Version:** 1.0.0  
**Status:** DESIGN AUDIT COMPLETE — implementation blocked on trusted principal binding  
**Audited branch:** `feat/um-gif-01-repo-fit-readme`  
**Scope:** GlobalIntelligence aggregate approval ledger, UPIS proposal decisions, UPIS event signing and verification.

---

## 1. Executive finding

The repository already contains useful cryptographic event infrastructure, but it does not currently bind a verified signing key to a trusted human principal and governance role. The aggregate approval ledger also stores caller-supplied actor identifiers and actor-type strings without a cryptographic signature.

Therefore the existing approval ledger is **not a trusted authorization boundary**. It can support development workflows and audit intent, but it must not authorize sensitive cross-project operations or be described as cryptographically authenticated human approval.

**Decision:** keep aggregate approval verification fail-closed for sensitive use until the host supplies a trusted key-to-principal resolver and the aggregate decision is integrated with the UPIS proposal lifecycle.

## 2. Repository evidence

### Finding F-01 — UPIS proposal decisions trust caller-supplied actor labels

`KnowledgeProposalManager.decide_proposal(...)` accepts `actor_id` and `actor_type` as ordinary method arguments. It validates that the type is one of `human`, `governor` or `founder`, rejects agent-like string prefixes, and prevents self-approval based on the staged actor ID.

It does not independently authenticate the caller or prove that the supplied actor ID belongs to the process making the decision.

**Risk:** a caller able to invoke the method may claim another actor ID/type.

### Finding F-02 — UPIS signing keys are not principal identities

`SigningKeyRecord` contains key ID, source module, algorithm, verification/signing material, validity window and lifecycle state. It does not contain a trusted principal ID, human/governor/founder role, authorization scope or identity-provider assertion.

**Risk:** successful signature verification proves possession of the private key corresponding to a registered key, not that the key holder is a particular human or is authorized to approve a particular aggregate.

### Finding F-03 — EventSecurityProcessor provides cryptographic event verification, not role authorization

`sign_event_envelope` creates canonical signed event envelopes. `EventSecurityProcessor.process_event` checks payload integrity, key lookup, signature and key lifecycle, replay/idempotency, schema and project bounds before event handling.

The current event key metadata does not provide the missing principal-to-role mapping. Signed `source_module` and `source_instance` fields are still claims made by the signer; they are not a substitute for a trusted principal registry.

**Risk:** a cryptographically valid event can still be unauthorized for a human governance action if key-to-principal and role authorization are not independently checked.

### Finding F-04 — Aggregate approval ledger is separate from UPIS proposal lifecycle

The GlobalIntelligence approval ledger records approval/revocation decisions and binds them to aggregate ID and source/consent revision. It does not yet create and decide a `knowledge_proposals` record through `KnowledgeProposalManager`, nor does it require a verified signed event envelope for the ledger transition.

**Risk:** parallel approval paths can diverge in authorization, audit and revocation semantics.

## 3. Required target design

### 3.1 Trusted principal resolver

Introduce an injected host-owned interface with a contract equivalent to:

- Input: verified `key_id` and verified event context.
- Output: immutable principal identity containing principal ID, principal type/role, allowed action set, allowed aggregate scope, validity window and identity-provider reference.
- Failure: deny by default.

The resolver must be backed by a trusted host identity provider or protected provisioning store. It must not accept self-registration from the same untrusted request path that submits an approval. A development in-memory resolver may be used only in tests and must be clearly marked non-production.

### 3.2 Signed approval event

A governance decision event must bind, in its signed payload:
- event type and schema version;
- aggregate ID and approval reference;
- exact source/consent revision digest;
- decision (APPROVE or REVOKE);
- trusted principal ID and role assertion reference;
- key ID and identity-provider binding version;
- event timestamp, nonce/idempotency key and correlation reference;
- rationale digest (not unnecessary sensitive free text).

The service must derive the actor identity and role from the trusted resolver after cryptographic verification. It must never treat caller-supplied actor labels as proof.

### 3.3 UPIS lifecycle integration

- Stage an aggregate governance proposal in the existing UPIS proposal lifecycle.
- Require an authenticated governance event to make the decision.
- Persist the decision against the exact proposal revision and content hash.
- Reuse existing atomic decision semantics where feasible; otherwise define a transactional outbox/inbox boundary with deterministic recovery.
- Verify active approval, current key status, principal authorization, aggregate identity and current source/consent revision before projection build.
- Revoke or invalidate approval on consent withdrawal, source revision change, key revocation, principal role withdrawal or identity-provider binding change.

### 3.4 Cryptographic policy

- Prefer Ed25519 signatures with private keys held outside the application process (KMS/HSM or an equivalent protected signer).
- HMAC may be acceptable for internal integrity/authentication in a controlled shared-secret boundary, but it does not provide public-key non-repudiation and must not be described as such.
- Enforce key activation, expiry, rotation and revocation at verification time.
- Preserve signed event evidence and append-only audit history.
- Reject replayed event IDs/idempotency keys and stale approval revisions.

## 4. Required security tests

1. Missing trusted principal resolver fails closed.
2. Valid signature with unknown key-to-principal binding is rejected.
3. Valid signature from a principal without the required role is rejected.
4. Principal role/scope mismatch is rejected.
5. Caller-supplied actor ID/type cannot override the resolved principal.
6. Invalid/tampered signature and payload digest are rejected.
7. Expired, rotated or revoked keys follow explicit lifecycle policy.
8. Replayed event/idempotency key is rejected or returns a safe duplicate result without a second decision.
9. Stale source/consent revision invalidates approval.
10. Approval/revocation history is append-only and tamper-evident.
11. UPIS proposal revision/content hash and aggregate ledger decision remain consistent after crash/retry.
12. Project IDs, paths, source IDs and raw cross-project facts do not leak into aggregate projection.
13. Failed approval does not mutate authoritative project or memory stores.

## 5. Implementation sequence

| Step | Work | Exit condition |
|---|---|---|
| P2.4-A | Define trusted principal resolver contract and provisioning boundary | Identity provider and authority owner are explicit |
| P2.4-B | Extend signed event handling for aggregate governance | Signature + key-to-principal + role/scope authorization enforced |
| P2.4-C | Stage/decide aggregate approvals through UPIS lifecycle | No parallel caller-authorized approval path |
| P2.4-D | Bind aggregate projection to verified active approval | Any missing/stale/revoked condition fails closed |
| P2.4-E | Adversarial security tests and CI | All required tests and package CI pass |

## 6. Current safe operating policy

Until P2.4-A through P2.4-E pass:
- Do not treat GlobalIntelligence approval actor strings as authenticated identities.
- Do not expose approved aggregate projection as an authorization mechanism for sensitive actions.
- Do not permit raw multi-project graph union.
- Use only synthetic or explicitly single-project fixtures for benchmark development.
- Keep all aggregate reads read-only and consent/revision checked.
- Keep the P2.4 status **PARTIAL / SECURITY BLOCKED**.

---

## 7. Audit conclusion

The repository has reusable cryptographic event primitives, including Ed25519 signing and key lifecycle verification. The missing control is the trusted identity binding between a registered key and an authorized human principal/role, plus the absence of UPIS lifecycle integration for aggregate approval.

The correct next implementation step is not to add more caller-supplied actor fields. It is to define and integrate the trusted principal resolver at the host boundary, then make the signed UPIS event the only route to aggregate approval and revocation.
