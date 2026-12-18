import pytest

from app.domain.enums import CaseStatus, Priority, RecommendedRoute, RuntimeName
from app.domain.errors import CaseNotFoundError, DuplicateCaseError, InvalidStateTransitionError
from app.persistence.repositories import CaseRepository, InvestigationResultRepository
from app.schemas.evidence import RiskIndicatorHistoryOutput, TransactionDeviceEvidenceOutput
from app.schemas.intake import ComplaintIntakeOutput
from app.schemas.policy import PolicyRetrievalOutput
from app.schemas.result import InvestigationResult, NormalizedCaseReport, ReportRecommendationOutput


def test_case_repository_create_get_and_transition(database, sample_case_request):
    repository = CaseRepository(database)
    created = repository.create_case(sample_case_request)

    assert created.status is CaseStatus.CASE_CREATED
    assert repository.get_case(sample_case_request.case_id).customer_id == "CUST-1024"

    with pytest.raises(DuplicateCaseError):
        repository.create_case(sample_case_request)

    with pytest.raises(InvalidStateTransitionError):
        repository.update_status(
            sample_case_request.case_id,
            CaseStatus.CASE_CREATED,
            CaseStatus.ANALYST_APPROVED,
        )

    investigating = repository.update_status(
        sample_case_request.case_id,
        CaseStatus.CASE_CREATED,
        CaseStatus.INVESTIGATING,
    )
    assert investigating.status is CaseStatus.INVESTIGATING

    failed = repository.update_status(
        sample_case_request.case_id,
        CaseStatus.INVESTIGATING,
        CaseStatus.INVESTIGATION_FAILED,
    )
    assert failed.status is CaseStatus.INVESTIGATION_FAILED

    retried = repository.update_status(
        sample_case_request.case_id,
        CaseStatus.INVESTIGATION_FAILED,
        CaseStatus.INVESTIGATING,
    )
    assert retried.status is CaseStatus.INVESTIGATING

    with pytest.raises(CaseNotFoundError):
        repository.get_case("BFS-FRD-9999")


def test_investigation_result_repository_round_trip(database, sample_case_request):
    CaseRepository(database).create_case(sample_case_request)
    result = InvestigationResult(
        case_id=sample_case_request.case_id,
        runtime=RuntimeName.LANGGRAPH,
        intake=ComplaintIntakeOutput(
            allegation_category="unauthorized",
            structured_facts={},
            summary="ok",
            unknown_fields=[],
            input_validation_flags=[],
        ),
        transaction_device_evidence=TransactionDeviceEvidenceOutput(
            transaction_details=None,
            device_recognition=None,
            authentication_evidence_status="NOT_CONFIRMED",
            source_ids=["txn", "device"],
        ),
        risk_indicator_history=RiskIndicatorHistoryOutput(
            observed_indicators=[],
            disputed_history=[],
            contradictions=[],
            missing_evidence=["authentication_evidence"],
        ),
        policy_retrieval=PolicyRetrievalOutput(abstained=True, abstention_reason="none"),
        report_recommendation=ReportRecommendationOutput(
            normalized_case_report=NormalizedCaseReport(summary="ok"),
            evidence_backed_review_priority=Priority.HIGH,
            recommended_route=RecommendedRoute.ESCALATE_TO_FRAUD_INVESTIGATION,
            human_review_flag=True,
        ),
    )
    repository = InvestigationResultRepository(database)
    repository.save_result(result)
    loaded = repository.get_result(sample_case_request.case_id, "langgraph")
    assert loaded == result
