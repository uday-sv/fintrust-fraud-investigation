import sqlite3

import pytest

from app.persistence.audit import AuditStore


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
