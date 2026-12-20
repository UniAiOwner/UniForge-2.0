"""
UniBus Core Engine.
Single source of truth for:
1. Real-Time Unix Domain Socket (UDS) IPC (< 0.1ms)
2. Distributed Work Mutex Leases (File/Task collision protection)
3. Priority Event Pub/Sub
4. Architectural Constraints Tuple Space
5. Architectural Decision Records (ADRs)
6. Agent Heartbeat & Liveness
"""

import json
import logging
import uuid
from typing import List, Optional, Any, Dict, Tuple, Iterator
from datetime import datetime, timezone, timedelta
from pathlib import Path

from unibus.config import (
    CANONICAL_DB_PATH,
    CANONICAL_SOCKET_PATH,
    DEFAULT_LEASE_TTL_SECONDS,
    MAX_LEASE_TTL_SECONDS,
    MAX_EVENT_BYTES,
    STALE_HEARTBEAT_THRESHOLD_SECONDS,
)
from unibus.db import DatabaseManager
from unibus.uds import is_uds_server_alive, publish_uds_sync
from unibus.models import (
    ConstraintRecord,
    DecisionRecord,
    DecisionStatus,
    WorkLeaseRecord,
    EventRecord,
    EventPriority,
    EventStatus,
    AgentHeartbeatRecord,
    AgentStatus,
    MeshEnvelope,
    BlackboardEntry,
    ViewClock,
    get_current_utc_iso,
    parse_utc_iso,
)

logger = logging.getLogger(__name__)

_SQL_BATCH_SIZE = 500


def _batched(items: List[str], batch_size: int = _SQL_BATCH_SIZE) -> Iterator[List[str]]:
    for idx in range(0, len(items), batch_size):
        yield items[idx : idx + batch_size]


def _topic_to_like_pattern(topic: str) -> str:
    escaped = topic.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return escaped.replace("*", "%")


