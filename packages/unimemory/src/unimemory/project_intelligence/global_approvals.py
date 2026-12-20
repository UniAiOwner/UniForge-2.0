"""Governance approval & provenance verification mixin for GlobalIntelligenceLayer."""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


PERMITTED_GLOBAL_CATEGORIES = frozenset({
    "ARCHITECTURAL_PATTERN",
    "DEPENDENCY_PATTERN",
    "INTEGRATION_PATTERN",
    "FAILURE_PATTERN",
    "VERIFICATION_STRATEGY",
    "GOVERNANCE_PATTERN",
    "PERFORMANCE_PATTERN",
})

_SECRET_PATTERNS = re.compile(
    r"(?i)(api[_-]?key|secret|password|passwd|private\s+key|bearer\s+[a-z0-9._-]+|"
    + r"sk-[a-z0-9]{8,}|gh"
    + r"p_[a-z0-9]{8,}|aiza[a-z0-9_-]{8,})"
)
_PATH_PATTERN = re.compile(
    r"(?:[A-Za-z]:\\|/(?:home|usr|var|etc|tmp|media|opt|src|packages|tests)/|"
    r"\b[\w.-]+/[\w.-]+|\b[\w.-]+\.(?:py|kt|kts|rs|ts|tsx|js|sql|db|md|json|yaml|yml)\b)"
)
_CODE_PATTERN = re.compile(r"\b(?:def\s+\w+\(|class\s+\w+[:(]|import\s+\w+|SELECT\s+.+\s+FROM\s+|CREATE\s+TABLE)\b")
_EMAIL_IP_PATTERN = re.compile(r"(?:[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|\b(?:\d{1,3}\.){3}\d{1,3}\b)")
_INTERNAL_ID_OR_HASH_PATTERN = re.compile(
    r"\b(?:evt_[a-f0-9]{6,}|prop-[a-f0-9]{6,}|kn-[a-f0-9]{6,}|src-[a-f0-9]{6,}|gcontrib-[a-f0-9]{6,}|[a-f0-9]{32,64})\b"
)



class GlobalGovernanceError(PermissionError):
    """Raised when global sharing policy or human approval boundaries are violated."""


