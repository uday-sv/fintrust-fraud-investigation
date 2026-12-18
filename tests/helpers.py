import json
from pathlib import Path

from app.domain.enums import Priority, RecommendedRoute, RuntimeName
from app.llm.fake import FakeLLM
from app.rag.embeddings import DeterministicEmbeddingProvider
from app.rag.policy_store import PolicySearchService
from app.schemas.api import CaseCreateRequest
from app.schemas.evidence import RiskIndicatorHistoryOutput, TransactionDeviceEvidenceOutput
from app.schemas.intake import ComplaintIntakeOutput
from app.schemas.policy import PolicyRetrievalOutput
from app.schemas.result import InvestigationResult, NormalizedCaseReport, ReportRecommendationOutput
from app.services.evidence_service import EvidenceService
from app.services.intake_service import IntakeService
from app.services.investigation_pipeline import InvestigationPipeline
from app.services.report_service import ReportService
from app.core.config import Settings
from app.persistence.database import Database
from app.runtime.factory import InvestigationRuntimeFactory
from app.tools.evidence_tools import EvidenceTools
from app.tools.fixtures import FixtureStore
from app.tools.registry import ToolRegistry


KeywordEmbedder = DeterministicEmbeddingProvider


def load_fixture_case(case_id: str) -> CaseCreateRequest:
    fixtures = json.loads(Path("data/fixtures/cases.json").read_text(encoding="utf-8"))
    return CaseCreateRequest.model_validate(fixtures[case_id]["case"])


def build_pipeline(tmp_path: Path) -> InvestigationPipeline:
    fixture_dir = Path("data/fixtures")
    fixtures = FixtureStore(fixture_dir)
    policy = PolicySearchService(
        Path("data/policies"),
        tmp_path / "chroma",
        embedder=KeywordEmbedder(),
        max_distance=0.75,
        collection_name=f"test-policies-{tmp_path.name}",
    )
    tools = EvidenceTools(fixtures, policy_service=policy)
    registry = ToolRegistry(tools)
    llm = FakeLLM()
    return InvestigationPipeline(
        intake=IntakeService(llm),
        evidence=EvidenceService(registry),
        report=ReportService(llm),
        registry=registry,
        fixture_dir=fixture_dir,
    )


def build_runtime(tmp_path: Path, runtime: RuntimeName):
    settings = Settings(
        _env_file=None,
        llm_mode="fake",
        app_db_path=tmp_path / "app.db",
        langgraph_checkpoint_db_path=tmp_path / "langgraph.db",
        chroma_path=tmp_path / "chroma",
    )
    database = Database(settings.app_db_path)
    database.initialize()
    return InvestigationRuntimeFactory(settings, database).create(runtime)


def build_langgraph_runtime(tmp_path: Path):
    return build_runtime(tmp_path, RuntimeName.LANGGRAPH)


def build_adk_runtime(tmp_path: Path):
    return build_runtime(tmp_path, RuntimeName.ADK)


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