class UniBus:
    """Unified UniBus Engine coordinating real-time IPC and persistent shared state."""

    def __init__(
        self,
        db_path: Path = CANONICAL_DB_PATH,
        socket_path: Path = CANONICAL_SOCKET_PATH
    ):
        self.db_path = Path(db_path)
        self.socket_path = Path(socket_path)
        self.db = DatabaseManager(self.db_path)

    # ==========================================
    # 1. Architectural Constraints
    # ==========================================

    def set_constraint(
        self,
        key: str,
        value: Any,
        domain: str = "GENERAL",
        unit: Optional[str] = None,
        rationale: Optional[str] = None,
        imposing_agent: str = "system"
    ) -> ConstraintRecord:
        val_json = json.dumps(value)
        now_iso = get_current_utc_iso()

        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT version FROM architectural_constraints WHERE constraint_key = ?",
                (key,)
            ).fetchone()
            new_version = (row["version"] + 1) if row else 1

            conn.execute(
                """
                INSERT INTO architectural_constraints 
                (constraint_key, domain, value_json, unit, rationale, imposing_agent, version, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(constraint_key) DO UPDATE SET
                    domain = excluded.domain,
                    value_json = excluded.value_json,
                    unit = excluded.unit,
                    rationale = excluded.rationale,
                    imposing_agent = excluded.imposing_agent,
                    version = excluded.version,
                    updated_at = excluded.updated_at
                """,
                (key, domain.upper(), val_json, unit, rationale, imposing_agent, new_version, now_iso)
            )

        return ConstraintRecord(
            constraint_key=key,
            domain=domain.upper(),
            value_json=val_json,
            unit=unit,
            rationale=rationale,
            imposing_agent=imposing_agent,
            version=new_version,
            updated_at=now_iso
        )

    def get_constraint(self, key: str, domain: Optional[str] = None) -> Optional[ConstraintRecord]:
        query = "SELECT * FROM architectural_constraints WHERE constraint_key = ?"
        params = [key]
        if domain:
            query += " AND domain = ?"
            params.append(domain.upper())

        conn = self.db.get_connection()
        try:
            row = conn.execute(query, params).fetchone()
            if not row:
                return None
            return ConstraintRecord(**dict(row))
        finally:
            conn.close()

    def list_constraints(self, domain: Optional[str] = None) -> List[ConstraintRecord]:
        query = "SELECT * FROM architectural_constraints"
        params = []
        if domain:
            query += " WHERE domain = ?"
            params.append(domain.upper())
        query += " ORDER BY domain ASC, constraint_key ASC"

        conn = self.db.get_connection()
        try:
            rows = conn.execute(query, params).fetchall()
            return [ConstraintRecord(**dict(r)) for r in rows]
        finally:
            conn.close()

    # ==========================================
    # 2. Architectural Decisions (ADR)
    # ==========================================

    def log_decision(
        self,
        title: str,
        decision_text: str = "",
        rationale: str = "",
        consequences: str = "",
        author_agent: str = "system",
        status: DecisionStatus = DecisionStatus.ACCEPTED,
        decision_id: Optional[str] = None
    ) -> DecisionRecord:
        did = decision_id or f"adr_{uuid.uuid4().hex[:8]}"
        now_iso = get_current_utc_iso()

        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO architectural_decisions
                (decision_id, title, status, decision_text, rationale, consequences, author_agent, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(decision_id) DO UPDATE SET
                    title = excluded.title,
                    status = excluded.status,
                    decision_text = excluded.decision_text,
                    rationale = excluded.rationale,
                    consequences = excluded.consequences,
                    author_agent = excluded.author_agent,
                    timestamp = excluded.timestamp
                """,
                (did, title, status.value, decision_text, rationale, consequences, author_agent, now_iso)
            )

        return DecisionRecord(
            decision_id=did,
            title=title,
            status=status,
            decision_text=decision_text,
            rationale=rationale,
            consequences=consequences,
            author_agent=author_agent,
            timestamp=now_iso
        )

    def list_decisions(self, status: Optional[DecisionStatus] = None) -> List[DecisionRecord]:
        query = "SELECT * FROM architectural_decisions"
        params = []
        if status:
            query += " WHERE status = ?"
            params.append(status.value)
        query += " ORDER BY timestamp DESC"

        conn = self.db.get_connection()
        try:
            rows = conn.execute(query, params).fetchall()
            return [DecisionRecord(**dict(r)) for r in rows]
        finally:
            conn.close()

    def supersede_decision(self, old_id: str, new_id: str) -> bool:
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE architectural_decisions 
                SET status = 'SUPERSEDED', superseded_by = ? 
                WHERE decision_id = ?
                """,
                (new_id, old_id)
            )
            return cursor.rowcount > 0

    def revoke_decision(self, decision_id: str, rationale: str = "") -> bool:
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE architectural_decisions 
                SET status = 'REVOKED', rationale = CASE WHEN ? != '' THEN rationale || ' [REVOKED: ' || ? || ']' ELSE rationale END
                WHERE decision_id = ?
                """,
                (rationale, rationale, decision_id)
            )
            return cursor.rowcount > 0

    # ==========================================
    # 3. Distributed Work Leases (Atomic Mutex)
    # ==========================================

    def acquire_lease(
        self,
        resource_id: str,
        owner_agent: str,
        ttl_seconds: int = DEFAULT_LEASE_TTL_SECONDS,
        metadata: Optional[Dict[str, Any]] = None,
        scope: str = "global",
    ) -> Tuple[bool, Optional[WorkLeaseRecord], str]:
        ttl_seconds = max(1, min(int(ttl_seconds), MAX_LEASE_TTL_SECONDS))
        now_dt = datetime.now(timezone.utc)
        now_iso = now_dt.isoformat()
        exp_dt = now_dt + timedelta(seconds=ttl_seconds)
        exp_iso = exp_dt.isoformat()

        with self.db.transaction() as conn:
            existing = conn.execute(
                "SELECT * FROM work_leases WHERE resource_id = ?",
                (resource_id,)
            ).fetchone()

            preserved_meta_json: Optional[str] = None
            if existing:
                cur_owner = existing["owner_agent"]
                cur_exp_str = existing["expires_at"]
                try:
                    cur_exp_dt = parse_utc_iso(cur_exp_str)
                    is_active = now_dt <= cur_exp_dt
                except (ValueError, TypeError) as exc:
                    logger.warning("Invalid expires_at on lease %s: %s", resource_id, exc)
                    cur_exp_dt = now_dt
                    is_active = False

                if is_active and cur_owner != owner_agent:
                    remaining = (cur_exp_dt - now_dt).total_seconds()
                    rec = WorkLeaseRecord(**dict(existing))
                    return False, rec, f"Resource locked by '{cur_owner}' for another {remaining:.1f}s"

                if cur_owner == owner_agent and metadata is None:
                    preserved_meta_json = existing["metadata_json"]

            meta_json = preserved_meta_json if preserved_meta_json is not None else json.dumps(metadata or {})

            conn.execute(
                """
                INSERT INTO work_leases (resource_id, owner_agent, acquired_at, expires_at, ttl_seconds, scope, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(resource_id) DO UPDATE SET
                    owner_agent = excluded.owner_agent,
                    acquired_at = excluded.acquired_at,
                    expires_at = excluded.expires_at,
                    ttl_seconds = excluded.ttl_seconds,
                    scope = excluded.scope,
                    metadata_json = excluded.metadata_json
                """,
                (resource_id, owner_agent, now_iso, exp_iso, ttl_seconds, scope, meta_json)
            )

        new_rec = WorkLeaseRecord(
            resource_id=resource_id,
            owner_agent=owner_agent,
            acquired_at=now_iso,
            expires_at=exp_iso,
            ttl_seconds=ttl_seconds,
            scope=scope,
            metadata_json=meta_json
        )
        return True, new_rec, "Lease acquired successfully"

    def acquire_leveled_lease(
        self,
        resource_id: str,
        owner_agent: str,
        *,
        level: int = 0,
        held_levels: Optional[List[int]] = None,
        ttl_seconds: int = DEFAULT_LEASE_TTL_SECONDS,
        metadata: Optional[Dict[str, Any]] = None,
        scope: str = "global",
    ) -> Tuple[bool, Optional[WorkLeaseRecord], str]:
        """Acquire a lease only if `level` strictly exceeds all `held_levels` (deadlock-free)."""
        if held_levels and level <= max(held_levels):
            return (
                False,
                None,
                f"LEASE_ORDER_VIOLATION: requested level {level} must exceed held levels {held_levels}",
            )
        merged_meta = dict(metadata or {})
        merged_meta["lock_level"] = level
        return self.acquire_lease(
            resource_id=resource_id,
            owner_agent=owner_agent,
            ttl_seconds=ttl_seconds,
            metadata=merged_meta,
            scope=scope,
        )

    @staticmethod
    def detect_concurrent_write_race(
        *,
        prior_agent: str,
        prior_seq: int,
        prior_writes: bool,
        current_writes: bool,
        current_view: ViewClock,
    ) -> bool:
        """Check whether two accesses conflict without a happens-before edge in `current_view`."""
        return ViewClock.has_write_race(
            prior_agent=prior_agent,
            prior_seq=prior_seq,
            prior_writes=prior_writes,
            current_writes=current_writes,
            current_view=current_view,
        )

    def release_lease(
        self,
        resource_id: str,
        owner_agent: Optional[str] = None,
        force: bool = False,
    ) -> bool:
        with self.db.transaction() as conn:
            query = "DELETE FROM work_leases WHERE resource_id = ?"
            params: List[Any] = [resource_id]
            if not force and owner_agent is not None:
                query += " AND owner_agent = ?"
                params.append(owner_agent)
            cursor = conn.execute(query, params)
            return cursor.rowcount > 0

    def renew_lease(
        self,
        resource_id: str,
        owner_agent: str,
        ttl_seconds: int = DEFAULT_LEASE_TTL_SECONDS
    ) -> Tuple[bool, Optional[WorkLeaseRecord], str]:
        """Atomically extend an active lease only if still owned by owner_agent and unexpired."""
        ttl_seconds = max(1, min(int(ttl_seconds), MAX_LEASE_TTL_SECONDS))
        now_dt = datetime.now(timezone.utc)
        new_exp_iso = (now_dt + timedelta(seconds=ttl_seconds)).isoformat()

        with self.db.transaction() as conn:
            existing = conn.execute(
                "SELECT * FROM work_leases WHERE resource_id = ?",
                (resource_id,)
            ).fetchone()
            if not existing:
                return False, None, "Lease not found"

            rec = WorkLeaseRecord(**dict(existing))
            if existing["owner_agent"] != owner_agent:
                return False, rec, f"Lease owned by '{existing['owner_agent']}'"

            try:
                cur_exp_dt = parse_utc_iso(existing["expires_at"])
                is_active = now_dt <= cur_exp_dt
            except (ValueError, TypeError) as exc:
                logger.warning("Invalid expires_at on lease %s during renew: %s", resource_id, exc)
                is_active = False

            if not is_active:
                return False, rec, "Lease already expired"

            conn.execute(
                """
                UPDATE work_leases
                SET expires_at = ?, ttl_seconds = ?
                WHERE resource_id = ? AND owner_agent = ?
                """,
                (new_exp_iso, ttl_seconds, resource_id, owner_agent)
            )
            updated = WorkLeaseRecord(
                resource_id=rec.resource_id,
                owner_agent=rec.owner_agent,
                acquired_at=rec.acquired_at,
                expires_at=new_exp_iso,
                ttl_seconds=ttl_seconds,
                scope=rec.scope,
                metadata_json=rec.metadata_json,
            )
            return True, updated, "Lease renewed successfully"

    def list_leases(self, active_only: bool = True) -> List[WorkLeaseRecord]:
        conn = self.db.get_connection()
        try:
            rows = conn.execute("SELECT * FROM work_leases ORDER BY acquired_at DESC").fetchall()
            leases = [WorkLeaseRecord(**dict(r)) for r in rows]
            if active_only:
                leases = [lease for lease in leases if not lease.is_expired()]
            return leases
        finally:
            conn.close()

    def reap_expired_leases(self) -> int:
        now_dt = datetime.now(timezone.utc)
        with self.db.transaction() as conn:
            rows = conn.execute("SELECT resource_id, expires_at FROM work_leases").fetchall()
            expired_ids = []
            for row in rows:
                try:
                    exp_dt = parse_utc_iso(row["expires_at"])
                    if now_dt > exp_dt:
                        expired_ids.append(row["resource_id"])
                except (ValueError, TypeError) as exc:
                    logger.warning("Invalid expires_at on lease %s during reap: %s", row["resource_id"], exc)
                    expired_ids.append(row["resource_id"])

            if not expired_ids:
                return 0
            deleted = 0
            for batch in _batched(expired_ids):
                placeholders = ",".join("?" for _ in batch)
                cursor = conn.execute(
                    f"DELETE FROM work_leases WHERE resource_id IN ({placeholders})",
                    batch,
                )
                deleted += cursor.rowcount
            return deleted

    # ==========================================
    # 4. Priority Event Queue & Real-Time Broadcast
    # ==========================================

    def publish_event(
        self,
        topic: str,
        payload: Dict[str, Any],
        priority: EventPriority = EventPriority.NORMAL,
        event_id: Optional[str] = None,
        max_retries: int = 3,
    ) -> EventRecord:
        eid = event_id or f"evt_{uuid.uuid4().hex[:12]}"
        now_iso = get_current_utc_iso()
        max_retries = max(1, int(max_retries))
        payload_json = json.dumps(payload)
        payload_bytes = len(payload_json.encode("utf-8"))
        if payload_bytes > MAX_EVENT_BYTES:
            raise ValueError(
                f"Event payload size ({payload_bytes} bytes) exceeds MAX_EVENT_BYTES ({MAX_EVENT_BYTES})."
            )

        # 1. Persist to WAL DB
        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO bus_events
                (event_id, topic, priority, payload_json, status, max_retries, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (eid, topic, priority.value, payload_json, EventStatus.PENDING.value, max_retries, now_iso)
            )

        event_rec = EventRecord(
            event_id=eid,
            topic=topic,
            priority=priority,
            payload_json=payload_json,
            status=EventStatus.PENDING,
            max_retries=max_retries,
            created_at=now_iso
        )

        # 2. Fast-path UDS socket broadcast (sub-0.1ms) if daemon is running
        publish_uds_sync(event_rec.model_dump(), socket_path=self.socket_path)

        return event_rec

    def poll_events(
        self,
        topic: Optional[str] = None,
        priority: Optional[EventPriority] = None,
        status: EventStatus = EventStatus.PENDING,
        limit: int = 50
    ) -> List[EventRecord]:
        query = "SELECT * FROM bus_events WHERE status = ?"
        params: List[Any] = [status.value]

        if topic:
            if "*" in topic:
                query += " AND topic LIKE ? ESCAPE '\\'"
                params.append(_topic_to_like_pattern(topic))
            else:
                query += " AND topic = ?"
                params.append(topic)

        if priority:
            query += " AND priority = ?"
            params.append(priority.value)

        query += """
            ORDER BY CASE priority
                WHEN 'CRITICAL' THEN 1
                WHEN 'HIGH' THEN 2
                WHEN 'NORMAL' THEN 3
                WHEN 'LOW' THEN 4
                ELSE 5
            END ASC, created_at ASC LIMIT ?
        """
        params.append(limit)

        conn = self.db.get_connection()
        try:
            rows = conn.execute(query, params).fetchall()
            return [EventRecord(**dict(r)) for r in rows]
        finally:
            conn.close()

    def claim_event(self, event_id: str, agent_name: str) -> bool:
        now_iso = get_current_utc_iso()
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE bus_events 
                SET status = 'CLAIMED', claimed_by = ?, claimed_at = ? 
                WHERE event_id = ? AND status = 'PENDING'
                """,
                (agent_name, now_iso, event_id)
            )
            return cursor.rowcount > 0

    def resolve_event(self, event_id: str) -> bool:
        now_iso = get_current_utc_iso()
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE bus_events 
                SET status = 'RESOLVED', resolved_at = ? 
                WHERE event_id = ? AND status IN ('PENDING', 'CLAIMED')
                """,
                (now_iso, event_id)
            )
            return cursor.rowcount > 0

    def claim_next_event(
        self,
        agent_name: str,
        topic: Optional[str] = None
    ) -> Optional[EventRecord]:
        """Atomically select and claim the highest-priority pending event."""
        query = "SELECT * FROM bus_events WHERE status = 'PENDING'"
        params: List[Any] = []
        if topic:
            if "*" in topic:
                query += " AND topic LIKE ? ESCAPE '\\'"
                params.append(_topic_to_like_pattern(topic))
            else:
                query += " AND topic = ?"
                params.append(topic)

        query += """
            ORDER BY CASE priority
                WHEN 'CRITICAL' THEN 1
                WHEN 'HIGH' THEN 2
                WHEN 'NORMAL' THEN 3
                WHEN 'LOW' THEN 4
                ELSE 5
            END ASC, created_at ASC LIMIT 1
        """

        now_iso = get_current_utc_iso()
        with self.db.transaction() as conn:
            row = conn.execute(query, params).fetchone()
            if not row:
                return None

            cursor = conn.execute(
                """
                UPDATE bus_events
                SET status = 'CLAIMED', claimed_by = ?, claimed_at = ?
                WHERE event_id = ? AND status = 'PENDING'
                """,
                (agent_name, now_iso, row["event_id"])
            )
            if cursor.rowcount == 0:
                return None

            data = dict(row)
            data["status"] = EventStatus.CLAIMED
            data["claimed_by"] = agent_name
            data["claimed_at"] = now_iso
            return EventRecord(**data)

    def nack_event(self, event_id: str, agent_name: Optional[str] = None) -> bool:
        """Release a claimed event back to PENDING, or DEAD_LETTER if max_retries exceeded."""
        with self.db.transaction() as conn:
            row = conn.execute(
                "SELECT status, claimed_by, nack_count, max_retries FROM bus_events WHERE event_id = ?",
                (event_id,),
            ).fetchone()
            if not row or row["status"] != EventStatus.CLAIMED.value:
                return False
            if agent_name is not None and row["claimed_by"] != agent_name:
                return False

            new_nack = (row["nack_count"] or 0) + 1
            max_retries = row["max_retries"] if row["max_retries"] is not None else 3
            if new_nack >= max_retries:
                conn.execute(
                    """
                    UPDATE bus_events
                    SET status = 'DEAD_LETTER', claimed_by = NULL, claimed_at = NULL, nack_count = ?
                    WHERE event_id = ? AND status = 'CLAIMED'
                    """,
                    (new_nack, event_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE bus_events
                    SET status = 'PENDING', claimed_by = NULL, claimed_at = NULL, nack_count = ?
                    WHERE event_id = ? AND status = 'CLAIMED'
                    """,
                    (new_nack, event_id),
                )
            return True

    def reap_stale_claimed_events(self, claim_timeout_seconds: int = 300) -> int:
        """Recover CLAIMED events stuck beyond claim_timeout_seconds back to PENDING or DEAD_LETTER."""
        claim_timeout_seconds = max(0, int(claim_timeout_seconds))
        cutoff_dt = datetime.now(timezone.utc) - timedelta(seconds=claim_timeout_seconds)

        with self.db.transaction() as conn:
            rows = conn.execute(
                "SELECT event_id, claimed_at, created_at, nack_count, max_retries FROM bus_events WHERE status = 'CLAIMED'"
            ).fetchall()
            requeue_ids: List[Tuple[int, str]] = []
            dead_letter_ids: List[Tuple[int, str]] = []

            for row in rows:
                ts_str = row["claimed_at"] or row["created_at"]
                is_stale = False
                try:
                    ts_dt = parse_utc_iso(ts_str)
                    if ts_dt <= cutoff_dt:
                        is_stale = True
                except (ValueError, TypeError) as exc:
                    logger.warning("Invalid claimed_at/created_at on event %s: %s", row["event_id"], exc)
                    is_stale = True

                if not is_stale:
                    continue

                new_nack = (row["nack_count"] or 0) + 1
                max_retries = row["max_retries"] if row["max_retries"] is not None else 3
                if new_nack >= max_retries:
                    dead_letter_ids.append((new_nack, row["event_id"]))
                else:
                    requeue_ids.append((new_nack, row["event_id"]))

            recovered = 0
            if requeue_ids:
                conn.executemany(
                    "UPDATE bus_events SET status = 'PENDING', claimed_by = NULL, claimed_at = NULL, nack_count = ? WHERE event_id = ? AND status = 'CLAIMED'",
                    requeue_ids,
                )
                recovered += len(requeue_ids)
            if dead_letter_ids:
                conn.executemany(
                    "UPDATE bus_events SET status = 'DEAD_LETTER', claimed_by = NULL, claimed_at = NULL, nack_count = ? WHERE event_id = ? AND status = 'CLAIMED'",
                    dead_letter_ids,
                )
                recovered += len(dead_letter_ids)
            return recovered

    def expire_old_events(
        self,
        ttl_seconds: int = 3600,
        claim_timeout_seconds: Optional[int] = None,
    ) -> int:
        """Mark PENDING events older than ttl_seconds as EXPIRED, and optionally recover stale CLAIMED events."""
        ttl_seconds = max(0, int(ttl_seconds))
        cutoff_dt = datetime.now(timezone.utc) - timedelta(seconds=ttl_seconds)

        updated = 0
        with self.db.transaction() as conn:
            rows = conn.execute(
                "SELECT event_id, created_at FROM bus_events WHERE status = 'PENDING'"
            ).fetchall()
            expired_ids = []
            for row in rows:
                try:
                    created_dt = parse_utc_iso(row["created_at"])
                    if created_dt <= cutoff_dt:
                        expired_ids.append(row["event_id"])
                except (ValueError, TypeError) as exc:
                    logger.warning("Invalid created_at on event %s during expire: %s", row["event_id"], exc)
                    expired_ids.append(row["event_id"])

            for batch in _batched(expired_ids):
                placeholders = ",".join("?" for _ in batch)
                cursor = conn.execute(
                    f"UPDATE bus_events SET status = 'EXPIRED' WHERE event_id IN ({placeholders})",
                    batch,
                )
                updated += cursor.rowcount

        if claim_timeout_seconds is not None:
            updated += self.reap_stale_claimed_events(claim_timeout_seconds=claim_timeout_seconds)

        return updated

    def purge_resolved_events(self, older_than_seconds: int = 86400) -> int:
        """Delete RESOLVED and EXPIRED events older than older_than_seconds."""
        older_than_seconds = max(0, int(older_than_seconds))
        cutoff_dt = datetime.now(timezone.utc) - timedelta(seconds=older_than_seconds)

        with self.db.transaction() as conn:
            rows = conn.execute(
                "SELECT event_id, resolved_at, created_at FROM bus_events WHERE status IN ('RESOLVED', 'EXPIRED')"
            ).fetchall()
            purge_ids = []
            for row in rows:
                ts_str = row["resolved_at"] or row["created_at"]
                try:
                    ts_dt = parse_utc_iso(ts_str)
                    if ts_dt <= cutoff_dt:
                        purge_ids.append(row["event_id"])
                except (ValueError, TypeError) as exc:
                    logger.warning("Invalid timestamp on event %s during purge: %s", row["event_id"], exc)
                    purge_ids.append(row["event_id"])

            if not purge_ids:
                return 0
            deleted = 0
            for batch in _batched(purge_ids):
                placeholders = ",".join("?" for _ in batch)
                cursor = conn.execute(
                    f"DELETE FROM bus_events WHERE event_id IN ({placeholders})",
                    batch,
                )
                deleted += cursor.rowcount
            return deleted

    # ==========================================
    # 5. Agent Heartbeats & Telemetry
    # ==========================================

    def record_heartbeat(
        self,
        agent_name: str,
        status: AgentStatus = AgentStatus.ACTIVE,
        current_task: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AgentHeartbeatRecord:
        now_iso = get_current_utc_iso()
        meta_json = json.dumps(metadata or {})

        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO agent_heartbeats (agent_name, status, current_task, last_seen, metadata_json)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(agent_name) DO UPDATE SET
                    status = excluded.status,
                    current_task = excluded.current_task,
                    last_seen = excluded.last_seen,
                    metadata_json = excluded.metadata_json
                """,
                (agent_name, status.value, current_task, now_iso, meta_json)
            )

        return AgentHeartbeatRecord(
            agent_name=agent_name,
            status=status,
            current_task=current_task,
            last_seen=now_iso,
            metadata_json=meta_json
        )

    def list_agents(self, active_only: bool = False) -> List[AgentHeartbeatRecord]:
        conn = self.db.get_connection()
        try:
            rows = conn.execute("SELECT * FROM agent_heartbeats ORDER BY last_seen DESC").fetchall()
            records = [AgentHeartbeatRecord(**dict(r)) for r in rows]
            if active_only:
                records = [r for r in records if not r.is_stale(STALE_HEARTBEAT_THRESHOLD_SECONDS)]
            return records
        finally:
            conn.close()

    def reap_stale_agents(self, threshold_seconds: int = STALE_HEARTBEAT_THRESHOLD_SECONDS) -> int:
        now_dt = datetime.now(timezone.utc)
        cutoff_iso = (now_dt - timedelta(seconds=threshold_seconds)).isoformat()
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE agent_heartbeats 
                SET status = 'STALE' 
                WHERE last_seen < ? AND status = 'ACTIVE'
                """,
                (cutoff_iso,)
            )
            return cursor.rowcount

    # ==========================================
    # 6. Diagnostics & Status
    # ==========================================

    def doctor(self) -> Dict[str, Any]:
        db_exists = self.db_path.exists()
        db_writable = False
        if db_exists:
            conn = None
            try:
                conn = self.db.get_connection()
                conn.execute("SELECT 1")
                db_writable = True
            except Exception as exc:
                logger.warning("UniBus DB health check failed for %s: %s", self.db_path, exc)
                db_writable = False
            finally:
                if conn is not None:
                    conn.close()

        uds_alive = is_uds_server_alive(self.socket_path)
        active_leases = len(self.list_leases(active_only=True))
        stale_reaped = self.reap_expired_leases()
        stale_claimed_reaped = self.reap_stale_claimed_events()
        constraints_count = len(self.list_constraints())
        decisions_count = len(self.list_decisions())
        pending_events = len(self.poll_events(limit=100))

        return {
            "status": "HEALTHY" if (db_exists and db_writable) else "DEGRADED",
            "db_path": str(self.db_path),
            "db_exists": db_exists,
            "db_writable": db_writable,
            "socket_path": str(self.socket_path),
            "socket_daemon_active": uds_alive,
            "constraints_count": constraints_count,
            "decisions_count": decisions_count,
            "active_leases": active_leases,
            "expired_leases_reaped": stale_reaped,
            "stale_claimed_events_reaped": stale_claimed_reaped,
            "pending_events_count": pending_events,
        }

    def status(self) -> Dict[str, Any]:
        return {
            "constraints": len(self.list_constraints()),
            "decisions": len(self.list_decisions()),
            "active_leases": len(self.list_leases(active_only=True)),
            "pending_events": len(self.poll_events(limit=500)),
            "active_agents": len(self.list_agents(active_only=True)),
            "blackboard_entries": len(self.read_blackboard(active_only=True)),
            "socket_active": is_uds_server_alive(self.socket_path),
        }

    # ==========================================
    # 7. Live Mesh Blackboard & Loop-Bounded Envelopes (UMP-01)
    # ==========================================

    def publish_mesh_envelope(
        self,
        envelope: MeshEnvelope,
        priority: EventPriority = EventPriority.NORMAL,
    ) -> Dict[str, Any]:
        """Publish a loop-bounded, deduplicated MeshEnvelope onto UniBus."""
        if not envelope.can_propagate():
            logger.warning(
                "Mesh loop guard dropped %s from %s (hop %s > max %s, trace=%s)",
                envelope.topic,
                envelope.source_pillar,
                envelope.hop_count,
                envelope.max_hops,
                envelope.trace_id,
            )
            return {
                "accepted": False,
                "reason": "LOOP_GUARD_DROPPED",
                "trace_id": envelope.trace_id,
                "hop_count": envelope.hop_count,
            }

        now_iso = get_current_utc_iso()
        with self.db.transaction() as conn:
            existing = conn.execute(
                "SELECT idempotency_key FROM mesh_dedup WHERE idempotency_key = ?",
                (envelope.idempotency_key,),
            ).fetchone()
            if existing is not None:
                return {
                    "accepted": False,
                    "reason": "DUPLICATE_IDEMPOTENCY_KEY",
                    "idempotency_key": envelope.idempotency_key,
                    "trace_id": envelope.trace_id,
                }
            conn.execute(
                """
                INSERT INTO mesh_dedup (idempotency_key, trace_id, topic, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (envelope.idempotency_key, envelope.trace_id, envelope.topic, now_iso),
            )

        evt = self.publish_event(
            topic=envelope.topic,
            payload=envelope.model_dump(),
            priority=priority,
        )
        return {
            "accepted": True,
            "reason": "PUBLISHED",
            "event_id": evt.event_id,
            "trace_id": envelope.trace_id,
            "hop_count": envelope.hop_count,
        }

    def upsert_blackboard(
        self,
        *,
        mission_id: str,
        pillar: str,
        status: str,
        intent_why: str,
        hypothesis: str = "",
        affected_paths: Optional[List[str]] = None,
        blocking_reason: Optional[str] = None,
        trace_id: Optional[str] = None,
        ttl_seconds: int = 300,
    ) -> BlackboardEntry:
        """Upsert a pillar's live working context & intent on the shared blackboard."""
        entry_id = f"{mission_id}:{pillar}"
        now_dt = datetime.now(timezone.utc)
        now_iso = now_dt.isoformat()
        exp_iso = (now_dt + timedelta(seconds=max(1, int(ttl_seconds)))).isoformat()
        paths_json = json.dumps(affected_paths or [])

        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO mesh_blackboard (
                    entry_id, mission_id, pillar, status, intent_why, hypothesis,
                    affected_paths_json, blocking_reason, trace_id, ttl_seconds,
                    expires_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(entry_id) DO UPDATE SET
                    status = excluded.status,
                    intent_why = excluded.intent_why,
                    hypothesis = excluded.hypothesis,
                    affected_paths_json = excluded.affected_paths_json,
                    blocking_reason = excluded.blocking_reason,
                    trace_id = excluded.trace_id,
                    ttl_seconds = excluded.ttl_seconds,
                    expires_at = excluded.expires_at,
                    updated_at = excluded.updated_at
                """,
                (
                    entry_id,
                    mission_id,
                    pillar,
                    status,
                    intent_why,
                    hypothesis,
                    paths_json,
                    blocking_reason,
                    trace_id,
                    int(ttl_seconds),
                    exp_iso,
                    now_iso,
                ),
            )

        return BlackboardEntry(
            entry_id=entry_id,
            mission_id=mission_id,
            pillar=pillar,
            status=status,
            intent_why=intent_why,
            hypothesis=hypothesis,
            affected_paths_json=paths_json,
            blocking_reason=blocking_reason,
            trace_id=trace_id,
            ttl_seconds=int(ttl_seconds),
            expires_at=exp_iso,
            updated_at=now_iso,
        )

    def read_blackboard(
        self,
        *,
        mission_id: Optional[str] = None,
        pillar: Optional[str] = None,
        active_only: bool = True,
    ) -> List[BlackboardEntry]:
        """Read live working context across pillars from the shared blackboard."""
        clauses: List[str] = []
        params: List[Any] = []
        if mission_id is not None:
            clauses.append("mission_id = ?")
            params.append(mission_id)
        if pillar is not None:
            clauses.append("pillar = ?")
            params.append(pillar)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        conn = self.db.get_connection()
        try:
            rows = conn.execute(
                f"SELECT * FROM mesh_blackboard {where_sql} ORDER BY updated_at DESC",
                tuple(params),
            ).fetchall()
            entries = [BlackboardEntry(**dict(r)) for r in rows]
            if active_only:
                entries = [e for e in entries if not e.is_expired()]
            return entries
        finally:
            conn.close()

    def reap_expired_blackboard(self) -> int:
        """Delete expired entries from mesh_blackboard."""
        with self.db.transaction() as conn:
            rows = conn.execute("SELECT entry_id, expires_at FROM mesh_blackboard").fetchall()
            expired_ids = []
            for row in rows:
                try:
                    if datetime.now(timezone.utc) > parse_utc_iso(row["expires_at"]):
                        expired_ids.append(row["entry_id"])
                except (ValueError, TypeError) as exc:
                    logger.warning("Invalid expires_at on blackboard entry %s: %s", row["entry_id"], exc)
                    expired_ids.append(row["entry_id"])
            if not expired_ids:
                return 0
            deleted = 0
            for batch in _batched(expired_ids):
                placeholders = ",".join("?" for _ in batch)
                cur = conn.execute(
                    f"DELETE FROM mesh_blackboard WHERE entry_id IN ({placeholders})",
                    batch,
                )
                deleted += cur.rowcount
            return deleted
