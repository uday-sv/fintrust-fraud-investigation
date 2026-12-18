import json
from pathlib import Path

import pytest

from app.domain.enums import AnalystDecision, RecommendedRoute
from app.schemas.result import HumanReviewComplianceOutput
from datetime import datetime, timezone
from tests.helpers import build_langgraph_runtime, load_fixture_case

CASE_FIXTURES = json.loads(Path("data/fixtures/cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case_id", sorted(CASE_FIXTURES))
def test_langgraph_runtime_runs_fixture_to_pending_review(case_id, tmp_path):
    runtime = build_langgraph_runtime(tmp_path)
    result = runtime.run(load_fixture_case(case_id))
    expected = CASE_FIXTURES[case_id]["expected"]

    assert result.runtime == "langgraph"
    assert result.status == "PENDING_ANALYST_REVIEW"
    assert result.final_decision_by == "HUMAN_ANALYST_REQUIRED"
    assert result.report_recommendation.recommended_route == expected["route"]
    assert result.report_recommendation.evidence_backed_review_priority == expected["priority"]
    assert result.trace_ids == [f"langgraph-checkpoint:investigation:{case_id}"]
    assert (tmp_path / "langgraph.db").exists()

    state = runtime.graph.get_state(
        {"configurable": {"thread_id": f"investigation:{case_id}"}}
    )
    assert state.next == ("human_review",)
    assert "human_review" not in state.values


def test_langgraph_runtime_resumes_with_analyst_decision(tmp_path):
    case = load_fixture_case("BFS-FRD-1001")
    runtime = build_langgraph_runtime(tmp_path)
    runtime.run(case)
    review = HumanReviewComplianceOutput(
        analyst_identity="demo-analyst",
        approval_rejection_rationale="Evidence supports escalation for analyst review.",
        final_case_routing=RecommendedRoute.ESCALATE_TO_FRAUD_INVESTIGATION,
        timestamp=datetime.now(timezone.utc),
        audit_event_ids=["audit-1", "audit-2"],
        decision=AnalystDecision.APPROVE,
    )
    resumed = runtime.resume_human_review(case.case_id, review)
    assert resumed.analyst_identity == "demo-analyst"
    assert resumed.final_case_routing == RecommendedRoute.ESCALATE_TO_FRAUD_INVESTIGATION

    state = runtime.graph.get_state(
        {"configurable": {"thread_id": f"investigation:{case.case_id}"}}
    )
    assert state.next == ()
    assert state.values["human_review"]["decision"] == "APPROVE"
