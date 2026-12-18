from dataclasses import dataclass

from app.domain.enums import AllegationType, Priority, RecommendedRoute
from app.schemas.evidence import RiskIndicatorHistoryOutput, TransactionDeviceEvidenceOutput
from app.schemas.intake import ComplaintIntakeOutput
from app.schemas.policy import PolicyRetrievalOutput
from app.schemas.result import RouteDecision


@dataclass(frozen=True)
class RouteEvidence:
    intake: ComplaintIntakeOutput
    transaction_device: TransactionDeviceEvidenceOutput
    risk_indicator_history: RiskIndicatorHistoryOutput
    policy_retrieval: PolicyRetrievalOutput
    evidence_ids: list[str]
    policy_evidence_id: str = "EV-POLICY-SEARCH"


def decide_route(evidence: RouteEvidence) -> RouteDecision:
    indicators = set(evidence.risk_indicator_history.observed_indicators)
    contradictions = set(evidence.risk_indicator_history.contradictions)
    missing = set(evidence.risk_indicator_history.missing_evidence)
    citations = [item.citation_id for item in evidence.policy_retrieval.citations]
    evidence_ids = _deduplicate(evidence.evidence_ids + [evidence.policy_evidence_id])

    def reason(text: str) -> str:
        return (
            f"{text} Evidence IDs: {', '.join(evidence_ids)}. "
            f"Policy citations: {', '.join(citations) if citations else 'none'}."
        )

    if evidence.transaction_device.transaction_details is None:
        return RouteDecision(
            route=RecommendedRoute.INSUFFICIENT_EVIDENCE_HOLD,
            priority=Priority.MEDIUM,
            reasons=[reason("Transaction evidence is missing or unavailable.")],
        )
    if "device_auth_evidence" in missing:
        return RouteDecision(
            route=RecommendedRoute.INSUFFICIENT_EVIDENCE_HOLD,
            priority=Priority.MEDIUM,
            reasons=[reason("Device/authentication evidence is missing or unavailable.")],
        )
    if evidence.policy_retrieval.abstained:
        return RouteDecision(
            route=RecommendedRoute.INSUFFICIENT_EVIDENCE_HOLD,
            priority=Priority.MEDIUM,
            reasons=[
                reason(
                    "Policy retrieval abstained because no passage met the relevance threshold."
                )
            ],
        )

    high_risk = {"location_mismatch", "unrecognized_device"}
    if (
        evidence.intake.allegation_category is AllegationType.UNAUTHORIZED
        and len(contradictions & high_risk) >= 2
    ):
        return RouteDecision(
            route=RecommendedRoute.ESCALATE_TO_FRAUD_INVESTIGATION,
            priority=Priority.HIGH,
            reasons=[
                reason(
                    "Unauthorized-payment allegation has multiple high-risk contradictions: "
                    + ", ".join(sorted(contradictions & high_risk))
                    + "."
                )
            ],
        )

    if (
        evidence.intake.allegation_category is AllegationType.SUSPICIOUS
        and ({"new_beneficiary", "authentication_pending", "digital_transfer"} & indicators)
    ):
        return RouteDecision(
            route=RecommendedRoute.REQUEST_CUSTOMER_VERIFICATION,
            priority=Priority.MEDIUM,
            reasons=[
                reason(
                    "Suspicious-transfer indicators require customer verification before further review."
                )
            ],
        )

    if evidence.intake.allegation_category is AllegationType.DUPLICATE:
        return RouteDecision(
            route=RecommendedRoute.STANDARD_DISPUTE_REVIEW,
            priority=Priority.MEDIUM,
            reasons=[
                reason(
                    "Duplicate-payment allegation has no high-risk security contradiction."
                )
            ],
        )

    if missing:
        return RouteDecision(
            route=RecommendedRoute.INSUFFICIENT_EVIDENCE_HOLD,
            priority=Priority.MEDIUM,
            reasons=[
                reason("Required evidence remains missing: " + ", ".join(sorted(missing)) + ".")
            ],
        )

    return RouteDecision(
        route=RecommendedRoute.STANDARD_DISPUTE_REVIEW,
        priority=Priority.LOW,
        reasons=[reason("No high-risk contradictions or missing required evidence were identified.")],
    )


def _deduplicate(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))
