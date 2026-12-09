# Verification and evidence

## Three distinct questions

| System | Question | Meaning |
|---|---|---|
| UniVerify | Is the artifact supported by acceptable verification evidence? | Evidence/result decision |
| UniReview | How strong is engineering quality? | Quality assessment and remediation proposal |
| UniGov | Is the requested operation permitted now? | Policy and lifecycle decision |

One system's result must not substitute for another's.

## Repository evidence snapshots

These figures are taken from merged PR descriptions and repository reports, tied to their stated execution conditions.

| Evidence | Reported result | Source |
|---|---:|---|
| Full package test suite | 639 passed | [PR #7](https://github.com/UniAiOwner/UniForge-2.0/pull/7), live cgroup delegation enabled |
| UniExec UE-SCC 1.1 | 196 passed, 0 skipped | [PR #8](https://github.com/UniAiOwner/UniForge-2.0/pull/8), privileged Linux |
| UniMemory 2.0 | 42 passed | [PR #3](https://github.com/UniAiOwner/UniForge-2.0/pull/3) |
| UniForge doctor | 17/17 diagnostics | [ISC-01 report](../PLANNING/ISC_01_MASTER_CERTIFICATION_REPORT.md) |
| UniVerify package | 136 passed | [UV-C5 report](../packages/univerify/PLANNING/UV_C5_INDEPENDENT_RELEASE_AUDIT.md) |

These are reported historical runs, not tests executed by this documentation change. Repeat validation on the target machine and check current GitHub Actions before relying on them.

## Attestation

The UV-C5 report documents schema v2.0 Ed25519 attestation, trust-registry pinning, replay protection and clean-room verification. Its release verdict remains conditional because production key provisioning was not executed.

## Recommended release validation

1. Run the full test suite with required live Linux cgroup delegation.
2. Run `uniforge doctor` on the target host.
3. Verify Ruff and relevant package checks.
4. Run UniExec adversarial/live-kernel tests where supported.
5. Verify database integrity and backup/restore for stateful packages.
6. Confirm production key-management authorization and provisioning separately.
7. Have an independent reviewer inspect the exact release commit and evidence.

## Evidence hygiene

Record commit SHA, command, environment, exit status, test totals, skips and artifacts. Avoid badges or claims that imply a current guarantee when they describe a one-time historical run.
