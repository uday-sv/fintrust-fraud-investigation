from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import AnalystDecision, RecommendedRoute
from app.schemas.common import CaseId, NonEmptyStr


class AnalystDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: AnalystDecision
    rationale: str = Field(min_length=20, max_length=2000)
    final_route: RecommendedRoute


class AnalystDecisionRecord(BaseModel):
    case_id: CaseId
    analyst_identity: NonEmptyStr
    decision: AnalystDecision
    rationale: str = Field(min_length=20, max_length=2000)
    final_route: RecommendedRoute
    timestamp: datetime
    audit_event_ids: list[str] = Field(default_factory=list)
