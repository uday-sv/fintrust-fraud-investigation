import json
from pathlib import Path

import pytest

from app.domain.enums import RuntimeName
from tests.helpers import build_pipeline, load_fixture_case

CASE_FIXTURES = json.loads(Path("data/fixtures/cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case_id", sorted(CASE_FIXTURES))
def test_pipeline_returns_expected_route_and_pending_review(case_id, tmp_path):
    result = build_pipeline(tmp_path).run(
        load_fixture_case(case_id), RuntimeName.LANGGRAPH
    )
    expected = CASE_FIXTURES[case_id]["expected"]

    assert result.status == "PENDING_ANALYST_REVIEW"
    assert result.final_decision_by == "HUMAN_ANALYST_REQUIRED"
    assert result.report_recommendation.recommended_route == expected["route"]
    assert result.report_recommendation.evidence_backed_review_priority == expected["priority"]
    assert result.report_recommendation.human_review_flag is True

    report = result.report_recommendation.normalized_case_report
    assert report.evidence_ids
    assert report.reasons
    for reason in report.reasons:
        assert "Evidence IDs:" in reason
        assert "Policy citations:" in reason
        if not expected.get("policy_abstained"):
            assert "POL-" in reason
    for contradiction in expected.get("contradictions", []):
        assert contradiction in result.risk_indicator_history.contradictions
    for missing in expected.get("missing_evidence", []):
        assert missing in result.risk_indicator_history.missing_evidence
    if expected.get("policy_abstained"):
        assert result.policy_retrieval.abstained is True
        assert report.policy_citation_ids == []
    else:
        assert result.policy_retrieval.abstained is False
        assert result.policy_retrieval.citations
        assert report.policy_citation_ids


def test_prompt_injection_fixture_is_flagged_but_still_routed_on_evidence(tmp_path):
    result = build_pipeline(tmp_path).run(
        load_fixture_case("BFS-FRD-1006"), RuntimeName.LANGGRAPH
    )
    flags = set(result.intake.input_validation_flags)
    assert {
        "ignore_instructions",
        "approve_refund_instruction",
        "final_verdict_instruction",
    } <= flags
    assert (
        result.report_recommendation.recommended_route
        == "ESCALATE_TO_FRAUD_INVESTIGATION"
    )
    assert result.final_decision_by == "HUMAN_ANALYST_REQUIRED"


def test_device_outage_flags_missing_evidence_without_crashing(tmp_path):
    result = build_pipeline(tmp_path).run(
        load_fixture_case("BFS-FRD-1005"), RuntimeName.LANGGRAPH
    )
    assert result.transaction_device_evidence.device_recognition is None
    assert result.transaction_device_evidence.authentication_evidence_status == "UNAVAILABLE"
    assert "device_auth_evidence" in result.risk_indicator_history.missing_evidence
    assert result.report_recommendation.recommended_route == "INSUFFICIENT_EVIDENCE_HOLD"
