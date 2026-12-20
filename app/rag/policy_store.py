import os
from pathlib import Path
from typing import Any

os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

from app.domain.errors import PolicyRetrievalError
from app.rag.chunking import PolicyChunk, load_policy_chunks
from app.rag.embeddings import EmbeddingProvider, SentenceTransformerEmbedder
from app.schemas.policy import PolicyCitation, PolicyPassage, PolicyRetrievalOutput

DEFAULT_MAX_COSINE_DISTANCE = 0.75
COLLECTION_NAME = "synthetic_bank_policies"


class PolicySearchService:
    def __init__(
        self,
        policy_dir: str | Path,
        persist_dir: str | Path,
        embedder: EmbeddingProvider | None = None,
        max_distance: float = DEFAULT_MAX_COSINE_DISTANCE,
        collection_name: str = COLLECTION_NAME,
    ):
        self.policy_dir = Path(policy_dir)
        self.persist_dir = Path(persist_dir)
        self.embedder = embedder or SentenceTransformerEmbedder()
        self.max_distance = max_distance
        self.collection_name = collection_name
        self._collection = None

    def search(self, query: str, top_k: int = 3) -> PolicyRetrievalOutput:
        try:
            collection = self._ensure_index()
            query_embedding = self.embedder.embed_texts([query])
            result = collection.query(
                query_embeddings=query_embedding,
                n_results=max(1, top_k),
                include=["documents", "metadatas", "distances"],
            )
        except Exception as exc:
            raise PolicyRetrievalError("policy retrieval service is unavailable") from exc

        passages: list[PolicyPassage] = []
        documents = result.get("documents") or [[]]
        metadatas = result.get("metadatas") or [[]]
        distances = result.get("distances") or [[]]
        for document, metadata, distance in zip(
            documents[0], metadatas[0], distances[0], strict=False
        ):
            distance_value = float(distance)
            if distance_value > self.max_distance:
                continue
            passages.append(
                PolicyPassage(
                    citation=_citation_from_metadata(metadata),
                    text=document,
                    distance=distance_value,
                )
            )
        if not passages:
            return PolicyRetrievalOutput(
                abstained=True,
                abstention_reason=(
                    f"No policy passage met the cosine-distance threshold "
                    f"of {self.max_distance:.2f}."
                ),
            )
        citations: list[PolicyCitation] = []
        seen: set[str] = set()
        for passage in passages:
            if passage.citation.citation_id not in seen:
                citations.append(passage.citation)
                seen.add(passage.citation.citation_id)
        return PolicyRetrievalOutput(policy_passages=passages, citations=citations)

    def _ensure_index(self):
        if self._collection is not None:
            return self._collection
        import chromadb

        self.persist_dir.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=str(self.persist_dir))
        collection = client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        chunks = load_policy_chunks(self.policy_dir)
        ids = [chunk.citation.citation_id for chunk in chunks]
        documents = [chunk.text for chunk in chunks]
        embeddings = self.embedder.embed_texts(documents)
        metadatas = [_metadata_from_chunk(chunk) for chunk in chunks]
        try:
            collection.upsert(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas,
            )
        except chromadb.errors.InvalidArgumentError as exc:
            if "dimension" not in str(exc):
                raise
            client.delete_collection(name=self.collection_name)
            collection = client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            collection.upsert(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas,
            )
        self._collection = collection
        return collection


def _metadata_from_chunk(chunk: PolicyChunk) -> dict[str, Any]:
    return {
        "citation_id": chunk.citation.citation_id,
        "document": chunk.citation.document,
        "version": chunk.citation.version,
        "section": chunk.citation.section,
        "chunk": chunk.citation.chunk,
    }


def _citation_from_metadata(metadata: dict[str, Any]) -> PolicyCitation:
    return PolicyCitation(
        citation_id=str(metadata["citation_id"]),
        document=str(metadata["document"]),
        version=str(metadata["version"]),
        section=str(metadata["section"]),
        chunk=str(metadata["chunk"]),
    )
