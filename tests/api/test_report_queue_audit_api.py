from app.domain.enums import CaseStatus, RuntimeName
from app.persistence.database import Database
from app.persistence.repositories import CaseRepository, InvestigationResultRepository
from tests.helpers import make_investigation_result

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


def test_report_returns_404_until_result_exists(api_client, case_payload):
    create_case(api_client, case_payload)
    assert api_client.get(f"/cases/{CASE_ID}/report", headers=ANALYST).status_code == 404
    assert api_client.get(f"/cases/{CASE_ID}/report", headers=AUDITOR).status_code == 404
    assert api_client.get(f"/cases/{CASE_ID}/report", headers=CUSTOMER).status_code == 403


def test_report_and_review_queue_use_pending_result(
    api_client, case_payload, api_db_path
):
    create_case(api_client, case_payload)
    move_to_pending(api_db_path)
    InvestigationResultRepository(Database(api_db_path)).save_result(
        make_investigation_result(CASE_ID, RuntimeName.LANGGRAPH)
    )

    report = api_client.get(f"/cases/{CASE_ID}/report", headers=AUDITOR)
    assert report.status_code == 200
    assert report.json()["status"] == "PENDING_ANALYST_REVIEW"
    assert report.json()["final_decision_by"] == "HUMAN_ANALYST_REQUIRED"

    queue = api_client.get("/review-queue", headers=ANALYST)
    assert queue.status_code == 200
    assert queue.json()[0]["case_id"] == CASE_ID
    assert queue.json()[0]["recommended_route"] == "ESCALATE_TO_FRAUD_INVESTIGATION"

    assert api_client.get("/review-queue", headers=AUDITOR).status_code == 403


def test_audit_access_and_hash_verification(api_client, case_payload):
    create_case(api_client, case_payload)

    analyst_audit = api_client.get(f"/cases/{CASE_ID}/audit", headers=ANALYST)
    auditor_audit = api_client.get(f"/cases/{CASE_ID}/audit", headers=AUDITOR)
    customer_audit = api_client.get(f"/cases/{CASE_ID}/audit", headers=CUSTOMER)

    assert analyst_audit.status_code == 200
    assert auditor_audit.status_code == 200
    assert customer_audit.status_code == 403
    assert auditor_audit.json()[0]["action"] == "CASE_CREATED"

    verify = api_client.get("/audit/verify", headers=AUDITOR)
    assert verify.status_code == 200
    assert verify.json()["valid"] is True

    assert api_client.get("/audit/verify", headers=ANALYST).status_code == 403
    assert api_client.get("/audit/verify").status_code == 401
