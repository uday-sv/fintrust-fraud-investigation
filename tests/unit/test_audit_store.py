from datetime import datetime, timezone
import sqlite3

import pytest

from app.persistence.audit import AuditStore
from app.persistence.repositories import CaseRepository


def test_audit_events_hash_chain_and_immutability(database):
    store = AuditStore(database)
    first = store.append_event(
        "BFS-FRD-1001",
        actor="system",
        action="CASE_CREATED",
        payload={"case_id": "BFS-FRD-1001"},
    )
    second = store.append_event(
        "BFS-FRD-1001",
        actor="runtime",
        action="INVESTIGATION_PENDING_REVIEW",
        payload={"route": "INSUFFICIENT_EVIDENCE_HOLD"},
    )

    assert first.sequence == 1
    assert second.prev_hash == first.event_hash
    verification = store.verify()
    assert verification.valid is True
    assert verification.events_checked == 2

    with pytest.raises(sqlite3.IntegrityError):
        with database.transaction() as connection:
            connection.execute(
                "UPDATE audit_events SET actor = 'tampered' WHERE event_id = ?",
                (first.event_id,),
            )

    with pytest.raises(sqlite3.IntegrityError):
        with database.transaction() as connection:
            connection.execute(
                "DELETE FROM audit_events WHERE event_id = ?",
                (first.event_id,),
            )

    assert store.verify().valid is True


def test_audit_events_can_be_scoped_by_case(database):
    store = AuditStore(database)
    store.append_event("BFS-FRD-1001", "system", "CASE_CREATED", {})
    store.append_event("BFS-FRD-1002", "system", "CASE_CREATED", {})

    events = store.list_events("BFS-FRD-1002")
    assert len(events) == 1
    assert events[0].case_id == "BFS-FRD-1002"


def test_decisions_are_immutable(database, sample_case_request):
    CaseRepository(database).create_case(sample_case_request)
    timestamp = datetime.now(timezone.utc).isoformat()
    with database.transaction() as connection:
        connection.execute(
            """
            INSERT INTO decisions (
                case_id, analyst_identity, decision, rationale, final_route, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                sample_case_request.case_id,
                "demo-analyst",
                "APPROVE",
                "Evidence reviewed and route approved by analyst.",
                "ESCALATE_TO_FRAUD_INVESTIGATION",
                timestamp,
            ),
        )

    with pytest.raises(sqlite3.IntegrityError):
        with database.transaction() as connection:
            connection.execute(
                "UPDATE decisions SET rationale = 'tampered rationale value' WHERE case_id = ?",
                (sample_case_request.case_id,),
            )

    with pytest.raises(sqlite3.IntegrityError):
        with database.transaction() as connection:
            connection.execute(
                "DELETE FROM decisions WHERE case_id = ?",
                (sample_case_request.case_id,),
            )
