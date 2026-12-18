"""
UPIS Phase 6.3: Controlled Global Intelligence Layer (`.uniforge/registry/global_intelligence.db`).

Strict privacy, governance, and isolation guarantees:
- Deny-by-default cross-project sharing (registration != opt-in).
- Explicit human/governor/founder authorization & auditable withdrawal/retention.
- Conservative anonymization & disclosure protection rejecting project IDs, paths,
  secrets, emails, IPs, and raw source code.
- Lifecycle: CANDIDATE -> CLASSIFIED -> SANITIZED -> VALIDATED -> APPROVED -> AGGREGATED -> INDEXED.
- Enforces configurable minimum independent contributors (default >= 3).
- Zero runtime dependency from per-project DBs onto the global layer.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterator

from unimemory.models import (
    GlobalPatternContribution,
    GlobalPatternRecord,
    GlobalSharingPolicy,
)
from unimemory.project_intelligence.proposals import (
    AUTHORIZED_HUMAN_ACTOR_TYPES,
    ApprovalGovernanceError,
)
from unimemory.project_intelligence.registry import validate_project_id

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


class GlobalIntelligenceLayer:
    """Privacy-preserving cross-project architectural pattern aggregator."""

    def __init__(
        self,
        global_db_path: Path | str,
        *,
        registry: Any | None = None,
        min_contributors: int = 3,
        read_only: bool = False,
    ) -> None:
        if min_contributors < 3:
            raise ValueError("min_contributors must be at least 3 for disclosure protection.")
        self.global_db_path = Path(global_db_path).resolve()
        self.registry = registry
        self.min_contributors = min_contributors
        self.read_only = read_only
        if not read_only:
            self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        if self.read_only:
            if not self.global_db_path.is_file():
                raise FileNotFoundError(f"Global intelligence DB not initialized: {self.global_db_path}")
            wal_path = Path(f"{self.global_db_path}-wal")
            q_params = "mode=ro" if (wal_path.exists() and wal_path.stat().st_size > 0) else "mode=ro&immutable=1"
            conn = sqlite3.connect(f"{self.global_db_path.as_uri()}?{q_params}", uri=True, timeout=10.0)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
            finally:
                conn.close()
            return
        self.global_db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.global_db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        try:
            yield conn
            if conn.in_transaction:
                conn.commit()
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS global_layer_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
            """)
            row = conn.execute("SELECT value FROM global_layer_meta WHERE key = 'digest_salt'").fetchone()
            if not row:
                conn.execute(
                    "INSERT INTO global_layer_meta (key, value) VALUES ('digest_salt', ?)",
                    (secrets.token_hex(32),),
                )

            conn.execute("""
                CREATE TABLE IF NOT EXISTS global_sharing_policies (
                    project_id TEXT PRIMARY KEY,
                    authorized INTEGER NOT NULL DEFAULT 0,
                    authorized_by TEXT NOT NULL DEFAULT '',
                    authorized_at TEXT NOT NULL DEFAULT '',
                    withdrawn_at TEXT NOT NULL DEFAULT '',
                    retention_policy TEXT NOT NULL DEFAULT 'REVOKE_UNPUBLISHED_AND_DECREMENT',
                    contributor_digest TEXT NOT NULL DEFAULT '',
                    governance_approval_request_id TEXT NOT NULL DEFAULT '',
                    governance_operation_id TEXT NOT NULL DEFAULT '',
                    credential_sha256 TEXT NOT NULL DEFAULT '',
                    key_id TEXT NOT NULL DEFAULT ''
                );
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS global_intelligence_contributions (
                    contribution_id TEXT PRIMARY KEY,
                    contributor_digest TEXT NOT NULL,
                    pattern_key TEXT NOT NULL,
                    category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    lifecycle_status TEXT NOT NULL CHECK(
                        lifecycle_status IN (
                            'CANDIDATE','CLASSIFIED','SANITIZED','VALIDATED',
                            'APPROVED','AGGREGATED','INDEXED','REJECTED','WITHDRAWN'
                        )
                    ),
                    sanitization_passed INTEGER NOT NULL DEFAULT 0,
                    rejection_reasons_json TEXT NOT NULL DEFAULT '[]',
                    approved_by TEXT NOT NULL DEFAULT '',
                    approved_at TEXT NOT NULL DEFAULT '',
                    audit_provenance_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    governance_approval_request_id TEXT NOT NULL DEFAULT '',
                    governance_operation_id TEXT NOT NULL DEFAULT '',
                    credential_sha256 TEXT NOT NULL DEFAULT '',
                    key_id TEXT NOT NULL DEFAULT '',
                    UNIQUE(contributor_digest, pattern_key)
                );
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS global_architectural_patterns (
                    pattern_key TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    contributor_count INTEGER NOT NULL DEFAULT 0,
                    min_required_contributors INTEGER NOT NULL DEFAULT 3,
                    aggregation_revision INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL CHECK(status IN ('PENDING_THRESHOLD','APPROVED','INDEXED','WITHDRAWN')),
                    updated_at TEXT NOT NULL
                );
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS global_aggregate_approvals (
                    approval_reference TEXT PRIMARY KEY,
                    aggregate_id TEXT NOT NULL,
                    source_revision TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN ('APPROVED','REVOKED')),
                    actor_id TEXT NOT NULL,
                    actor_type TEXT NOT NULL CHECK(actor_type IN ('human','governor','founder')),
                    rationale TEXT NOT NULL DEFAULT '',
                    approved_at TEXT NOT NULL,
                    revoked_at TEXT NOT NULL DEFAULT '',
                    governance_approval_request_id TEXT NOT NULL DEFAULT '',
                    governance_operation_id TEXT NOT NULL DEFAULT '',
                    credential_sha256 TEXT NOT NULL DEFAULT '',
                    key_id TEXT NOT NULL DEFAULT ''
                );
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS global_aggregate_approval_events (
                    event_id TEXT PRIMARY KEY,
                    approval_reference TEXT NOT NULL,
                    aggregate_id TEXT NOT NULL,
                    event_type TEXT NOT NULL CHECK(event_type IN ('APPROVED','REVOKED')),
                    actor_id TEXT NOT NULL,
                    actor_type TEXT NOT NULL CHECK(actor_type IN ('human','governor','founder')),
                    rationale TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    governance_approval_request_id TEXT NOT NULL DEFAULT '',
                    credential_sha256 TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY(approval_reference) REFERENCES global_aggregate_approvals(approval_reference)
                );
            """)
            sharing_columns = {
                row["name"] for row in conn.execute("PRAGMA table_info(global_sharing_policies)").fetchall()
            }
            for column, column_type in (
                ("contributor_digest", "TEXT NOT NULL DEFAULT ''"),
                ("governance_approval_request_id", "TEXT NOT NULL DEFAULT ''"),
                ("governance_operation_id", "TEXT NOT NULL DEFAULT ''"),
                ("credential_sha256", "TEXT NOT NULL DEFAULT ''"),
                ("key_id", "TEXT NOT NULL DEFAULT ''"),
            ):
                if column not in sharing_columns:
                    conn.execute(f"ALTER TABLE global_sharing_policies ADD COLUMN {column} {column_type}")

            contribution_columns = {
                row["name"] for row in conn.execute("PRAGMA table_info(global_intelligence_contributions)").fetchall()
            }
            for column, column_type in (
                ("governance_approval_request_id", "TEXT NOT NULL DEFAULT ''"),
                ("governance_operation_id", "TEXT NOT NULL DEFAULT ''"),
                ("credential_sha256", "TEXT NOT NULL DEFAULT ''"),
                ("key_id", "TEXT NOT NULL DEFAULT ''"),
            ):
                if column not in contribution_columns:
                    conn.execute(f"ALTER TABLE global_intelligence_contributions ADD COLUMN {column} {column_type}")

            # Fail closed for historical actor-label-only source consent and contribution approvals.
            conn.execute(
                """
                UPDATE global_sharing_policies
                SET authorized = 0,
                    withdrawn_at = CASE WHEN withdrawn_at = '' THEN 'LEGACY_UNVERIFIED' ELSE withdrawn_at END
                WHERE authorized = 1 AND (
                    governance_approval_request_id = '' OR governance_operation_id = ''
                    OR credential_sha256 = '' OR key_id = '' OR contributor_digest = ''
                )
                """
            )
            conn.execute(
                """
                UPDATE global_intelligence_contributions
                SET lifecycle_status = 'WITHDRAWN', updated_at = ?
                WHERE lifecycle_status IN ('APPROVED','AGGREGATED','INDEXED') AND (
                    governance_approval_request_id = '' OR governance_operation_id = ''
                    OR credential_sha256 = '' OR key_id = ''
                )
                """,
                (datetime.now(UTC).isoformat(),),
            )
            conn.execute(
                """
                UPDATE global_architectural_patterns
                SET status = 'WITHDRAWN', contributor_count = 0, updated_at = ?
                WHERE status IN ('APPROVED','INDEXED')
                  AND pattern_key IN (
                      SELECT pattern_key FROM global_intelligence_contributions
                      WHERE lifecycle_status = 'WITHDRAWN'
                        AND (
                            governance_approval_request_id = '' OR governance_operation_id = ''
                            OR credential_sha256 = '' OR key_id = ''
                        )
                  )
                """,
                (datetime.now(UTC).isoformat(),),
            )

            approval_columns = {
                row["name"] for row in conn.execute("PRAGMA table_info(global_aggregate_approvals)").fetchall()
            }
            for column, column_type in (
                ("governance_approval_request_id", "TEXT NOT NULL DEFAULT ''"),
                ("governance_operation_id", "TEXT NOT NULL DEFAULT ''"),
                ("credential_sha256", "TEXT NOT NULL DEFAULT ''"),
                ("key_id", "TEXT NOT NULL DEFAULT ''"),
            ):
                if column not in approval_columns:
                    conn.execute(f"ALTER TABLE global_aggregate_approvals ADD COLUMN {column} {column_type}")
            event_columns = {
                row["name"] for row in conn.execute("PRAGMA table_info(global_aggregate_approval_events)").fetchall()
            }
            for column, column_type in (
                ("governance_approval_request_id", "TEXT NOT NULL DEFAULT ''"),
                ("credential_sha256", "TEXT NOT NULL DEFAULT ''"),
            ):
                if column not in event_columns:
                    conn.execute(f"ALTER TABLE global_aggregate_approval_events ADD COLUMN {column} {column_type}")

            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS prevent_aggregate_approval_event_update
                BEFORE UPDATE ON global_aggregate_approval_events
                BEGIN SELECT RAISE(ABORT, 'aggregate approval events are append-only'); END;
            """)
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS prevent_aggregate_approval_event_delete
                BEFORE DELETE ON global_aggregate_approval_events
                BEGIN SELECT RAISE(ABORT, 'aggregate approval events are append-only'); END;
            """)
            conn.commit()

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

    def _contributor_digest(self, project_id: str) -> str:
        try:
            with self._connect() as conn:
                salt_row = conn.execute(
                    "SELECT value FROM global_layer_meta WHERE key = 'digest_salt'"
                ).fetchone()
                salt = str(salt_row["value"]) if salt_row else "fallback"
        except sqlite3.Error:
            # Legacy/read-only databases without the metadata table are never trusted
            # for consent; the fallback digest will not match a verified policy row.
            salt = "fallback"
        return hashlib.sha256(f"{salt}|{project_id}".encode("utf-8")).hexdigest()[:24]

    def _validate_human_actor(self, actor_id: str, actor_type: str) -> str:
        norm_type = actor_type.strip().lower()
        clean = actor_id.strip()
        if (
            norm_type not in AUTHORIZED_HUMAN_ACTOR_TYPES
            or not clean
            or clean.lower().startswith(("agent:", "agent-", "adapter:", "system:", "um-pie", "upis-", "bot:"))
        ):
            raise ApprovalGovernanceError(
                f"Actor '{actor_id}' ({actor_type}) cannot authorize global intelligence actions."
            )
        return clean

    @staticmethod
    def _sharing_scope_from_connection(
        conn: sqlite3.Connection,
        project_id: str,
        *,
        decision: str,
        retention_policy: str,
    ) -> dict[str, str]:
        row = conn.execute(
            """
            SELECT project_id, authorized, authorized_by, authorized_at,
                   withdrawn_at, retention_policy, contributor_digest,
                   governance_approval_request_id, governance_operation_id,
                   credential_sha256, key_id
            FROM global_sharing_policies WHERE project_id = ?
            """,
            (project_id,),
        ).fetchone()
        current_state = (
            {
                "project_id": str(row["project_id"]),
                "authorized": bool(row["authorized"]),
                "authorized_by": str(row["authorized_by"] or ""),
                "authorized_at": str(row["authorized_at"] or ""),
                "withdrawn_at": str(row["withdrawn_at"] or ""),
                "retention_policy": str(row["retention_policy"] or ""),
                "contributor_digest": str(row["contributor_digest"] or ""),
                "governance_approval_request_id": str(row["governance_approval_request_id"] or ""),
                "governance_operation_id": str(row["governance_operation_id"] or ""),
                "credential_sha256": str(row["credential_sha256"] or ""),
                "key_id": str(row["key_id"] or ""),
            }
            if row
            else {
                "project_id": project_id,
                "authorized": False,
                "authorized_by": "",
                "authorized_at": "",
                "withdrawn_at": "",
                "retention_policy": "",
                "contributor_digest": "",
                "governance_approval_request_id": "",
                "governance_operation_id": "",
                "credential_sha256": "",
                "key_id": "",
            }
        )
        current_digest = hashlib.sha256(
            json.dumps(current_state, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return {
            "project_id": project_id,
            "decision": decision,
            "current_policy_digest": current_digest,
            "retention_policy": retention_policy,
        }

    def project_sharing_scope(
        self,
        project_id: str,
        *,
        decision: str,
        retention_policy: str = "REVOKE_UNPUBLISHED_AND_DECREMENT",
    ) -> dict[str, str]:
        pid = validate_project_id(project_id)
        if decision not in {"AUTHORIZE", "WITHDRAW"}:
            raise ValueError("sharing decision must be AUTHORIZE or WITHDRAW")
        with self._connect() as conn:
            return self._sharing_scope_from_connection(
                conn, pid, decision=decision, retention_policy=retention_policy
            )

    def authorize_project_sharing(
        self,
        *,
        project_id: str,
        governance_db_path: Path | str,
        approval_request_id: str,
        retention_policy: str = "REVOKE_UNPUBLISHED_AND_DECREMENT",
    ) -> GlobalSharingPolicy:
        if self.read_only:
            raise GlobalGovernanceError("Cannot authorize project sharing from a read-only GlobalIntelligenceLayer")
        pid = validate_project_id(project_id)
        scope = self.project_sharing_scope(
            pid, decision="AUTHORIZE", retention_policy=retention_policy
        )
        operation_id = self.aggregate_approval_operation_id(
            scope, operation_type="GLOBAL_PROJECT_SHARING_AUTHORIZE"
        )
        provenance = self._verify_unigov_approval_record(
            governance_db_path,
            approval_request_id=approval_request_id,
            operation_id=operation_id,
            operation_type="GLOBAL_PROJECT_SHARING_AUTHORIZE",
            scope=scope,
        )
        now = datetime.now(UTC).isoformat()
        contributor_digest = self._contributor_digest(pid)
        with self._connect() as conn:
            if scope != self._sharing_scope_from_connection(
                conn, pid, decision="AUTHORIZE", retention_policy=retention_policy
            ):
                raise GlobalGovernanceError("Project sharing policy changed after UniGov approval request")
            conn.execute(
                """
                INSERT INTO global_sharing_policies (
                    project_id, authorized, authorized_by, authorized_at, withdrawn_at, retention_policy,
                    contributor_digest, governance_approval_request_id, governance_operation_id,
                    credential_sha256, key_id
                ) VALUES (?, 1, ?, ?, '', ?, ?, ?, ?, ?, ?)
                ON CONFLICT(project_id) DO UPDATE SET
                    authorized = 1,
                    authorized_by = excluded.authorized_by,
                    authorized_at = excluded.authorized_at,
                    withdrawn_at = '',
                    retention_policy = excluded.retention_policy,
                    contributor_digest = excluded.contributor_digest,
                    governance_approval_request_id = excluded.governance_approval_request_id,
                    governance_operation_id = excluded.governance_operation_id,
                    credential_sha256 = excluded.credential_sha256,
                    key_id = excluded.key_id
                """,
                (
                    pid, provenance["actor_id"], now, retention_policy,
                    contributor_digest, approval_request_id, operation_id,
                    provenance["credential_sha256"], provenance["key_id"],
                ),
            )
            conn.commit()
        return self.get_sharing_policy(pid)

    def withdraw_project_sharing(
        self,
        *,
        project_id: str,
        governance_db_path: Path | str,
        approval_request_id: str,
    ) -> dict[str, Any]:
        if self.read_only:
            raise GlobalGovernanceError("Cannot withdraw project sharing from a read-only GlobalIntelligenceLayer")
        pid = validate_project_id(project_id)
        scope = self.project_sharing_scope(
            pid, decision="WITHDRAW", retention_policy="REVOKE_UNPUBLISHED_AND_DECREMENT"
        )
        operation_id = self.aggregate_approval_operation_id(
            scope, operation_type="GLOBAL_PROJECT_SHARING_WITHDRAW"
        )
        provenance = self._verify_unigov_approval_record(
            governance_db_path,
            approval_request_id=approval_request_id,
            operation_id=operation_id,
            operation_type="GLOBAL_PROJECT_SHARING_WITHDRAW",
            scope=scope,
        )
        now = datetime.now(UTC).isoformat()
        digest = self._contributor_digest(pid)

        with self._connect() as conn:
            if scope != self._sharing_scope_from_connection(
                conn, pid, decision="WITHDRAW",
                retention_policy="REVOKE_UNPUBLISHED_AND_DECREMENT",
            ):
                raise GlobalGovernanceError("Project sharing policy changed after UniGov withdrawal request")
            conn.execute(
                """
                INSERT INTO global_sharing_policies (
                    project_id, authorized, authorized_by, authorized_at, withdrawn_at, retention_policy,
                    contributor_digest, governance_approval_request_id, governance_operation_id,
                    credential_sha256, key_id
                ) VALUES (?, 0, ?, '', ?, 'REVOKE_UNPUBLISHED_AND_DECREMENT', ?, ?, ?, ?, ?)
                ON CONFLICT(project_id) DO UPDATE SET
                    authorized = 0,
                    withdrawn_at = excluded.withdrawn_at,
                    governance_approval_request_id = excluded.governance_approval_request_id,
                    governance_operation_id = excluded.governance_operation_id,
                    credential_sha256 = excluded.credential_sha256,
                    key_id = excluded.key_id
                """,
                (
                    pid, provenance["actor_id"], now, digest, approval_request_id, operation_id,
                    provenance["credential_sha256"], provenance["key_id"],
                ),
            )
            affected_patterns = [
                str(r["pattern_key"])
                for r in conn.execute(
                    """
                    SELECT DISTINCT pattern_key FROM global_intelligence_contributions
                    WHERE contributor_digest = ? AND lifecycle_status IN ('APPROVED','AGGREGATED','INDEXED')
                    """,
                    (digest,),
                ).fetchall()
            ]
            conn.execute(
                """
                UPDATE global_intelligence_contributions
                SET lifecycle_status = 'WITHDRAWN', updated_at = ?
                WHERE contributor_digest = ?
                """,
                (now, digest),
            )
            retired_count = 0
            for pkey in affected_patterns:
                pat_row = conn.execute(
                    "SELECT status FROM global_architectural_patterns WHERE pattern_key = ?",
                    (pkey,),
                ).fetchone()
                if not pat_row:
                    continue
                surviving = int(
                    conn.execute(
                        """
                        SELECT count(DISTINCT c.contributor_digest)
                        FROM global_intelligence_contributions AS c
                        JOIN global_sharing_policies AS s
                          ON s.contributor_digest = c.contributor_digest
                        WHERE c.pattern_key = ?
                          AND c.lifecycle_status IN ('APPROVED','AGGREGATED','INDEXED')
                          AND c.governance_approval_request_id != '' AND c.credential_sha256 != ''
                          AND s.authorized = 1 AND s.withdrawn_at = ''
                          AND s.governance_approval_request_id != '' AND s.credential_sha256 != ''
                        """,
                        (pkey,),
                    ).fetchone()[0]
                )
                if surviving < self.min_contributors:
                    conn.execute(
                        """
                        UPDATE global_architectural_patterns
                        SET contributor_count = ?, status = 'WITHDRAWN', aggregation_revision = aggregation_revision + 1, updated_at = ?
                        WHERE pattern_key = ?
                        """,
                        (surviving, now, pkey),
                    )
                    if str(pat_row["status"]) in ("APPROVED", "INDEXED"):
                        retired_count += 1
                else:
                    conn.execute(
                        """
                        UPDATE global_architectural_patterns
                        SET contributor_count = ?, aggregation_revision = aggregation_revision + 1, updated_at = ?
                        WHERE pattern_key = ?
                        """,
                        (surviving, now, pkey),
                    )
            conn.commit()
        return {
            "project_id": pid,
            "withdrawn": True,
            "patterns_checked": len(affected_patterns),
            "patterns_retired_below_threshold": retired_count,
        }

    def get_sharing_policy(self, project_id: str) -> GlobalSharingPolicy:
        pid = validate_project_id(project_id)
        if self.read_only and not self.global_db_path.is_file():
            return GlobalSharingPolicy(project_id=pid, authorized=False)
        expected_digest = self._contributor_digest(pid)
        with self._connect() as conn:
            has_tbl = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='global_sharing_policies'"
            ).fetchone()
            if not has_tbl:
                return GlobalSharingPolicy(project_id=pid, authorized=False)
            row = conn.execute(
                "SELECT * FROM global_sharing_policies WHERE project_id = ?",
                (pid,),
            ).fetchone()
            if not row:
                return GlobalSharingPolicy(project_id=pid, authorized=False)
            required_columns = {
                "governance_approval_request_id", "governance_operation_id",
                "credential_sha256", "key_id", "contributor_digest",
            }
            if not required_columns.issubset(row.keys()):
                return GlobalSharingPolicy(project_id=pid, authorized=False)
            request_id = str(row["governance_approval_request_id"] or "")
            operation_id = str(row["governance_operation_id"] or "")
            credential_sha256 = str(row["credential_sha256"] or "").lower()
            key_id = str(row["key_id"] or "")
            governance_provenance_present = bool(
                request_id
                and operation_id
                and key_id
                and str(row["contributor_digest"] or "") == expected_digest
                and len(credential_sha256) == 64
                and all(ch in "0123456789abcdef" for ch in credential_sha256)
            )
            return GlobalSharingPolicy(
                project_id=str(row["project_id"]),
                authorized=bool(row["authorized"]) and not str(row["withdrawn_at"]) and governance_provenance_present,
                authorized_by=str(row["authorized_by"]),
                authorized_at=str(row["authorized_at"]),
                withdrawn_at=str(row["withdrawn_at"]),
                retention_policy=str(row["retention_policy"]),
                governance_provenance_present=governance_provenance_present,
                governance_approval_request_id=request_id,
            )

    def _forbidden_project_tokens(self, project_id: str) -> set[str]:
        tokens: set[str] = set()

        def _add_variants(raw: str) -> None:
            clean = raw.strip().lower()
            if len(clean) >= 4:
                tokens.add(clean)
                tokens.add(clean.replace("_", "-"))
                tokens.add(clean.replace("-", "_"))
                spaced = re.sub(r"[-_]+", " ", clean).strip()
                if len(spaced) >= 4:
                    tokens.add(spaced)

        _add_variants(project_id)
        if self.registry is not None:
            for p in self.registry.list_projects():
                _add_variants(str(p.get("project_id", "")))
                _add_variants(str(p.get("project_name", "")))
        return {t for t in tokens if len(t) >= 4}

    def sanitize_and_validate(
        self,
        *,
        project_id: str,
        category: str,
        title: str,
        description: str,
    ) -> list[str]:
        """Reject any payload carrying secrets, paths, emails/IPs, internal IDs/hashes, raw code, or identifying project tokens."""
        reasons: list[str] = []
        if category not in PERMITTED_GLOBAL_CATEGORIES:
            reasons.append(f"DISALLOWED_CATEGORY:{category}")
        combined = f"{title}\n{description}".strip()
        if len(title.strip()) < 5 or len(description.strip()) < 12:
            reasons.append("INSUFFICIENT_ABSTRACTION_DETAIL")
        if _SECRET_PATTERNS.search(combined):
            reasons.append("DISCLOSURE_RISK_SECRET_PATTERN")
        if _PATH_PATTERN.search(combined):
            reasons.append("DISCLOSURE_RISK_FILE_PATH")
        if _CODE_PATTERN.search(combined):
            reasons.append("DISCLOSURE_RISK_RAW_SOURCE_CODE")
        if _EMAIL_IP_PATTERN.search(combined):
            reasons.append("DISCLOSURE_RISK_EMAIL_OR_IP")
        if _INTERNAL_ID_OR_HASH_PATTERN.search(combined):
            reasons.append("DISCLOSURE_RISK_INTERNAL_ID_OR_HASH")

        low = combined.lower()
        for tok in sorted(self._forbidden_project_tokens(project_id)):
            if re.search(rf"\b{re.escape(tok)}\b", low):
                reasons.append("DISCLOSURE_RISK_PROJECT_IDENTIFIER")
                break
        return reasons

    def submit_candidate(
        self,
        *,
        project_id: str,
        category: str,
        title: str,
        description: str,
        pattern_key: str | None = None,
    ) -> GlobalPatternContribution:
        """
        Execute CANDIDATE -> CLASSIFIED -> SANITIZED -> VALIDATED (or REJECTED).
        Requires explicit active sharing opt-in (deny-by-default).
        """
        pid = validate_project_id(project_id)
        policy = self.get_sharing_policy(pid)
        if not policy.authorized:
            raise GlobalGovernanceError(
                f"Project '{pid}' is NOT authorized for Global Intelligence sharing (deny-by-default)."
            )

        norm_cat = category.strip().upper()
        clean_title = " ".join(title.split())
        clean_desc = " ".join(description.split())
        pkey = pattern_key or hashlib.sha256(f"{norm_cat}|{clean_title.lower()}".encode()).hexdigest()[:16]
        digest = self._contributor_digest(pid)
        cid = f"gcontrib-{hashlib.sha256(f'{digest}:{pkey}'.encode()).hexdigest()[:14]}"
        now = datetime.now(UTC).isoformat()

        reasons = self.sanitize_and_validate(
            project_id=pid,
            category=norm_cat,
            title=clean_title,
            description=clean_desc,
        )
        sanitization_passed = len(reasons) == 0
        status = "VALIDATED" if sanitization_passed else "REJECTED"

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO global_intelligence_contributions (
                    contribution_id, contributor_digest, pattern_key, category, title, description,
                    lifecycle_status, sanitization_passed, rejection_reasons_json, approved_by,
                    approved_at, audit_provenance_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', '', ?, ?, ?)
                ON CONFLICT(contributor_digest, pattern_key) DO UPDATE SET
                    category = excluded.category,
                    title = excluded.title,
                    description = excluded.description,
                    lifecycle_status = excluded.lifecycle_status,
                    sanitization_passed = excluded.sanitization_passed,
                    rejection_reasons_json = excluded.rejection_reasons_json,
                    updated_at = excluded.updated_at
                """,
                (
                    cid,
                    digest,
                    pkey,
                    norm_cat,
                    clean_title,
                    clean_desc,
                    status,
                    1 if sanitization_passed else 0,
                    json.dumps(reasons),
                    json.dumps({"sanitized": sanitization_passed, "category": norm_cat}),
                    now,
                    now,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM global_intelligence_contributions WHERE contributor_digest = ? AND pattern_key = ?",
                (digest, pkey),
            ).fetchone()
        return self._row_to_contrib(row)

    def _contribution_approval_scope_from_row(self, row: sqlite3.Row) -> dict[str, str]:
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
        digest = hashlib.sha256(
            json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        return {
            "contribution_id": content["contribution_id"],
            "contributor_digest": content["contributor_digest"],
            "pattern_key": content["pattern_key"],
            "content_digest": digest,
            "lifecycle_status": str(row["lifecycle_status"]),
            "decision": "APPROVE",
        }

    def contribution_approval_scope(self, contribution_id: str) -> dict[str, str]:
        clean_id = contribution_id.strip()
        if not clean_id:
            raise ValueError("contribution_id is required")
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM global_intelligence_contributions WHERE contribution_id = ?",
                (clean_id,),
            ).fetchone()
        if row is None:
            raise KeyError(f"Global contribution '{clean_id}' not found")
        return self._contribution_approval_scope_from_row(row)

    def approve_and_aggregate(
        self,
        *,
        contribution_id: str,
        governance_db_path: Path | str,
        approval_request_id: str,
    ) -> GlobalPatternContribution:
        """
        Human-only transition: VALIDATED -> APPROVED -> AGGREGATED -> INDEXED.
        Requires a UniGov credential-bound human decision for the exact contribution content.
        """
        if self.read_only:
            raise GlobalGovernanceError("Cannot approve contributions from a read-only GlobalIntelligenceLayer")
        if not self._verify_active_source_provenance(governance_db_path):
            raise GlobalGovernanceError("Existing source consent or contribution provenance is not valid")
        scope = self.contribution_approval_scope(contribution_id)
        operation_id = self.aggregate_approval_operation_id(
            scope, operation_type="GLOBAL_CONTRIBUTION_APPROVAL"
        )
        provenance = self._verify_unigov_approval_record(
            governance_db_path,
            approval_request_id=approval_request_id,
            operation_id=operation_id,
            operation_type="GLOBAL_CONTRIBUTION_APPROVAL",
            scope=scope,
        )
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM global_intelligence_contributions WHERE contribution_id = ?",
                (contribution_id,),
            ).fetchone()
            if not row:
                raise KeyError(f"Global contribution '{contribution_id}' not found.")
            if self._contribution_approval_scope_from_row(row) != scope:
                raise GlobalGovernanceError("Contribution content or lifecycle changed after UniGov approval request")
            active_consent = conn.execute(
                """
                SELECT 1 FROM global_sharing_policies
                WHERE contributor_digest = ? AND authorized = 1 AND withdrawn_at = ''
                  AND governance_approval_request_id != '' AND credential_sha256 != ''
                LIMIT 1
                """,
                (str(row["contributor_digest"]),),
            ).fetchone()
            if active_consent is None:
                raise GlobalGovernanceError("Source project sharing consent is not currently authorized")
            if str(row["lifecycle_status"]) in ("REJECTED", "WITHDRAWN") or not bool(row["sanitization_passed"]):
                raise GlobalGovernanceError(
                    f"Cannot approve '{contribution_id}' with status='{row['lifecycle_status']}'."
                )

            pkey = str(row["pattern_key"])
            conn.execute(
                """
                UPDATE global_intelligence_contributions
                SET lifecycle_status = 'APPROVED', approved_by = ?, approved_at = ?, updated_at = ?,
                    governance_approval_request_id = ?, governance_operation_id = ?,
                    credential_sha256 = ?, key_id = ?
                WHERE contribution_id = ?
                """,
                (
                    provenance["actor_id"], now, now, approval_request_id, operation_id,
                    provenance["credential_sha256"], provenance["key_id"], contribution_id,
                ),
            )
            distinct_cnt = int(
                conn.execute(
                    """
                    SELECT count(DISTINCT c.contributor_digest)
                    FROM global_intelligence_contributions AS c
                    JOIN global_sharing_policies AS s
                      ON s.contributor_digest = c.contributor_digest
                    WHERE c.pattern_key = ?
                      AND c.lifecycle_status IN ('APPROVED','AGGREGATED','INDEXED')
                      AND c.governance_approval_request_id != ''
                      AND c.credential_sha256 != ''
                      AND s.authorized = 1 AND s.withdrawn_at = ''
                      AND s.governance_approval_request_id != ''
                      AND s.credential_sha256 != ''
                    """,
                    (pkey,),
                ).fetchone()[0]
            )
            pattern_status = "INDEXED" if distinct_cnt >= self.min_contributors else "PENDING_THRESHOLD"
            if distinct_cnt >= self.min_contributors:
                conn.execute(
                    """
                    UPDATE global_intelligence_contributions
                    SET lifecycle_status = 'INDEXED', updated_at = ?
                    WHERE pattern_key = ? AND lifecycle_status IN ('APPROVED','AGGREGATED')
                      AND governance_approval_request_id != '' AND credential_sha256 != ''
                      AND contributor_digest IN (
                          SELECT contributor_digest FROM global_sharing_policies
                          WHERE authorized = 1 AND withdrawn_at = ''
                            AND governance_approval_request_id != '' AND credential_sha256 != ''
                      )
                    """,
                    (now, pkey),
                )

            conn.execute(
                """
                INSERT INTO global_architectural_patterns (
                    pattern_key, category, title, description, contributor_count,
                    min_required_contributors, aggregation_revision, status, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
                ON CONFLICT(pattern_key) DO UPDATE SET
                    contributor_count = excluded.contributor_count,
                    min_required_contributors = excluded.min_required_contributors,
                    aggregation_revision = global_architectural_patterns.aggregation_revision + 1,
                    status = excluded.status,
                    updated_at = excluded.updated_at
                """,
                (
                    pkey,
                    row["category"],
                    row["title"],
                    row["description"],
                    distinct_cnt,
                    self.min_contributors,
                    pattern_status,
                    now,
                ),
            )
            conn.commit()
            updated = conn.execute(
                "SELECT * FROM global_intelligence_contributions WHERE contribution_id = ?",
                (contribution_id,),
            ).fetchone()
        return self._row_to_contrib(updated)

    def query_global_patterns(
        self,
        *,
        category: str | None = None,
        query: str = "",
        governance_db_path: Path | str | None = None,
    ) -> list[GlobalPatternRecord]:
        """Return patterns only when every active source consent and contribution has live UniGov provenance."""
        if governance_db_path is None or not self._verify_active_source_provenance(governance_db_path):
            return []
        with self._connect() as conn:
            sql = """
                SELECT p.*,
                       count(DISTINCT c.contributor_digest) AS verified_contributor_count
                FROM global_architectural_patterns AS p
                JOIN global_intelligence_contributions AS c
                  ON c.pattern_key = p.pattern_key
                JOIN global_sharing_policies AS s
                  ON s.contributor_digest = c.contributor_digest
                WHERE p.status IN ('APPROVED','INDEXED')
                  AND c.lifecycle_status IN ('APPROVED','AGGREGATED','INDEXED')
                  AND c.governance_approval_request_id != ''
                  AND c.credential_sha256 != ''
                  AND s.authorized = 1 AND s.withdrawn_at = ''
                  AND s.governance_approval_request_id != ''
                  AND s.credential_sha256 != ''
            """
            params: list[Any] = []
            if category:
                sql += " AND p.category = ?"
                params.append(category.strip().upper())
            sql += """
                GROUP BY p.pattern_key
                HAVING count(DISTINCT c.contributor_digest) >= ?
                ORDER BY verified_contributor_count DESC, p.title ASC
            """
            params.append(self.min_contributors)
            try:
                rows = conn.execute(sql, tuple(params)).fetchall()
            except sqlite3.Error:
                return []

        q_low = query.strip().lower()
        results: list[GlobalPatternRecord] = []
        for row in rows:
            if q_low and q_low not in str(row["title"]).lower() and q_low not in str(row["description"]).lower():
                continue
            results.append(
                GlobalPatternRecord(
                    pattern_key=str(row["pattern_key"]),
                    category=str(row["category"]),
                    title=str(row["title"]),
                    description=str(row["description"]),
                    contributor_count=int(row["verified_contributor_count"]),
                    min_required_contributors=int(row["min_required_contributors"]),
                    status=str(row["status"]),
                    updated_at=str(row["updated_at"]),
                )
            )
        return results

    def diagnostics(self) -> dict[str, Any]:
        """Non-mutating Global Intelligence Layer health snapshot."""
        if self.read_only and not self.global_db_path.is_file():
            return {
                "available": False,
                "status": "UNINITIALIZED",
                "db_path": str(self.global_db_path),
                "min_contributors": self.min_contributors,
                "authorized_projects_count": 0,
                "contributions_count": 0,
                "published_patterns_count": 0,
            }
        try:
            with self._connect() as conn:
                check = conn.execute("PRAGMA quick_check;").fetchone()[0]
                tables = {
                    str(r[0])
                    for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
                }
                opt_in_cnt = (
                    int(
                        conn.execute(
                            """SELECT count(*) FROM global_sharing_policies
                               WHERE authorized = 1 AND withdrawn_at = ''
                                 AND governance_approval_request_id != '' AND credential_sha256 != ''"""
                        ).fetchone()[0]
                    )
                    if "global_sharing_policies" in tables
                    else 0
                )
                contrib_cnt = (
                    int(conn.execute("SELECT count(*) FROM global_intelligence_contributions").fetchone()[0])
                    if "global_intelligence_contributions" in tables
                    else 0
                )
                published_cnt = (
                    int(
                        conn.execute(
                            """
                            SELECT count(*) FROM (
                                SELECT p.pattern_key
                                FROM global_architectural_patterns AS p
                                JOIN global_intelligence_contributions AS c
                                  ON c.pattern_key = p.pattern_key
                                JOIN global_sharing_policies AS s
                                  ON s.contributor_digest = c.contributor_digest
                                WHERE p.status IN ('APPROVED','INDEXED')
                                  AND c.lifecycle_status IN ('APPROVED','AGGREGATED','INDEXED')
                                  AND c.governance_approval_request_id != '' AND c.credential_sha256 != ''
                                  AND s.authorized = 1 AND s.withdrawn_at = ''
                                  AND s.governance_approval_request_id != '' AND s.credential_sha256 != ''
                                GROUP BY p.pattern_key
                                HAVING count(DISTINCT c.contributor_digest) >= ?
                            )
                            """,
                            (self.min_contributors,),
                        ).fetchone()[0]
                    )
                    if "global_architectural_patterns" in tables
                    else 0
                )
            return {
                "available": check == "ok",
                "status": "HEALTHY" if check == "ok" else "DEGRADED",
                "db_path": str(self.global_db_path),
                "min_contributors": self.min_contributors,
                "authorized_projects_count": opt_in_cnt,
                "contributions_count": contrib_cnt,
                "published_patterns_count": published_cnt,
            }
        except Exception as exc:
            return {
                "available": False,
                "status": "UNAVAILABLE",
                "db_path": str(self.global_db_path),
                "error": str(exc)[:200],
            }

    @staticmethod
    def _row_to_contrib(row: sqlite3.Row) -> GlobalPatternContribution:
        return GlobalPatternContribution(
            contribution_id=str(row["contribution_id"]),
            pattern_key=str(row["pattern_key"]),
            category=str(row["category"]),
            title=str(row["title"]),
            description=str(row["description"]),
            lifecycle_status=str(row["lifecycle_status"]),
            contributor_digest=str(row["contributor_digest"]),
            approved_by=str(row["approved_by"]),
            sanitization_passed=bool(row["sanitization_passed"]),
            rejection_reasons=json.loads(row["rejection_reasons_json"] or "[]"),
            created_at=str(row["created_at"]),
        )
