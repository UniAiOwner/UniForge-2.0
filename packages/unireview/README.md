# UniReview (Pillar #11)

Standalone multi-dimensional code quality review, remediation planning, and bounded auto-fix loop engine for UniForge.

## Modules

- `unireview.engine`: Multi-dimensional static code review (`UniReviewEngine`, `scan_repository`)
- `unireview.remediate`: Deterministic remediation planning and certification (`build_remediation_plan`, `remediate_and_certify`)
- `unireview.quality_review`: Bounded 1.0–10.0 quality review & auto-fix loop (`QualityReviewEngine`)
