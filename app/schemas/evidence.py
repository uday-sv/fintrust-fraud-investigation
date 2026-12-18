from datetime import datetime
from decimal import Decimal
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import AuthEvidenceStatus, ToolStatus
from app.schemas.common import CurrencyCode, NonEmptyStr, TransactionId

DataT = TypeVar("DataT")


class ToolResponse(BaseModel, Generic[DataT]):
    status: ToolStatus
    source_id: NonEmptyStr
    evidence_id: NonEmptyStr
    data: DataT | None = None
    error_detail: str | None = None


class TransactionDetails(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    transaction_id: TransactionId
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    currency: CurrencyCode
    channel: NonEmptyStr
    merchant_or_beneficiary: NonEmptyStr
    timestamp: datetime
    status: NonEmptyStr
    associated_location: NonEmptyStr
    duplicate_group: list[TransactionId] = Field(default_factory=list)


class DeviceRecognition(BaseModel):
    device_id: NonEmptyStr
    recognized: bool | None
    ip_location: str | None = None
    login_method: str | None = None
    signals: list[str] = Field(default_factory=list)


class DeviceAuthEvidenceData(BaseModel):
    device_recognition: DeviceRecognition
    authentication_evidence_status: AuthEvidenceStatus
    event_timestamps: dict[str, datetime] = Field(default_factory=dict)


class PriorDispute(BaseModel):
    dispute_id: NonEmptyStr
    transaction_id: TransactionId
    allegation_type: NonEmptyStr
    resolution: NonEmptyStr
    opened_at: datetime
    closed_at: datetime | None = None


class VerifiedConfirmation(BaseModel):
    confirmation_id: NonEmptyStr
    transaction_id: TransactionId
    channel: NonEmptyStr
    confirmed_at: datetime
    note: str = Field(default="", max_length=500)


class CustomerHistoryData(BaseModel):
    prior_disputes: list[PriorDispute] = Field(default_factory=list)
    verified_confirmations: list[VerifiedConfirmation] = Field(default_factory=list)
    summary: dict[str, Any] = Field(default_factory=dict)


class TransactionDeviceEvidenceOutput(BaseModel):
    transaction_details: TransactionDetails | None
    device_recognition: DeviceRecognition | None
    authentication_evidence_status: AuthEvidenceStatus
    source_ids: list[str] = Field(default_factory=list)


class RiskIndicatorHistoryOutput(BaseModel):
    observed_indicators: list[str] = Field(default_factory=list)
    disputed_history: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
