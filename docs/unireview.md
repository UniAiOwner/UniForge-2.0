# UniReview

UniReview is an engineering-quality review capability. It is **not** a tenth core pillar and it does not replace UniVerify.

## Responsibility

- Assess engineering quality across defined dimensions.
- Distinguish deterministic evidence from heuristic judgement.
- Surface material findings and uncertainty.
- Recommend minimal remediation instead of cosmetic churn.
- Require explicit approval before mutating files.
- Re-evaluate after remediation and tests.

## CLI shape

The feature-branch implementation report documents this command shape:

```bash
uniforge unireview <target> [--plan] [--apply --approve] [--test-cmd ...] [--json]
```

Check `uniforge unireview --help` in the installed version before relying on options; behavior may evolve.

## Remediation safety contract

The reported implementation includes:
- No mutation without approval; the outcome is `AWAITING_APPROVAL`.
- A minimal remediation plan, with a stop recommendation when the quality threshold is met.
- Test execution after approved changes.
- Byte-exact rollback when the configured test command fails.
- A fresh review/certification report after successful validation.

## Semantics

UniReview's `CERTIFIED` status is a quality/remediation workflow result. It is not a UniVerify `PASS`, a cryptographic attestation or a UniGov authorization.

## Maturity note

The implementation was reported on `feature/unireview` with independent release review pending. Do not assume it is merged into `master` until repository history confirms that state.
