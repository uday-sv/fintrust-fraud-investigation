from typing import Any

from fastmcp import FastMCP

from app.core.config import Settings, get_settings
from app.rag.embeddings import DeterministicEmbeddingProvider, SentenceTransformerEmbedder
from app.rag.policy_store import PolicySearchService
from app.tools.evidence_tools import EvidenceTools
from app.tools.fixtures import FixtureStore

READ_ONLY_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}


def build_evidence_tools(settings: Settings | None = None) -> EvidenceTools:
    settings = settings or get_settings()
    embedder = (
        DeterministicEmbeddingProvider()
        if settings.llm_mode == "fake"
        else SentenceTransformerEmbedder(settings.embedding_model)
    )
    policy = PolicySearchService(
        settings.policy_path,
        settings.chroma_path,
        embedder=embedder,
        max_distance=settings.policy_rag_max_distance,
    )
    return EvidenceTools(FixtureStore(settings.fixture_path), policy_service=policy)


def create_mcp_server(
    tools: EvidenceTools | None = None,
) -> FastMCP:
    tools = tools or build_evidence_tools()
    server = FastMCP(
        name="fintrust-fraud-evidence",
        instructions=(
            "Read-only synthetic banking evidence tools. These tools cannot "
            "issue refunds, freeze accounts, or make fraud verdicts."
        ),
        mask_error_details=True,
    )

    @server.tool(name="get_transaction", annotations=READ_ONLY_ANNOTATIONS)
    def get_transaction(transaction_id: str) -> dict[str, Any]:
        return tools.get_transaction(transaction_id).model_dump(mode="json")

    @server.tool(name="get_device_auth_evidence", annotations=READ_ONLY_ANNOTATIONS)
    def get_device_auth_evidence(transaction_id: str) -> dict[str, Any]:
        return tools.get_device_auth_evidence(transaction_id).model_dump(mode="json")

    @server.tool(name="get_customer_history", annotations=READ_ONLY_ANNOTATIONS)
    def get_customer_history(customer_id: str) -> dict[str, Any]:
        return tools.get_customer_history(customer_id).model_dump(mode="json")

    @server.tool(name="search_policy", annotations=READ_ONLY_ANNOTATIONS)
    def search_policy(query: str, top_k: int = 3) -> dict[str, Any]:
        return tools.search_policy(query, top_k=top_k).model_dump(mode="json")

    return server


def main() -> None:
    create_mcp_server().run()


if __name__ == "__main__":
    main()
