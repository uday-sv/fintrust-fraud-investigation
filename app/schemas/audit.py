from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.common import CaseId, NonEmptyStr


class AuditEvent(BaseModel):
    event_id: NonEmptyStr
    case_id: CaseId
    sequence: int = Field(ge=1)
    timestamp: datetime
    actor: NonEmptyStr
    action: NonEmptyStr
    payload: dict[str, Any] = Field(default_factory=dict)
    prev_hash: NonEmptyStr
    event_hash: NonEmptyStr


class AuditVerificationResult(BaseModel):
    valid: bool
    events_checked: int = Field(ge=0)
    broken_at_event_id: str | None = None
    message: str
