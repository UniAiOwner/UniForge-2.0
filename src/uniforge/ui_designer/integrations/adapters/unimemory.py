"""P6-WS06: UniMemory provenance-gated knowledge adapter (zero direct SQLite writes)."""

from __future__ import annotations

from typing import Any, Dict

from uniforge.ui_designer.integrations.adapters._base import BasePillarAdapter, module_available
from uniforge.ui_designer.integrations.contracts import (
    IntegrationCapability,
    IntegrationRequest,
    IntegrationResponse,
    PillarOperationalState,
)
from uniforge.ui_designer.integrations.errors import IntegrationErrorCode


class UniMemoryAdapter(BasePillarAdapter):
    """Connects strictly via unimemory.engine.get_engine(), blocking unapproved/draft writes."""

    pillar_id = "unimemory"
    adapter_id = "unimemory-knowledge-adapter"
    supported_operations = ("recall", "submit_approved_knowledge")
    required_permissions = ("memory.read", "memory.write_approved")

    def capability(self) -> IntegrationCapability:
        avail = module_available("unimemory.engine")
        return self._make_capability(
            available=avail,
            operational=avail,
            state=PillarOperationalState.LIVE_OPERATIONAL if avail else PillarOperationalState.UNAVAILABLE,
            limitations=["Only explicitly approved knowledge with provenance can be submitted."],
            health_status="HEALTHY" if avail else "UNAVAILABLE",
        )

    def invoke(self, request: IntegrationRequest) -> IntegrationResponse:
        invalid = self._validate_request(request)
        if invalid:
            return invalid

        try:
            from unimemory.engine import get_engine
        except (ImportError, OSError, RuntimeError) as exc:
            return self._error(request, IntegrationErrorCode.TARGET_UNAVAILABLE, f"UniMemory unavailable: {exc}")

        if request.operation == "recall":
            query = str(request.payload.get("query", "")).strip()
            if not query:
                return self._error(request, IntegrationErrorCode.CONTRACT_INVALID, "query is required")
            top_k = int(request.payload.get("top_k", 5))
            scope = request.payload.get("project_scope")
            engine = get_engine()
            res = engine.recall(query, project_scope=scope, top_k=top_k)
            items = getattr(res, "items", None) or getattr(res, "facts", None) or []
            return self._ok(
                request,
                result={"query": query, "hit_count": len(items)},
                evidence_refs=[f"unimemory:recall:{len(items)}"],
            )

        # submit_approved_knowledge — strict approval + provenance gate
        approval_status = str(request.policy_context.get("approval_status", "PENDING")).upper()
        if approval_status != "APPROVED":
            return self._error(
                request,
                IntegrationErrorCode.APPROVAL_REQUIRED,
                f"Cannot store unapproved/draft knowledge in UniMemory (approval_status={approval_status}).",
            )
        prov_source = str(request.provenance.get("source_ref", "")).strip()
        if not prov_source:
            return self._error(
                request,
                IntegrationErrorCode.POLICY_REJECTED,
                "Valid provenance source_ref is required before storing knowledge.",
            )

        subject = str(request.payload.get("subject", "")).strip()
        predicate = str(request.payload.get("predicate", "")).strip()
        target_obj = str(request.payload.get("target_object", "")).strip()
        if not subject or not predicate or not target_obj:
            return self._error(
                request,
                IntegrationErrorCode.CONTRACT_INVALID,
                "subject, predicate, and target_object are required.",
            )

        engine = get_engine()
        stored: Dict[str, Any] = engine.store_fact(subject, predicate, target_obj, confidence=float(request.payload.get("confidence", 1.0)))
        return self._ok(
            request,
            result={"stored": stored, "provenance": prov_source},
            result_ref=f"unimemory:fact:{subject}",
            evidence_refs=[f"unimemory:fact:{subject}"],
        )
