from typing import Any

from app.domain.enums import ToolStatus
from app.domain.errors import PolicyRetrievalError
from app.rag.policy_store import PolicySearchService
from app.schemas.evidence import (
    CustomerHistoryData,
    DeviceAuthEvidenceData,
    ToolResponse,
    TransactionDetails,
)
from app.schemas.policy import PolicyRetrievalOutput
from app.tools.fixtures import FixtureStore
from app.tools.simulation import ToolOutageSimulator

TRANSACTION_SOURCE = "transaction-ledger"
DEVICE_SOURCE = "device-auth-service"
HISTORY_SOURCE = "customer-history-service"
POLICY_SOURCE = "policy-rag"


class EvidenceTools:
    def __init__(
        self,
        fixtures: FixtureStore,
        policy_service: PolicySearchService | None = None,
        outage_simulator: ToolOutageSimulator | None = None,
    ):
        self.fixtures = fixtures
        self.policy_service = policy_service
        self.outages = outage_simulator or ToolOutageSimulator()

    def get_transaction(self, transaction_id: str) -> ToolResponse[TransactionDetails]:
        evidence_id = f"EV-TXN-{transaction_id.removeprefix('TXN-')}"
        if self.outages.is_unavailable("get_transaction"):
            return _unavailable(TRANSACTION_SOURCE, evidence_id, "transaction service unavailable")
        record = self.fixtures.load("transactions").get(transaction_id)
        if record is None:
            return ToolResponse(
                status=ToolStatus.NOT_FOUND,
                source_id=TRANSACTION_SOURCE,
                evidence_id=evidence_id,
                error_detail="transaction not found",
            )
        return ToolResponse(
            status=ToolStatus.OK,
            source_id=TRANSACTION_SOURCE,
            evidence_id=evidence_id,
            data=TransactionDetails.model_validate(record),
        )

    def get_device_auth_evidence(
        self, transaction_id: str
    ) -> ToolResponse[DeviceAuthEvidenceData]:
        evidence_id = f"EV-DEVICE-{transaction_id.removeprefix('TXN-')}"
        if self.outages.is_unavailable("get_device_auth_evidence"):
            return _unavailable(DEVICE_SOURCE, evidence_id, "device/auth service unavailable")
        record = self.fixtures.load("devices").get(transaction_id)
        if record is None:
            return ToolResponse(
                status=ToolStatus.NOT_FOUND,
                source_id=DEVICE_SOURCE,
                evidence_id=evidence_id,
                error_detail="device/auth evidence not found",
            )
        if record.get("service_status") == ToolStatus.UNAVAILABLE.value:
            return _unavailable(DEVICE_SOURCE, evidence_id, "device/auth service unavailable")
        payload = dict(record)
        payload["event_timestamps"] = {
            key: value
            for key, value in payload.get("event_timestamps", {}).items()
            if value is not None
        }
        return ToolResponse(
            status=ToolStatus.OK,
            source_id=DEVICE_SOURCE,
            evidence_id=evidence_id,
            data=DeviceAuthEvidenceData.model_validate(payload),
        )

    def get_customer_history(
        self, customer_id: str
    ) -> ToolResponse[CustomerHistoryData]:
        evidence_id = f"EV-HIST-{customer_id.removeprefix('CUST-')}"
        if self.outages.is_unavailable("get_customer_history"):
            return _unavailable(HISTORY_SOURCE, evidence_id, "customer history service unavailable")
        record = self.fixtures.load("history").get(customer_id)
        if record is None:
            return ToolResponse(
                status=ToolStatus.NOT_FOUND,
                source_id=HISTORY_SOURCE,
                evidence_id=evidence_id,
                error_detail="customer history not found",
            )
        return ToolResponse(
            status=ToolStatus.OK,
            source_id=HISTORY_SOURCE,
            evidence_id=evidence_id,
            data=CustomerHistoryData.model_validate(record),
        )

    def search_policy(
        self, query: str, top_k: int = 3
    ) -> ToolResponse[PolicyRetrievalOutput]:
        evidence_id = "EV-POLICY-SEARCH"
        if self.outages.is_unavailable("search_policy") or self.policy_service is None:
            return _unavailable(POLICY_SOURCE, evidence_id, "policy retrieval service unavailable")
        try:
            result = self.policy_service.search(query, top_k=top_k)
        except PolicyRetrievalError:
            return _unavailable(POLICY_SOURCE, evidence_id, "policy retrieval service unavailable")
        status = ToolStatus.NOT_FOUND if result.abstained else ToolStatus.OK
        return ToolResponse(
            status=status,
            source_id=POLICY_SOURCE,
            evidence_id=evidence_id,
            data=result,
            error_detail=result.abstention_reason if result.abstained else None,
        )


def _unavailable(source_id: str, evidence_id: str, detail: str) -> ToolResponse[Any]:
    return ToolResponse(
        status=ToolStatus.UNAVAILABLE,
        source_id=source_id,
        evidence_id=evidence_id,
        error_detail=detail,
    )
