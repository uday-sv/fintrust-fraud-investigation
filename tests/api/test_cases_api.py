CUSTOMER = {"X-API-Key": "demo-customer-key"}
OTHER_CUSTOMER = {"X-API-Key": "other-customer-key"}
ANALYST = {"X-API-Key": "demo-analyst-key"}
AUDITOR = {"X-API-Key": "demo-auditor-key"}


def create_case(client, payload, headers=ANALYST):
    return client.post("/cases", json=payload, headers=headers)


def test_create_case_requires_authentication(api_client, case_payload):
    response = api_client.post("/cases", json=case_payload)
    assert response.status_code == 401


def test_customer_can_create_and_view_only_own_case(api_client, case_payload):
    created = create_case(api_client, case_payload, CUSTOMER)
    assert created.status_code == 201

    own = api_client.get("/cases/BFS-FRD-1001", headers=CUSTOMER)
    assert own.status_code == 200
    assert own.json()["customer_id"] == "CUST-1024"
    assert "complaint_text" not in own.json()

    analyst_view = api_client.get("/cases/BFS-FRD-1001", headers=ANALYST)
    assert analyst_view.status_code == 200
    assert "complaint_text" in analyst_view.json()


def test_customer_cannot_create_for_another_customer_id(api_client, case_payload):
    case_payload["customer_id"] = "CUST-9999"
    response = create_case(api_client, case_payload, CUSTOMER)
    assert response.status_code == 403


def test_other_customer_cannot_access_case(api_client, case_payload):
    assert create_case(api_client, case_payload).status_code == 201
    response = api_client.get("/cases/BFS-FRD-1001", headers=OTHER_CUSTOMER)
    assert response.status_code == 403


def test_case_validation_and_duplicate_conflict(api_client, case_payload):
    bad_payload = dict(case_payload)
    bad_payload["case_id"] = "BAD-ID"
    assert api_client.post("/cases", json=bad_payload, headers=ANALYST).status_code == 422

    bad_payload = dict(case_payload)
    bad_payload["amount"] = "0.00"
    assert api_client.post("/cases", json=bad_payload, headers=ANALYST).status_code == 422

    assert create_case(api_client, case_payload).status_code == 201
    assert create_case(api_client, case_payload).status_code == 409


def test_customer_case_list_contains_only_own_cases(api_client, case_payload):
    other_payload = dict(case_payload)
    other_payload.update(
        {
            "case_id": "BFS-FRD-2002",
            "customer_id": "CUST-9999",
            "transaction_id": "TXN-20002",
        }
    )
    assert create_case(api_client, case_payload, CUSTOMER).status_code == 201
    assert create_case(api_client, other_payload, OTHER_CUSTOMER).status_code == 201

    response = api_client.get("/cases", headers=CUSTOMER)
    assert response.status_code == 200
    body = response.json()
    assert [item["case_id"] for item in body] == ["BFS-FRD-1001"]
    assert body[0]["status"] == "CASE_CREATED"
    assert body[0]["created_at"]
    assert body[0]["review_priority"] is None
    assert body[0]["recommended_route"] is None


def test_staff_case_list_contains_all_cases(api_client, case_payload):
    other_payload = dict(case_payload)
    other_payload.update(
        {
            "case_id": "BFS-FRD-2002",
            "customer_id": "CUST-9999",
            "transaction_id": "TXN-20002",
        }
    )
    assert create_case(api_client, case_payload, CUSTOMER).status_code == 201
    assert create_case(api_client, other_payload, OTHER_CUSTOMER).status_code == 201
    investigated = api_client.post(
        "/cases/BFS-FRD-1001/investigate?runtime=langgraph", headers=ANALYST
    )
    assert investigated.status_code == 200

    analyst_response = api_client.get("/cases", headers=ANALYST)
    auditor_response = api_client.get("/cases", headers=AUDITOR)
    assert analyst_response.status_code == 200
    assert auditor_response.status_code == 200
    assert {item["case_id"] for item in analyst_response.json()} == {
        "BFS-FRD-1001",
        "BFS-FRD-2002",
    }
    assert {item["case_id"] for item in auditor_response.json()} == {
        "BFS-FRD-1001",
        "BFS-FRD-2002",
    }
    investigated_item = next(
        item for item in analyst_response.json() if item["case_id"] == "BFS-FRD-1001"
    )
    assert investigated_item["review_priority"] == "HIGH"
    assert investigated_item["recommended_route"] == "ESCALATE_TO_FRAUD_INVESTIGATION"


