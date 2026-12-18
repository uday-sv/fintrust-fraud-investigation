from app.domain.enums import Priority, RecommendedRoute, RuntimeName
from app.schemas.evidence import RiskIndicatorHistoryOutput, TransactionDeviceEvidenceOutput
from app.schemas.intake import ComplaintIntakeOutput
from app.schemas.policy import PolicyRetrievalOutput
from app.schemas.result import InvestigationResult, NormalizedCaseReport, ReportRecommendationOutput


def make_investigation_result(
    case_id: str,
    runtime: RuntimeName = RuntimeName.LANGGRAPH,
) -> InvestigationResult:
    return InvestigationResult(
        case_id=case_id,
        runtime=runtime,
        intake=ComplaintIntakeOutput(
            allegation_category="unauthorized",
            structured_facts={"fixture": True},
            summary="Synthetic unauthorized-payment allegation.",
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
            contradictions=["customer and transaction locations differ"],
            missing_evidence=["authentication_evidence"],
        ),
        policy_retrieval=PolicyRetrievalOutput(
            policy_passages=[],
            citations=[],
            abstained=False,
        ),
        report_recommendation=ReportRecommendationOutput(
            normalized_case_report=NormalizedCaseReport(
                summary="Pending analyst review.",
                facts={},
                reasons=["Synthetic test reason."],
                evidence_ids=["EV-TXN-1"],
                policy_citation_ids=["POL-CARD-DISPUTE:2.1:4:C1"],
            ),
            evidence_backed_review_priority=Priority.HIGH,
            recommended_route=RecommendedRoute.ESCALATE_TO_FRAUD_INVESTIGATION,
            human_review_flag=True,
        ),
    )
