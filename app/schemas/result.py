from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.domain.enums import (
    AnalystDecision,
    CaseStatus,
    Priority,
    RecommendedRoute,
    RuntimeName,
)
from app.schemas.common import CaseId, NonEmptyStr
from app.schemas.evidence import RiskIndicatorHistoryOutput, TransactionDeviceEvidenceOutput
from app.schemas.intake import ComplaintIntakeOutput
from app.schemas.policy import PolicyRetrievalOutput


class RouteDecision(BaseModel):
    route: RecommendedRoute
    priority: Priority
    reasons: list[str] = Field(default_factory=list)


class NormalizedCaseReport(BaseModel):
    summary: str = Field(min_length=1, max_length=4000)
    facts: dict[str, Any] = Field(default_factory=dict)
    reasons: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    policy_citation_ids: list[str] = Field(default_factory=list)
    narrative: str = Field(default="", max_length=4000)


class ReportRecommendationOutput(BaseModel):
    normalized_case_report: NormalizedCaseReport
    evidence_backed_review_priority: Priority
    recommended_route: RecommendedRoute
    human_review_flag: bool = True


class CaseEvidenceResponse(BaseModel):
    case_id: CaseId
    runtime: RuntimeName
    transaction_device_evidence: TransactionDeviceEvidenceOutput
    risk_indicator_history: RiskIndicatorHistoryOutput
    policy_retrieval: PolicyRetrievalOutput
    evidence_ids: list[str] = Field(default_factory=list)
    policy_citation_ids: list[str] = Field(default_factory=list)
    audit_event_ids: list[str] = Field(default_factory=list)
    trace_ids: list[str] = Field(default_factory=list)


class HumanReviewComplianceOutput(BaseModel):
    analyst_identity: NonEmptyStr
    approval_rejection_rationale: str = Field(min_length=20, max_length=2000)
    final_case_routing: RecommendedRoute
    timestamp: datetime
    audit_event_ids: list[str] = Field(default_factory=list)
    decision: AnalystDecision


class InvestigationResult(BaseModel):
    case_id: CaseId
    runtime: RuntimeName
    intake: ComplaintIntakeOutput
    transaction_device_evidence: TransactionDeviceEvidenceOutput
    risk_indicator_history: RiskIndicatorHistoryOutput
    policy_retrieval: PolicyRetrievalOutput
    report_recommendation: ReportRecommendationOutput
    status: Literal[CaseStatus.PENDING_ANALYST_REVIEW] = CaseStatus.PENDING_ANALYST_REVIEW
    final_decision_by: Literal["HUMAN_ANALYST_REQUIRED"] = "HUMAN_ANALYST_REQUIRED"
    audit_event_ids: list[str] = Field(default_factory=list)
    trace_ids: list[str] = Field(default_factory=list)