def test_missing_case_returns_404(api_client):
    response = api_client.get("/cases/BFS-FRD-9999", headers=ANALYST)
    assert response.status_code == 404


def test_openapi_documents_api_surface(api_client):
    response = api_client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    for path in (
        "/cases",
        "/cases/{case_id}",
        "/cases/{case_id}/investigate",
        "/cases/{case_id}/report",
        "/cases/{case_id}/evidence",
        "/review-queue",
        "/cases/{case_id}/decision",
        "/cases/{case_id}/audit",
        "/audit/verify",
    ):
        assert path in paths


def test_investigate_endpoint_requires_analyst_and_valid_runtime(api_client, case_payload):
    assert create_case(api_client, case_payload).status_code == 201

    customer_response = api_client.post(
        "/cases/BFS-FRD-1001/investigate?runtime=langgraph", headers=CUSTOMER
    )
    assert customer_response.status_code == 403

    invalid_runtime = api_client.post(
        "/cases/BFS-FRD-1001/investigate?runtime=unknown", headers=ANALYST
    )
    assert invalid_runtime.status_code == 422

    analyst_response = api_client.post(
        "/cases/BFS-FRD-1001/investigate?runtime=langgraph", headers=ANALYST
    )
    assert analyst_response.status_code == 200
    body = analyst_response.json()
    assert body["status"] == "PENDING_ANALYST_REVIEW"
    assert body["final_decision_by"] == "HUMAN_ANALYST_REQUIRED"
    assert body["report_recommendation"]["recommended_route"] == (
        "ESCALATE_TO_FRAUD_INVESTIGATION"
    )


def test_case_evidence_endpoint_returns_persisted_normalized_bundle(
    api_client, case_payload
):
    assert create_case(api_client, case_payload).status_code == 201
    missing = api_client.get("/cases/BFS-FRD-1001/evidence", headers=ANALYST)
    assert missing.status_code == 404
    forbidden = api_client.get("/cases/BFS-FRD-1001/evidence", headers=CUSTOMER)
    assert forbidden.status_code == 403

    investigated = api_client.post(
        "/cases/BFS-FRD-1001/investigate?runtime=langgraph", headers=ANALYST
    )
    assert investigated.status_code == 200
    response = api_client.get("/cases/BFS-FRD-1001/evidence", headers=AUDITOR)
    assert response.status_code == 200
    body = response.json()
    assert body["case_id"] == "BFS-FRD-1001"
    assert body["runtime"] == "langgraph"
    assert body["transaction_device_evidence"]["transaction_details"]["transaction_id"] == (
        "TXN-98765"
    )
    assert "authentication_evidence" in body["risk_indicator_history"]["missing_evidence"]
    assert body["policy_retrieval"]["citations"]
    assert "EV-TXN-98765" in body["evidence_ids"]
    assert len(body["audit_event_ids"]) == 2


def test_adk_runtime_uses_same_pending_review_interface(api_client, case_payload):
    assert create_case(api_client, case_payload).status_code == 201
    response = api_client.post(
        "/cases/BFS-FRD-1001/investigate?runtime=adk", headers=ANALYST
    )
    assert response.status_code == 200
    body = response.json()
    assert body["runtime"] == "adk"
    assert body["status"] == "PENDING_ANALYST_REVIEW"
    assert body["final_decision_by"] == "HUMAN_ANALYST_REQUIRED"
