import sqlite3

import pytest

from app.domain.enums import CaseStatus
from app.persistence.database import Database
from app.persistence.repositories import CaseRepository

ANALYST = {"X-API-Key": "demo-analyst-key"}
CUSTOMER = {"X-API-Key": "demo-customer-key"}
AUDITOR = {"X-API-Key": "demo-auditor-key"}
CASE_ID = "BFS-FRD-1001"


def move_to_pending(db_path, case_id=CASE_ID):
    repository = CaseRepository(Database(db_path))
    repository.update_status(case_id, CaseStatus.CASE_CREATED, CaseStatus.INVESTIGATING)
    repository.update_status(
        case_id, CaseStatus.INVESTIGATING, CaseStatus.PENDING_ANALYST_REVIEW
    )


def create_case(api_client, case_payload):
    response = api_client.post("/cases", json=case_payload, headers=ANALYST)
    assert response.status_code == 201


def valid_decision_body():
    return {
        "decision": "APPROVE",
        "rationale": "Evidence supports escalation and analyst approval for this route.",
        "final_route": "ESCALATE_TO_FRAUD_INVESTIGATION",
    }


def test_decision_requires_analyst_role(api_client, case_payload):
    create_case(api_client, case_payload)
    response = api_client.post(
        f"/cases/{CASE_ID}/decision", json=valid_decision_body(), headers=CUSTOMER
    )
    assert response.status_code == 403


def test_decision_rejects_body_supplied_analyst_identity(api_client, case_payload):
    create_case(api_client, case_payload)
    body = valid_decision_body()
    body["analyst_id"] = "spoofed-analyst"
    response = api_client.post(
        f"/cases/{CASE_ID}/decision", json=body, headers=ANALYST
    )
    assert response.status_code == 422


def test_decision_requires_pending_review_status(api_client, case_payload):
    create_case(api_client, case_payload)
    response = api_client.post(
        f"/cases/{CASE_ID}/decision", json=valid_decision_body(), headers=ANALYST
    )
    assert response.status_code == 409


def test_decision_records_analyst_from_key_and_is_immutable(
    api_client, case_payload, api_db_path
):
    create_case(api_client, case_payload)
    move_to_pending(api_db_path)

    response = api_client.post(
        f"/cases/{CASE_ID}/decision", json=valid_decision_body(), headers=ANALYST
    )
    assert response.status_code == 200
    data = response.json()
    assert data["analyst_identity"] == "demo-analyst"
    assert len(data["audit_event_ids"]) == 2

    case = api_client.get(f"/cases/{CASE_ID}", headers=ANALYST).json()
    assert case["status"] == "ANALYST_APPROVED"

    second = api_client.post(
        f"/cases/{CASE_ID}/decision", json=valid_decision_body(), headers=ANALYST
    )
    assert second.status_code == 409

    database = Database(api_db_path)
    with pytest.raises(sqlite3.IntegrityError):
        with database.transaction() as connection:
            connection.execute(
                "UPDATE decisions SET rationale = 'tampered rationale value' WHERE case_id = ?",
                (CASE_ID,),
            )
    with pytest.raises(sqlite3.IntegrityError):
        with database.transaction() as connection:
            connection.execute("DELETE FROM decisions WHERE case_id = ?", (CASE_ID,))

    audit = api_client.get(f"/cases/{CASE_ID}/audit", headers=AUDITOR)
    assert audit.status_code == 200
    actions = [event["action"] for event in audit.json()]
    assert "ANALYST_DECISION_RECORDED" in actions
    assert "CASE_STATUS_CHANGED" in actions
