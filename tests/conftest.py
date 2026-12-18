from datetime import date
import json
from pathlib import Path

import pytest

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.domain.enums import Priority, RecommendedRoute, RuntimeName
from app.main import create_app
from app.persistence.database import Database
from app.schemas.api import CaseCreateRequest
from app.schemas.evidence import RiskIndicatorHistoryOutput, TransactionDeviceEvidenceOutput
from app.schemas.intake import ComplaintIntakeOutput
from app.schemas.policy import PolicyRetrievalOutput
from app.schemas.result import InvestigationResult, NormalizedCaseReport, ReportRecommendationOutput


@pytest.fixture(autouse=True)
def test_environment(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "fake")
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("ANONYMIZED_TELEMETRY", "false")
    yield
    get_settings.cache_clear()


@pytest.fixture
def database(tmp_path):
    database = Database(tmp_path / "app.db")
    database.initialize()
    return database


@pytest.fixture
def fixture_root() -> Path:
    return Path("data/fixtures")


@pytest.fixture
def sample_case_request(fixture_root) -> CaseCreateRequest:
    payload = json.loads((fixture_root / "cases.json").read_text())
    return CaseCreateRequest.model_validate(payload["BFS-FRD-1001"]["case"])


@pytest.fixture
def fixed_today():
    return lambda: date(2026, 12, 18)


@pytest.fixture
def api_db_path(tmp_path) -> Path:
    return tmp_path / "api.db"


@pytest.fixture
def api_client(api_db_path, monkeypatch, tmp_path):
    monkeypatch.setenv("APP_DB_PATH", str(api_db_path))
    monkeypatch.setenv("LANGGRAPH_CHECKPOINT_DB_PATH", str(tmp_path / "langgraph.db"))
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    monkeypatch.setenv(
        "API_KEYS_JSON",
        json.dumps(
            {
                "demo-customer-key": {
                    "role": "customer",
                    "identity": "demo-customer",
                    "customer_id": "CUST-1024",
                },
                "other-customer-key": {
                    "role": "customer",
                    "identity": "other-customer",
                    "customer_id": "CUST-9999",
                },
                "demo-analyst-key": {
                    "role": "analyst",
                    "identity": "demo-analyst",
                },
                "demo-auditor-key": {
                    "role": "auditor",
                    "identity": "demo-auditor",
                },
            }
        ),
    )
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        yield client


@pytest.fixture
def case_payload(sample_case_request) -> dict:
    return sample_case_request.model_dump(mode="json")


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
