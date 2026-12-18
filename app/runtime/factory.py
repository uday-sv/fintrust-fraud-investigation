import os

from app.core.config import Settings
from app.domain.enums import RuntimeName
from app.domain.errors import RuntimeNotImplementedError
from app.llm.adk_fake import FakeAdkLlm
from app.llm.adk_gemini import GeminiAdkLlm
from app.llm.factory import get_llm_client
from app.persistence.database import Database
from app.rag.embeddings import (
    DeterministicEmbeddingProvider,
    EmbeddingProvider,
    SentenceTransformerEmbedder,
)
from app.rag.policy_store import PolicySearchService
from app.runtime.adk_runtime import AdkRuntime
from app.runtime.base import InvestigationRuntime
from app.runtime.langgraph_runtime import LangGraphRuntime
from app.services.evidence_service import EvidenceService
from app.services.intake_service import IntakeService
from app.services.report_service import ReportService
from app.tools.evidence_tools import EvidenceTools
from app.tools.fixtures import FixtureStore
from app.tools.registry import ToolRegistry


class InvestigationRuntimeFactory:
    def __init__(
        self,
        settings: Settings,
        database: Database,
        embedder: EmbeddingProvider | None = None,
    ):
        self.settings = settings
        self.database = database
        self.embedder = embedder

    def create(self, runtime: RuntimeName) -> InvestigationRuntime:
        self._configure_integrations()
        llm = get_llm_client(self.settings, self.database)
        embedder = self.embedder or self._default_embedder()
        policy = PolicySearchService(
            self.settings.policy_path,
            self.settings.chroma_path,
            embedder=embedder,
            max_distance=self.settings.policy_rag_max_distance,
        )
        fixtures = FixtureStore(self.settings.fixture_path)
        tools = EvidenceTools(fixtures, policy_service=policy)
        registry = ToolRegistry(tools)
        intake = IntakeService(llm)
        evidence = EvidenceService(registry)
        report = ReportService(llm)
        if runtime is RuntimeName.LANGGRAPH:
            return LangGraphRuntime(
                intake=intake,
                evidence=evidence,
                report=report,
                registry=registry,
                fixture_dir=self.settings.fixture_path,
                checkpoint_db_path=self.settings.langgraph_checkpoint_db_path,
            )
        if runtime is RuntimeName.ADK:
            model = (
                FakeAdkLlm(model="fake-adk")
                if self.settings.llm_mode == "fake"
                else GeminiAdkLlm(model=self.settings.gemini_model, llm=llm)
            )
            return AdkRuntime(
                model=model,
                evidence_service=evidence,
                report_service=report,
                evidence_tools=tools,
                fixture_dir=self.settings.fixture_path,
            )
        raise RuntimeNotImplementedError(
            f"runtime {runtime.value} is implemented in a later phase"
        )

    def _configure_integrations(self) -> None:
        if self.settings.google_api_key:
            os.environ["GOOGLE_API_KEY"] = self.settings.google_api_key
        if not self.settings.langsmith_tracing:
            return
        os.environ["LANGSMITH_TRACING"] = "true"
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGSMITH_PROJECT"] = self.settings.langsmith_project
        os.environ["LANGCHAIN_PROJECT"] = self.settings.langsmith_project
        if self.settings.langsmith_api_key:
            os.environ["LANGSMITH_API_KEY"] = self.settings.langsmith_api_key
            os.environ["LANGCHAIN_API_KEY"] = self.settings.langsmith_api_key

    def _default_embedder(self) -> EmbeddingProvider:
        if self.settings.llm_mode == "fake":
            return DeterministicEmbeddingProvider()
        return SentenceTransformerEmbedder(self.settings.embedding_model)
