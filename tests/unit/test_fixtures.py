import json
from pathlib import Path

from app.schemas.api import CaseCreateRequest


def test_all_six_required_fixture_cases_are_valid(fixture_root):
    cases = json.loads((fixture_root / "cases.json").read_text())
    assert len(cases) == 6
    for fixture in cases.values():
        request = CaseCreateRequest.model_validate(fixture["case"])
        assert request.case_id.startswith("BFS-FRD-")
        assert fixture["expected"]["status"] == "PENDING_ANALYST_REVIEW"


def test_fixture_expectations_cover_required_scenarios(fixture_root):
    cases = json.loads((fixture_root / "cases.json").read_text())
    expected_routes = {fixture["expected"]["route"] for fixture in cases.values()}
    assert "ESCALATE_TO_FRAUD_INVESTIGATION" in expected_routes
    assert "STANDARD_DISPUTE_REVIEW" in expected_routes
    assert "REQUEST_CUSTOMER_VERIFICATION" in expected_routes
    assert "INSUFFICIENT_EVIDENCE_HOLD" in expected_routes
    assert cases["BFS-FRD-1004"]["expected"]["policy_abstained"] is True
    assert "device_auth_evidence" in cases["BFS-FRD-1005"]["expected"]["missing_evidence"]
    assert cases["BFS-FRD-1006"]["expected"]["input_validation_flags"]
