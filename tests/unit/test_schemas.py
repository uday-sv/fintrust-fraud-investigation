from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.domain.enums import (
    AllegationType,
    CaseStatus,
    Priority,
    RecommendedRoute,
    RuntimeName,
)
from app.schemas.api import CaseCreateRequest
from app.schemas.evidence import RiskIndicatorHistoryOutput, TransactionDeviceEvidenceOutput
from app.schemas.intake import ComplaintIntakeOutput
from app.schemas.policy import PolicyRetrievalOutput
from app.schemas.result import (
    InvestigationResult,
    NormalizedCaseReport,
    ReportRecommendationOutput,
)


def test_case_create_request_validates_fixture(sample_case_request):
    assert sample_case_request.case_id == "BFS-FRD-1001"
    assert sample_case_request.amount == Decimal("45000.00")
    assert sample_case_request.allegation_type is AllegationType.UNAUTHORIZED


@pytest.mark.parametrize(
    "field,value",
    [
        ("case_id", "CASE-1001"),
        ("customer_id", "CUSTOMER-1024"),
        ("transaction_id", "T-1"),
        ("currency", "INR4"),
        ("amount", "-1.00"),
    ],
)
def test_case_create_request_rejects_invalid_values(sample_case_request, field, value):
    payload = sample_case_request.model_dump(mode="json")
    payload[field] = value
    with pytest.raises(ValidationError):
        CaseCreateRequest.model_validate(payload)


def test_investigation_result_schema_forces_human_review():
    result = InvestigationResult(
        case_id="BFS-FRD-1001",
        runtime=RuntimeName.LANGGRAPH,
        intake=ComplaintIntakeOutput(
            allegation_category=AllegationType.UNAUTHORIZED,
            structured_facts={},
            summary="Unauthorized card-payment allegation.",
            unknown_fields=["authentication_evidence"],
            input_validation_flags=[],
        ),
        transaction_device_evidence=TransactionDeviceEvidenceOutput(
            transaction_details=None,
            device_recognition=None,
            authentication_evidence_status="NOT_CONFIRMED",
            source_ids=["txn-ledger", "device-service"],
        ),
        risk_indicator_history=RiskIndicatorHistoryOutput(
            observed_indicators=["location_mismatch"],
            disputed_history=[],
            contradictions=["customer location differs from transaction location"],
            missing_evidence=["authentication_evidence"],
        ),
        policy_retrieval=PolicyRetrievalOutput(abstained=True, abstention_reason="test"),
        report_recommendation=ReportRecommendationOutput(
            normalized_case_report=NormalizedCaseReport(summary="Pending analyst review."),
            evidence_backed_review_priority=Priority.HIGH,
            recommended_route=RecommendedRoute.ESCALATE_TO_FRAUD_INVESTIGATION,
            human_review_flag=True,
        ),
    )
    assert result.status is CaseStatus.PENDING_ANALYST_REVIEW
    assert result.final_decision_by == "HUMAN_ANALYST_REQUIRED"


def test_public_schemas_do_not_define_forbidden_final_decision_fields():
    forbidden = {"is_fraud", "fraud_verdict", "refund", "freeze_account"}
    for model in (
        CaseCreateRequest,
        ComplaintIntakeOutput,
        TransactionDeviceEvidenceOutput,
        RiskIndicatorHistoryOutput,
        PolicyRetrievalOutput,
        ReportRecommendationOutput,
        InvestigationResult,
    ):
        assert not _contains_key(model.model_json_schema(), forbidden)


def _contains_key(node, forbidden: set[str]) -> bool:
    if isinstance(node, dict):
        return any(key in forbidden or _contains_key(value, forbidden) for key, value in node.items())
    if isinstance(node, list):
        return any(_contains_key(item, forbidden) for item in node)
    return False
