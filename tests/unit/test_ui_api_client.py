import json

import httpx

from ui.api_client import FinTrustApiClient


def test_client_sends_api_key_and_case_payload():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"] = request.method
        seen["path"] = request.url.path
        seen["key"] = request.headers.get("x-api-key")
        seen["body"] = json.loads(request.content)
        return httpx.Response(201, json={"case_id": "BFS-FRD-2001"})

    client = FinTrustApiClient(
        "http://api.test", "demo-key", transport=httpx.MockTransport(handler)
    )
    result = client.create_case({"case_id": "BFS-FRD-2001"})
    client.close()

    assert result.ok is True
    assert result.status_code == 201
    assert seen == {
        "method": "POST",
        "path": "/cases",
        "key": "demo-key",
        "body": {"case_id": "BFS-FRD-2001"},
    }


def test_client_sends_runtime_query_parameter_and_long_timeout():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["runtime"] = request.url.params.get("runtime")
        seen["timeout"] = request.extensions["timeout"]["read"]
        return httpx.Response(200, json={"status": "PENDING_ANALYST_REVIEW"})

    client = FinTrustApiClient(
        "http://api.test", "demo-key", transport=httpx.MockTransport(handler)
    )
    result = client.investigate("BFS-FRD-1001", "adk")
    client.close()

    assert result.ok is True
    assert seen == {
        "path": "/cases/BFS-FRD-1001/investigate",
        "runtime": "adk",
        "timeout": 120.0,
    }


def test_client_requests_case_evidence_endpoint():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/cases/BFS-FRD-1001/evidence"
        return httpx.Response(200, json={"case_id": "BFS-FRD-1001"})

    client = FinTrustApiClient(
        "http://api.test", "demo-key", transport=httpx.MockTransport(handler)
    )
    result = client.case_evidence("BFS-FRD-1001")
    client.close()

    assert result.ok is True
    assert result.body["case_id"] == "BFS-FRD-1001"


def test_client_decision_payload_does_not_include_identity():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"analyst_identity": "demo-analyst"})

    payload = {
        "decision": "APPROVE",
        "final_route": "STANDARD_DISPUTE_REVIEW",
        "rationale": "Evidence supports the selected review route.",
    }
    client = FinTrustApiClient(
        "http://api.test", "demo-key", transport=httpx.MockTransport(handler)
    )
    result = client.decide("BFS-FRD-1001", payload)
    client.close()

    assert result.ok is True
    assert seen["path"] == "/cases/BFS-FRD-1001/decision"
    assert seen["body"] == payload
    assert "analyst_id" not in seen["body"]
    assert "analyst_identity" not in seen["body"]


def test_client_returns_generic_unavailable_result():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline", request=request)

    client = FinTrustApiClient(
        "http://api.test", "demo-key", transport=httpx.MockTransport(handler)
    )
    result = client.health()
    client.close()

    assert result.ok is False
    assert result.status_code == 503
    assert result.body == {"detail": "API is unavailable"}


def test_non_investigate_requests_keep_default_timeout():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["timeout"] = request.extensions["timeout"]["read"]
        return httpx.Response(200, json=[])

    client = FinTrustApiClient(
        "http://api.test", "demo-key", transport=httpx.MockTransport(handler)
    )
    result = client.list_cases()
    client.close()

    assert result.ok is True
    assert seen["timeout"] == 15.0


def test_investigate_timeout_returns_distinct_result():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    client = FinTrustApiClient(
        "http://api.test", "demo-key", transport=httpx.MockTransport(handler)
    )
    result = client.investigate("BFS-FRD-1001", "langgraph")
    client.close()

    assert result.ok is False
    assert result.status_code == 504
    assert result.body == {"detail": "Request timed out"}
