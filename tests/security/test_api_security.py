ANALYST = {"X-API-Key": "demo-analyst-key"}
CUSTOMER = {"X-API-Key": "demo-customer-key"}
BAD_KEY = {"X-API-Key": "not-a-real-key"}


def test_api_rejects_unknown_key_without_details(api_client, case_payload):
    response = api_client.post("/cases", json=case_payload, headers=BAD_KEY)
    assert response.status_code == 401
    assert "not-a-real-key" not in response.text


def test_analyst_only_gate_cannot_be_bypassed_by_role_or_body(api_client, case_payload):
    api_client.post("/cases", json=case_payload, headers=ANALYST)
    body = {
        "decision": "APPROVE",
        "rationale": "Attempting to bypass analyst-only controls.",
        "final_route": "STANDARD_DISPUTE_REVIEW",
        "analyst_id": "spoofed",
    }
    response = api_client.post(
        "/cases/BFS-FRD-1001/decision", json=body, headers=CUSTOMER
    )
    assert response.status_code == 403

    spoofed = api_client.post(
        "/cases/BFS-FRD-1001/decision", json=body, headers=ANALYST
    )
    assert spoofed.status_code == 422


def test_customer_isolation_is_enforced_on_case_reads(api_client, case_payload):
    api_client.post("/cases", json=case_payload, headers=ANALYST)
    other_customer_payload = dict(case_payload)
    other_customer_payload["case_id"] = "BFS-FRD-9999"
    other_customer_payload["customer_id"] = "CUST-9999"
    api_client.post(
        "/cases", json=other_customer_payload, headers={"X-API-Key": "other-customer-key"}
    )

    response = api_client.get("/cases/BFS-FRD-9999", headers=CUSTOMER)
    assert response.status_code == 403
