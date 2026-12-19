from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import AllegationType, CaseStatus, Priority, RecommendedRoute, RuntimeName
from app.schemas.common import (
    CaseId,
    ComplaintText,
    CurrencyCode,
    CustomerId,
    NonEmptyStr,
    TransactionId,
)


class HealthResponse(BaseModel):
    status: str
    version: str
    llm_mode: str


class CaseCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    case_id: CaseId
    customer_id: CustomerId
    transaction_id: TransactionId
    allegation_type: AllegationType
    complaint_text: ComplaintText
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    currency: CurrencyCode
    channel: NonEmptyStr = Field(max_length=100)
    merchant_or_beneficiary: NonEmptyStr = Field(max_length=200)
    transaction_timestamp: datetime
    transaction_status: NonEmptyStr = Field(max_length=50)
    customer_reported_location: NonEmptyStr = Field(max_length=100)
    transaction_associated_location: NonEmptyStr = Field(max_length=100)


class CaseRecord(CaseCreateRequest):
    status: CaseStatus = CaseStatus.CASE_CREATED
    created_at: datetime
    updated_at: datetime


class CaseSummaryResponse(BaseModel):
    case_id: CaseId
    customer_id: CustomerId
    transaction_id: TransactionId
    allegation_type: AllegationType
    status: CaseStatus
    created_at: datetime
    updated_at: datetime


class CaseDetailResponse(CaseSummaryResponse):
    complaint_text: ComplaintText
    amount: Decimal
    currency: CurrencyCode
    channel: str
    merchant_or_beneficiary: str
    transaction_timestamp: datetime
    transaction_status: str
    customer_reported_location: str
    transaction_associated_location: str


class CaseListItem(BaseModel):
    case_id: CaseId
    status: CaseStatus
    created_at: datetime
    review_priority: Priority | None = None
    recommended_route: RecommendedRoute | None = None


class InvestigateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    runtime: RuntimeName = RuntimeName.LANGGRAPH


class ReviewQueueItem(BaseModel):
    case_id: CaseId
    customer_id: CustomerId
    transaction_id: TransactionId
    allegation_type: AllegationType
    status: CaseStatus
    review_priority: Priority | None = None
    recommended_route: RecommendedRoute | None = None
    updated_at: datetime
