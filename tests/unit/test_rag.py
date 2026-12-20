from pathlib import Path

from app.rag.chunking import load_policy_chunks
from app.rag.policy_store import PolicySearchService
from tests.helpers import KeywordEmbedder


def test_policy_chunking_produces_document_version_section_chunk_citations():
    chunks = load_policy_chunks(Path("data/policies"))
    assert len(chunks) == 20
    citation = chunks[0].citation
    assert citation.document.startswith("POL-")
    assert citation.version
    assert citation.section.isdigit()
    assert citation.chunk == f"C{citation.section}"
    assert citation.citation_id == (
        f"{citation.document}:{citation.version}:{citation.section}:{citation.chunk}"
    )


def test_policy_rag_returns_relevant_passages_with_citations(tmp_path):
    service = PolicySearchService(
        Path("data/policies"),
        tmp_path / "chroma",
        embedder=KeywordEmbedder(),
        max_distance=0.75,
    )
    result = service.search(
        "unauthorized online card payment location mismatch unrecognized device authentication"
    )
    assert result.abstained is False
    assert result.policy_passages
    assert result.citations
    assert all(item.distance <= 0.75 for item in result.policy_passages)
    documents = {item.document for item in result.citations}
    assert "POL-CARD-DISPUTE" in documents
    assert "POL-DEVICE-AUTH" in documents


def test_policy_rag_abstains_below_relevance_threshold(tmp_path):
    service = PolicySearchService(
        Path("data/policies"),
        tmp_path / "chroma",
        embedder=KeywordEmbedder(),
        max_distance=0.75,
    )
    result = service.search("intergalactic wire settlement exception")
    assert result.abstained is True
    assert result.policy_passages == []
    assert result.citations == []
    assert "cosine-distance threshold" in result.abstention_reason


def test_policy_rag_rebuilds_stale_embedding_dimension(tmp_path):
    import chromadb

    persist_dir = tmp_path / "chroma"
    client = chromadb.PersistentClient(path=str(persist_dir))
    stale = client.get_or_create_collection(
        name="test-policies", metadata={"hnsw:space": "cosine"}
    )
    stale.upsert(
        ids=["stale"], documents=["old index"], embeddings=[[1.0]]
    )

    service = PolicySearchService(
        Path("data/policies"),
        persist_dir,
        embedder=KeywordEmbedder(),
        max_distance=0.75,
        collection_name="test-policies",
    )
    result = service.search("duplicate card payment charged twice")

    assert result.abstained is False
    assert result.policy_passages
    assert {item.document for item in result.citations} >= {"POL-CARD-DISPUTE"}
