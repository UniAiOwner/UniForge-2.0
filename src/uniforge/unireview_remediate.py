"""Backward-compatibility re-export shim for standalone `unireview.remediate`."""

from unireview.remediate import (  # noqa: F401
    RemediationAction,
    RemediationPlan,
    UniReviewCertificationReport,
    build_remediation_plan,
    remediate_and_certify,
)
