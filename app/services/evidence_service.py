from dataclasses import dataclass
from decimal import Decimal

from app.domain.enums import AuthEvidenceStatus, ToolStatus
from app.schemas.api import CaseCreateRequest, CaseRecord
from app.schemas.evidence import (
    CustomerHistoryData,
    DeviceAuthEvidenceData,
    RiskIndicatorHistoryOutput,
    ToolResponse,
    TransactionDetails,
    TransactionDeviceEvidenceOutput,
)
from app.tools.registry import ToolRegistry

HIGH_VALUE_THRESHOLD = Decimal("20000.00")


@dataclass(frozen=True)
class TransactionDeviceBundle:
    transaction_response: ToolResponse[TransactionDetails]
    device_response: ToolResponse[DeviceAuthEvidenceData]
    output: TransactionDeviceEvidenceOutput


@dataclass(frozen=True)
class EvidenceBundle:
    transaction_response: ToolResponse[TransactionDetails]
    device_response: ToolResponse[DeviceAuthEvidenceData]
    history_response: ToolResponse[CustomerHistoryData]
    transaction_device: TransactionDeviceEvidenceOutput
    risk_indicator_history: RiskIndicatorHistoryOutput

    @property
    def evidence_ids(self) -> list[str]:
        return [
            self.transaction_response.evidence_id,
            self.device_response.evidence_id,
            self.history_response.evidence_id,
        ]


class EvidenceService:
    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    def collect_transaction_device(
        self, case: CaseCreateRequest | CaseRecord
    ) -> TransactionDeviceBundle:
        transaction = self.registry.call(
            "get_transaction", transaction_id=case.transaction_id
        )
        device = self.registry.call(
            "get_device_auth_evidence", transaction_id=case.transaction_id
        )
        output = TransactionDeviceEvidenceOutput(
            transaction_details=transaction.data,
            device_recognition=device.data.device_recognition if device.data else None,
            authentication_evidence_status=(
                device.data.authentication_evidence_status
                if device.data
                else AuthEvidenceStatus.UNAVAILABLE
            ),
            source_ids=[transaction.source_id, device.source_id],
        )
        return TransactionDeviceBundle(
            transaction_response=transaction,
            device_response=device,
            output=output,
        )

    def collect_risk_history(
        self,
        case: CaseCreateRequest | CaseRecord,
        transaction: ToolResponse[TransactionDetails],
        device: ToolResponse[DeviceAuthEvidenceData],
    ) -> tuple[ToolResponse[CustomerHistoryData], RiskIndicatorHistoryOutput]:
        history = self.registry.call(
            "get_customer_history", customer_id=case.customer_id
        )
        return history, self._build_risk_history(case, transaction, device, history)

    def collect(
        self, case: CaseCreateRequest | CaseRecord
    ) -> EvidenceBundle:
        transaction_device = self.collect_transaction_device(case)
        history, risk = self.collect_risk_history(
            case,
            transaction_device.transaction_response,
            transaction_device.device_response,
        )
        return EvidenceBundle(
            transaction_response=transaction_device.transaction_response,
            device_response=transaction_device.device_response,
            history_response=history,
            transaction_device=transaction_device.output,
            risk_indicator_history=risk,
        )

    def _build_risk_history(
        self,
        case: CaseCreateRequest | CaseRecord,
        transaction: ToolResponse[TransactionDetails],
        device: ToolResponse[DeviceAuthEvidenceData],
        history: ToolResponse[CustomerHistoryData],
    ) -> RiskIndicatorHistoryOutput:
        indicators: list[str] = []
        disputed_history: list[str] = []
        contradictions: list[str] = []
        missing: list[str] = []

        transaction_data = transaction.data
        if transaction.status is not ToolStatus.OK or transaction_data is None:
            missing.append("transaction_details")
        else:
            if transaction_data.amount >= HIGH_VALUE_THRESHOLD:
                indicators.append("high_value_transaction")
            if len(transaction_data.duplicate_group) > 1:
                indicators.append("duplicate_payment_evidence")
            if transaction_data.channel == "digital_transfer":
                indicators.append("digital_transfer")
            if transaction_data.associated_location != case.customer_reported_location:
                indicators.append("location_mismatch")
                contradictions.append("location_mismatch")
        if case.transaction_associated_location != case.customer_reported_location:
            indicators.append("location_mismatch")
            contradictions.append("location_mismatch")

        device_data = device.data
        if device.status is not ToolStatus.OK or device_data is None:
            indicators.append("device_auth_unavailable")
            missing.extend(["device_auth_evidence", "authentication_evidence"])
        else:
            if device_data.device_recognition.recognized is False:
                indicators.append("unrecognized_device")
                contradictions.append("unrecognized_device")
            elif device_data.device_recognition.recognized is True:
                indicators.append("recognized_device")
            if "new_beneficiary" in device_data.device_recognition.signals:
                indicators.append("new_beneficiary")
            if device_data.device_recognition.ip_location and (
                device_data.device_recognition.ip_location
                != case.customer_reported_location
            ):
                indicators.append("device_ip_location_mismatch")
            if device_data.authentication_evidence_status is AuthEvidenceStatus.NOT_CONFIRMED:
                indicators.append("authentication_not_confirmed")
                missing.append("authentication_evidence")
            elif device_data.authentication_evidence_status is AuthEvidenceStatus.PENDING:
                indicators.append("authentication_pending")
                missing.append("authentication_evidence")
            elif device_data.authentication_evidence_status is AuthEvidenceStatus.UNAVAILABLE:
                indicators.append("authentication_unavailable")
                missing.append("authentication_evidence")

        history_data = history.data
        if history.status is not ToolStatus.OK or history_data is None:
            missing.append("customer_history")
        else:
            if history_data.prior_disputes:
                indicators.append("prior_dispute_history")
                disputed_history.extend(
                    f"{item.dispute_id}:{item.resolution}"
                    for item in history_data.prior_disputes
                )
            if history_data.verified_confirmations:
                indicators.append("verified_customer_confirmation")
                disputed_history.extend(
                    f"{item.confirmation_id}:verified_customer_confirmation"
                    for item in history_data.verified_confirmations
                )
            if history_data.summary.get("new_beneficiary"):
                indicators.append("new_beneficiary")

        return RiskIndicatorHistoryOutput(
            observed_indicators=_deduplicate(indicators),
            disputed_history=_deduplicate(disputed_history),
            contradictions=_deduplicate(contradictions),
            missing_evidence=_deduplicate(missing),
        )


def _deduplicate(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))
