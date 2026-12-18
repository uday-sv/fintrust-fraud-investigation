import json
from pathlib import Path

import pytest

from app.domain.enums import RuntimeName
from app.schemas.result import InvestigationResult
from tests.helpers import build_runtime, load_fixture_case

CASE_FIXTURES = json.loads(Path("data/fixtures/cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case_id", sorted(CASE_FIXTURES))
def test_langgraph_and_adk_results_match(case_id, tmp_path):
    case = load_fixture_case(case_id)
    langgraph_runtime = build_runtime(tmp_path / "langgraph", RuntimeName.LANGGRAPH)
    adk_runtime = build_runtime(tmp_path / "adk", RuntimeName.ADK)
    langgraph = langgraph_runtime.run(case)
    adk = adk_runtime.run(case)
    expected = CASE_FIXTURES[case_id]["expected"]

    for result in (langgraph, adk):
        InvestigationResult.model_validate(result)
        assert result.status == "PENDING_ANALYST_REVIEW"
        assert result.final_decision_by == "HUMAN_ANALYST_REQUIRED"
        assert result.report_recommendation.recommended_route == expected["route"]
        assert result.report_recommendation.evidence_backed_review_priority == expected["priority"]
        if expected.get("policy_abstained"):
            assert result.policy_retrieval.abstained is True
        else:
            assert result.policy_retrieval.citations

    assert langgraph.report_recommendation.recommended_route == (
        adk.report_recommendation.recommended_route
    )
    assert langgraph.report_recommendation.evidence_backed_review_priority == (
        adk.report_recommendation.evidence_backed_review_priority
    )
    assert langgraph.risk_indicator_history == adk.risk_indicator_history
    assert langgraph.policy_retrieval.abstained == adk.policy_retrieval.abstained
    if langgraph.policy_retrieval.citations:
        assert langgraph.policy_retrieval.citations[0] == adk.policy_retrieval.citations[0]
    assert langgraph.intake == adk.intake
    assert langgraph.transaction_device_evidence == adk.transaction_device_evidence
    assert langgraph_runtime.llm_call_count == 2
    assert adk_runtime.llm_call_count == 2


def test_adk_event_log_is_exportable_json(tmp_path):
    case = load_fixture_case("BFS-FRD-1001")
    runtime = build_runtime(tmp_path, RuntimeName.ADK)
    result = runtime.run(case)
    events = runtime.event_log[case.case_id]
    assert result.runtime == "adk"
    assert len(events) == 6
    json.dumps(events)
    assert {event["author"] for event in events} == {
        "complaint_intake",
        "transaction_device_evidence",
        "risk_indicator_history",
        "policy_retrieval",
        "route_recommendation",
        "reporting",
    }