class GlobalApprovalsMixin:
    @staticmethod
    def _aggregate_source_revision_from_connection(conn: sqlite3.Connection) -> str:
        patterns = conn.execute(
            """
            SELECT pattern_key, category, title, description, contributor_count,
                   min_required_contributors, aggregation_revision, status
            FROM global_architectural_patterns
            WHERE status IN ('APPROVED','INDEXED')
            ORDER BY pattern_key ASC
            """
        ).fetchall()
        contributions = conn.execute(
            """
            SELECT contributor_digest, pattern_key, category, title, description,
                   lifecycle_status, sanitization_passed, approved_by, approved_at,
                   governance_approval_request_id, governance_operation_id, credential_sha256, key_id
            FROM global_intelligence_contributions
            WHERE lifecycle_status IN ('APPROVED','AGGREGATED','INDEXED')
            ORDER BY pattern_key ASC, contributor_digest ASC
            """
        ).fetchall()
        policies = conn.execute(
            """
            SELECT project_id, contributor_digest, retention_policy,
                   governance_approval_request_id, governance_operation_id, credential_sha256, key_id
            FROM global_sharing_policies
            WHERE authorized = 1 AND withdrawn_at = ''
            ORDER BY project_id ASC
            """
        ).fetchall()
        active_digests = sorted(str(row["contributor_digest"]) for row in policies)
        payload = {
            "patterns": [dict(row) for row in patterns],
            "contributions": [dict(row) for row in contributions],
            "active_contributor_digests": active_digests,
        }
        return hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()

    def get_aggregate_source_revision(self) -> str:
        """Return a deterministic digest of current aggregate content and sharing consent."""
        with self._connect() as conn:
            return self._aggregate_source_revision_from_connection(conn)

    @staticmethod
    def aggregate_approval_scope(aggregate_id: str, source_revision: str, *, decision: str = "APPROVE",
                                 approval_reference: str = "") -> dict[str, str]:
        clean_aggregate = aggregate_id.strip()
        clean_revision = source_revision.strip()
        if not clean_aggregate or len(clean_aggregate) > 128 or not clean_revision:
            raise ValueError("aggregate_id and source_revision are required")
        scope = {
            "aggregate_id": clean_aggregate,
            "source_revision": clean_revision,
            "decision": decision,
        }
        if approval_reference:
            scope["approval_reference"] = approval_reference
        return scope

    @staticmethod
    def aggregate_approval_operation_id(scope: dict[str, str], *, operation_type: str) -> str:
        canonical = json.dumps(scope, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return f"global.aggregate.{operation_type.lower()}:{digest}"

    @staticmethod
    def _verify_unigov_approval_record(
        governance_db_path: Path | str,
        *,
        approval_request_id: str,
        operation_id: str,
        operation_type: str,
        scope: dict[str, str],
        now: datetime | None = None,
    ) -> dict[str, str]:
        """Verify persisted provenance produced by UniGov's cryptographic decision pipeline."""
        db_path = Path(governance_db_path)
        if db_path.is_symlink() or not db_path.is_file():
            raise GlobalGovernanceError("Trusted UniGov governance database is missing or unsafe")
        canonical_scope = json.dumps(scope, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        expected_scope_hash = hashlib.sha256(f"{operation_id}|{canonical_scope}".encode("utf-8")).hexdigest()
        ref_now = now or datetime.now(UTC)
        uri = f"{db_path.resolve().as_uri()}?mode=ro"
        try:
            conn = sqlite3.connect(uri, uri=True, timeout=5.0)
            conn.row_factory = sqlite3.Row
            try:
                row = conn.execute(
                    "SELECT * FROM governance_human_approvals WHERE approval_request_id = ?",
                    (approval_request_id,),
                ).fetchone()
                if row is None:
                    raise GlobalGovernanceError("UniGov approval request not found")
                required = {
                    "operation_id", "operation_type", "scope_hash", "scope_json", "human_status",
                    "approver_id", "approver_role", "credential_id", "key_id",
                    "authentication_method", "credential_sha256", "expires_at", "revoked_at",
                }
                if not required.issubset(row.keys()):
                    raise GlobalGovernanceError("UniGov approval record lacks required credential provenance")
                if (
                    row["operation_id"] != operation_id
                    or row["operation_type"] != operation_type
                    or row["scope_hash"] != expected_scope_hash
                    or row["scope_json"] != canonical_scope
                    or row["human_status"] != "HUMAN_APPROVED"
                ):
                    raise GlobalGovernanceError("UniGov approval operation, scope or decision mismatch")
                if row["revoked_at"] not in (None, ""):
                    raise GlobalGovernanceError("UniGov approval has been revoked")
                if not row["expires_at"]:
                    raise GlobalGovernanceError("UniGov approval expiry is missing")
                expiry = datetime.fromisoformat(str(row["expires_at"]))
                if expiry.tzinfo is None:
                    expiry = expiry.replace(tzinfo=UTC)
                if ref_now >= expiry:
                    raise GlobalGovernanceError("UniGov approval has expired")
                actor_id = str(row["approver_id"] or "").strip()
                actor_role = str(row["approver_role"] or "").strip().lower()
                allowed_roles = {
                    "founder", "human-operator", "security-reviewer", "release-approver", "maintainer"
                }
                forbidden = {
                    "unigov-policy-engine", "policy-engine", "system", "auto", "bot",
                    "agent", "pending-human-decision",
                }
                if not actor_id or actor_id.lower() in forbidden or actor_role not in allowed_roles:
                    raise GlobalGovernanceError("UniGov approval principal or role is not authorized")
                credential_id = str(row["credential_id"] or "").strip()
                key_id = str(row["key_id"] or "").strip()
                credential_sha256 = str(row["credential_sha256"] or "").strip().lower()
                authentication_method = str(row["authentication_method"] or "").strip()
                if (
                    not credential_id or not key_id or not authentication_method
                    or len(credential_sha256) != 64
                    or any(ch not in "0123456789abcdef" for ch in credential_sha256)
                ):
                    raise GlobalGovernanceError("UniGov approval credential provenance is incomplete")
                nonce = conn.execute(
                    "SELECT 1 FROM governance_consumed_nonces WHERE credential_id = ? AND approval_request_id = ?",
                    (credential_id, approval_request_id),
                ).fetchone()
                if nonce is None:
                    raise GlobalGovernanceError("UniGov approval credential nonce is not recorded")
                revoked = conn.execute(
                    "SELECT 1 FROM governance_revoked_keys WHERE key_id = ? OR "
                    "(principal_id IS NOT NULL AND LOWER(principal_id) = ?)",
                    (key_id, actor_id.lower()),
                ).fetchone()
                if revoked is not None:
                    raise GlobalGovernanceError("UniGov approval principal or key has been revoked")
                return {
                    "actor_id": actor_id,
                    "actor_role": actor_role,
                    "credential_id": credential_id,
                    "credential_sha256": credential_sha256,
                    "key_id": key_id,
                    "authentication_method": authentication_method,
                    "expires_at": str(row["expires_at"]),
                }
            finally:
                conn.close()
        except sqlite3.Error as exc:
            raise GlobalGovernanceError(f"Cannot verify UniGov approval record: {exc}") from exc

    def _load_unigov_approval_scope(
        self, governance_db_path: Path | str, approval_request_id: str
    ) -> tuple[sqlite3.Row, dict[str, Any]]:
        path = Path(governance_db_path).expanduser()
        if path.is_symlink() or not path.is_file():
            raise GlobalGovernanceError("UniGov approval database is missing or unsafe")
        conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        try:
            row = conn.execute(
                "SELECT * FROM governance_human_approvals WHERE approval_request_id = ?",
                (approval_request_id,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise GlobalGovernanceError("UniGov approval schema is unavailable") from exc
        finally:
            conn.close()
        if row is None:
            raise GlobalGovernanceError("UniGov approval request not found")
        try:
            scope = json.loads(str(row["scope_json"]))
        except (KeyError, TypeError, ValueError) as exc:
            raise GlobalGovernanceError("UniGov approval scope is invalid") from exc
        if not isinstance(scope, dict):
            raise GlobalGovernanceError("UniGov approval scope must be an object")
        return row, scope

    @staticmethod
    def _contribution_content_digest_from_row(row: sqlite3.Row) -> str:
        content = {
            "contribution_id": str(row["contribution_id"]),
            "contributor_digest": str(row["contributor_digest"]),
            "pattern_key": str(row["pattern_key"]),
            "category": str(row["category"]),
            "title": str(row["title"]),
            "description": str(row["description"]),
            "sanitization_passed": bool(row["sanitization_passed"]),
            "rejection_reasons_json": str(row["rejection_reasons_json"] or "[]"),
            "audit_provenance_json": str(row["audit_provenance_json"] or "{}"),
        }
        return hashlib.sha256(
            json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()

    def _verify_active_source_provenance(self, governance_db_path: Path | str) -> bool:
        """Verify every currently admitted consent and indexed contribution against live UniGov state."""
        try:
            with self._connect() as conn:
                policies = conn.execute(
                    "SELECT * FROM global_sharing_policies WHERE authorized = 1 AND withdrawn_at = ''"
                ).fetchall()
                contributions = conn.execute(
                    """
                    SELECT * FROM global_intelligence_contributions
                    WHERE lifecycle_status IN ('APPROVED','AGGREGATED','INDEXED')
                    """
                ).fetchall()

            policy_columns = {
                "governance_approval_request_id", "governance_operation_id",
                "credential_sha256", "key_id", "contributor_digest",
            }
            contribution_columns = {
                "governance_approval_request_id", "governance_operation_id",
                "credential_sha256", "key_id",
            }
            if policies and not policy_columns.issubset(policies[0].keys()):
                return False
            if contributions and not contribution_columns.issubset(contributions[0].keys()):
                return False

            for policy in policies:
                request_id = str(policy["governance_approval_request_id"] or "")
                operation_id = str(policy["governance_operation_id"] or "")
                if not request_id or not operation_id:
                    return False
                row, scope = self._load_unigov_approval_scope(governance_db_path, request_id)
                if (
                    str(row["operation_type"]) != "GLOBAL_PROJECT_SHARING_AUTHORIZE"
                    or scope.get("project_id") != str(policy["project_id"])
                    or scope.get("decision") != "AUTHORIZE"
                    or scope.get("retention_policy") != str(policy["retention_policy"])
                    or scope.get("current_policy_digest") is None
                    or str(policy["contributor_digest"]) != self._contributor_digest(str(policy["project_id"]))
                ):
                    return False
                expected_operation_id = self.aggregate_approval_operation_id(
                    scope, operation_type="GLOBAL_PROJECT_SHARING_AUTHORIZE"
                )
                if operation_id != expected_operation_id:
                    return False
                provenance = self._verify_unigov_approval_record(
                    governance_db_path,
                    approval_request_id=request_id,
                    operation_id=operation_id,
                    operation_type="GLOBAL_PROJECT_SHARING_AUTHORIZE",
                    scope=scope,
                )
                if (
                    not str(policy["authorized_at"]).strip()
                    or provenance["actor_id"] != str(policy["authorized_by"])
                    or provenance["credential_sha256"] != str(policy["credential_sha256"])
                    or provenance["key_id"] != str(policy["key_id"])
                ):
                    return False

            for contribution in contributions:
                request_id = str(contribution["governance_approval_request_id"] or "")
                operation_id = str(contribution["governance_operation_id"] or "")
                if not request_id or not operation_id:
                    return False
                row, scope = self._load_unigov_approval_scope(governance_db_path, request_id)
                if (
                    str(row["operation_type"]) != "GLOBAL_CONTRIBUTION_APPROVAL"
                    or scope.get("contribution_id") != str(contribution["contribution_id"])
                    or scope.get("contributor_digest") != str(contribution["contributor_digest"])
                    or scope.get("pattern_key") != str(contribution["pattern_key"])
                    or scope.get("decision") != "APPROVE"
                    or scope.get("lifecycle_status") != "VALIDATED"
                    or scope.get("content_digest") != self._contribution_content_digest_from_row(contribution)
                ):
                    return False
                expected_operation_id = self.aggregate_approval_operation_id(
                    scope, operation_type="GLOBAL_CONTRIBUTION_APPROVAL"
                )
                if operation_id != expected_operation_id:
                    return False
                provenance = self._verify_unigov_approval_record(
                    governance_db_path,
                    approval_request_id=request_id,
                    operation_id=operation_id,
                    operation_type="GLOBAL_CONTRIBUTION_APPROVAL",
                    scope=scope,
                )
                if (
                    not str(contribution["approved_at"]).strip()
                    or not bool(contribution["sanitization_passed"])
                    or provenance["actor_id"] != str(contribution["approved_by"])
                    or provenance["credential_sha256"] != str(contribution["credential_sha256"])
                    or provenance["key_id"] != str(contribution["key_id"])
                ):
                    return False
                with self._connect() as conn:
                    active_policy = conn.execute(
                        """
                        SELECT 1 FROM global_sharing_policies
                        WHERE contributor_digest = ? AND authorized = 1 AND withdrawn_at = ''
                          AND governance_approval_request_id != ''
                        LIMIT 1
                        """,
                        (str(contribution["contributor_digest"]),),
                    ).fetchone()
                if active_policy is None:
                    return False
            return True
        except (GlobalGovernanceError, sqlite3.Error, OSError, ValueError, KeyError):
            return False

    def approve_aggregate_projection(
        self,
        *,
        aggregate_id: str,
        expected_source_revision: str,
        governance_db_path: Path | str,
        approval_request_id: str,
    ) -> str:
        """Record an aggregate approval only after UniGov's verified human decision exists."""
        if self.read_only:
            raise GlobalGovernanceError("Cannot issue aggregate approvals from a read-only GlobalIntelligenceLayer")
        scope = self.aggregate_approval_scope(aggregate_id, expected_source_revision)
        operation_id = self.aggregate_approval_operation_id(
            scope, operation_type="GLOBAL_AGGREGATE_PROJECTION"
        )
        if not self._verify_active_source_provenance(governance_db_path):
            raise GlobalGovernanceError("Source consent or contribution approval provenance is not valid")
        provenance = self._verify_unigov_approval_record(
            governance_db_path,
            approval_request_id=approval_request_id,
            operation_id=operation_id,
            operation_type="GLOBAL_AGGREGATE_PROJECTION",
            scope=scope,
        )
        current_revision = self.get_aggregate_source_revision()
        if current_revision != expected_source_revision:
            raise GlobalGovernanceError("Aggregate source revision changed; refresh before recording approval")
        actor_role = provenance["actor_role"]
        actor_type = "founder" if actor_role == "founder" else (
            "human" if actor_role == "human-operator" else "governor"
        )
        approval_reference = f"gapp-{hashlib.sha256(approval_request_id.encode()).hexdigest()[:24]}"
        rationale = f"UniGov verified approval {approval_request_id}"
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            current_in_tx = self._aggregate_source_revision_from_connection(conn)
            if current_in_tx != expected_source_revision:
                raise GlobalGovernanceError("Aggregate source revision changed during approval write")
            existing = conn.execute(
                "SELECT approval_reference FROM global_aggregate_approvals WHERE governance_approval_request_id = ?",
                (approval_request_id,),
            ).fetchone()
            if existing:
                return str(existing["approval_reference"])
            conn.execute(
                """
                INSERT INTO global_aggregate_approvals (
                    approval_reference, aggregate_id, source_revision, decision,
                    actor_id, actor_type, rationale, approved_at, revoked_at,
                    governance_approval_request_id, governance_operation_id, credential_sha256, key_id
                ) VALUES (?, ?, ?, 'APPROVED', ?, ?, ?, ?, '', ?, ?, ?, ?)
                """,
                (
                    approval_reference, aggregate_id.strip(), current_in_tx, provenance["actor_id"],
                    actor_type, rationale, now, approval_request_id, operation_id,
                    provenance["credential_sha256"], provenance["key_id"],
                ),
            )
            conn.execute(
                """
                INSERT INTO global_aggregate_approval_events (
                    event_id, approval_reference, aggregate_id, event_type,
                    actor_id, actor_type, rationale, created_at,
                    governance_approval_request_id, credential_sha256
                ) VALUES (?, ?, ?, 'APPROVED', ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"gaevt-{secrets.token_hex(12)}", approval_reference, aggregate_id.strip(),
                    provenance["actor_id"], actor_type, rationale, now, approval_request_id,
                    provenance["credential_sha256"],
                ),
            )
            conn.commit()
        return approval_reference

    def revoke_aggregate_projection_approval(
        self,
        *,
        approval_reference: str,
        governance_db_path: Path | str,
        revocation_request_id: str,
    ) -> None:
        """Revoke only after a separately authenticated UniGov revocation decision."""
        if self.read_only:
            raise GlobalGovernanceError("Cannot revoke aggregate approvals from a read-only GlobalIntelligenceLayer")
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM global_aggregate_approvals WHERE approval_reference = ?",
                (approval_reference,),
            ).fetchone()
        if not row:
            raise KeyError(f"Aggregate approval '{approval_reference}' not found")
        if str(row["decision"]) == "REVOKED":
            return
        scope = self.aggregate_approval_scope(
            str(row["aggregate_id"]),
            str(row["source_revision"]),
            decision="REVOKE",
            approval_reference=approval_reference,
        )
        operation_id = self.aggregate_approval_operation_id(
            scope, operation_type="GLOBAL_AGGREGATE_PROJECTION_REVOKE"
        )
        provenance = self._verify_unigov_approval_record(
            governance_db_path,
            approval_request_id=revocation_request_id,
            operation_id=operation_id,
            operation_type="GLOBAL_AGGREGATE_PROJECTION_REVOKE",
            scope=scope,
        )
        now = datetime.now(UTC).isoformat()
        actor_role = provenance["actor_role"]
        actor_type = "founder" if actor_role == "founder" else (
            "human" if actor_role == "human-operator" else "governor"
        )
        rationale = f"UniGov verified revocation {revocation_request_id}"
        with self._connect() as conn:
            current = conn.execute(
                "SELECT decision FROM global_aggregate_approvals WHERE approval_reference = ?",
                (approval_reference,),
            ).fetchone()
            if not current or str(current["decision"]) == "REVOKED":
                return
            conn.execute(
                "UPDATE global_aggregate_approvals SET decision='REVOKED', revoked_at=? WHERE approval_reference=?",
                (now, approval_reference),
            )
            conn.execute(
                """
                INSERT INTO global_aggregate_approval_events (
                    event_id, approval_reference, aggregate_id, event_type,
                    actor_id, actor_type, rationale, created_at,
                    governance_approval_request_id, credential_sha256
                ) VALUES (?, ?, ?, 'REVOKED', ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"gaevt-{secrets.token_hex(12)}", approval_reference, str(row["aggregate_id"]),
                    provenance["actor_id"], actor_type, rationale, now, revocation_request_id,
                    provenance["credential_sha256"],
                ),
            )
            conn.commit()

    def verify_aggregate_projection_approval(
        self,
        *,
        aggregate_id: str,
        approval_reference: str,
        source_revision: str,
        governance_db_path: Path | str,
    ) -> bool:
        """Verify live aggregate revision and its linked, verified UniGov human approval."""
        if not self.read_only:
            raise GlobalGovernanceError("Aggregate projection verification requires a read-only GlobalIntelligenceLayer")
        if not aggregate_id.strip() or not approval_reference.strip() or not source_revision.strip():
            return False
        try:
            with self._connect() as conn:
                current_revision = self._aggregate_source_revision_from_connection(conn)
                if current_revision != source_revision:
                    return False
                row = conn.execute(
                    "SELECT * FROM global_aggregate_approvals WHERE approval_reference = ?",
                    (approval_reference,),
                ).fetchone()
        except sqlite3.Error:
            return False
        if not row:
            return False
        required_columns = {
            "governance_approval_request_id", "governance_operation_id",
            "credential_sha256", "key_id", "actor_id",
        }
        if not required_columns.issubset(row.keys()):
            return False
        if (
            str(row["aggregate_id"]) != aggregate_id
            or str(row["source_revision"]) != source_revision
            or str(row["decision"]) != "APPROVED"
            or not str(row["governance_approval_request_id"] or "")
        ):
            return False
        scope = self.aggregate_approval_scope(aggregate_id, source_revision)
        operation_id = self.aggregate_approval_operation_id(
            scope, operation_type="GLOBAL_AGGREGATE_PROJECTION"
        )
        try:
            provenance = self._verify_unigov_approval_record(
                governance_db_path,
                approval_request_id=str(row["governance_approval_request_id"]),
                operation_id=operation_id,
                operation_type="GLOBAL_AGGREGATE_PROJECTION",
                scope=scope,
            )
        except (GlobalGovernanceError, OSError, ValueError):
            return False
        return bool(
            str(row["governance_operation_id"]) == operation_id
            and str(row["credential_sha256"]) == provenance["credential_sha256"]
            and str(row["key_id"]) == provenance["key_id"]
            and str(row["actor_id"]) == provenance["actor_id"]
            and self._verify_active_source_provenance(governance_db_path)
        )

