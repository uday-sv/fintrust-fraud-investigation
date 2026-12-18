from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import sqlite3
from typing import Any
from uuid import uuid4

from app.persistence.database import Database
from app.schemas.audit import AuditEvent, AuditVerificationResult


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _event_hash(payload: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()


class AuditStore:
    def __init__(self, database: Database):
        self.database = database

    def append_event(
        self,
        case_id: str,
        actor: str,
        action: str,
        payload: dict[str, Any],
        timestamp: datetime | None = None,
    ) -> AuditEvent:
        with self.database.transaction() as connection:
            return self.append_event_in_transaction(
                connection, case_id, actor, action, payload, timestamp
            )

    def append_event_in_transaction(
        self,
        connection: sqlite3.Connection,
        case_id: str,
        actor: str,
        action: str,
        payload: dict[str, Any],
        timestamp: datetime | None = None,
    ) -> AuditEvent:
        timestamp = timestamp or datetime.now(timezone.utc)
        row = connection.execute(
            "SELECT sequence, event_hash FROM audit_events ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        sequence = 1 if row is None else int(row["sequence"]) + 1
        prev_hash = "GENESIS" if row is None else row["event_hash"]
        event_id = str(uuid4())
        event_core = {
            "event_id": event_id,
            "case_id": case_id,
            "sequence": sequence,
            "timestamp": timestamp.isoformat(),
            "actor": actor,
            "action": action,
            "payload": payload,
            "prev_hash": prev_hash,
        }
        event_hash = _event_hash(event_core)
        connection.execute(
            """
            INSERT INTO audit_events (
                event_id, case_id, sequence, timestamp, actor, action,
                payload_json, prev_hash, event_hash
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_id,
                case_id,
                sequence,
                timestamp.isoformat(),
                actor,
                action,
                _canonical_json(payload),
                prev_hash,
                event_hash,
            ),
        )
        return AuditEvent(
            event_id=event_id,
            case_id=case_id,
            sequence=sequence,
            timestamp=timestamp,
            actor=actor,
            action=action,
            payload=payload,
            prev_hash=prev_hash,
            event_hash=event_hash,
        )

    def list_events(self, case_id: str | None = None) -> list[AuditEvent]:
        query = "SELECT * FROM audit_events"
        params: tuple[str, ...] = ()
        if case_id is not None:
            query += " WHERE case_id = ?"
            params = (case_id,)
        query += " ORDER BY sequence ASC"
        with closing(self.database.connect()) as connection:
            rows = connection.execute(query, params).fetchall()
        return [self._row_to_event(row) for row in rows]

    def verify(self) -> AuditVerificationResult:
        events = self.list_events()
        previous_hash = "GENESIS"
        expected_sequence = 1
        for event in events:
            event_core = {
                "event_id": event.event_id,
                "case_id": event.case_id,
                "sequence": event.sequence,
                "timestamp": event.timestamp.isoformat(),
                "actor": event.actor,
                "action": event.action,
                "payload": event.payload,
                "prev_hash": event.prev_hash,
            }
            if event.sequence != expected_sequence:
                return AuditVerificationResult(
                    valid=False,
                    events_checked=expected_sequence - 1,
                    broken_at_event_id=event.event_id,
                    message="audit sequence is not contiguous",
                )
            if event.prev_hash != previous_hash or event.event_hash != _event_hash(event_core):
                return AuditVerificationResult(
                    valid=False,
                    events_checked=expected_sequence - 1,
                    broken_at_event_id=event.event_id,
                    message="audit hash chain verification failed",
                )
            previous_hash = event.event_hash
            expected_sequence += 1
        return AuditVerificationResult(
            valid=True,
            events_checked=len(events),
            message="audit hash chain verified",
        )

    def _row_to_event(self, row) -> AuditEvent:
        return AuditEvent(
            event_id=row["event_id"],
            case_id=row["case_id"],
            sequence=row["sequence"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
            actor=row["actor"],
            action=row["action"],
            payload=json.loads(row["payload_json"]),
            prev_hash=row["prev_hash"],
            event_hash=row["event_hash"],
        )
